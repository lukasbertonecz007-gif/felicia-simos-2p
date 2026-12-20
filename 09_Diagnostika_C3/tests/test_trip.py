from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import sys
import zipfile
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
import trip
import metrics
import autodiag
from check_trip import inspect

def dev(number,tag='1C:DB:D4:C3:BE:A8',vid=0x303a,pid=0x1001):
    return SimpleNamespace(device='COM'+str(number),serial_number=tag,vid=vid,pid=pid)


class Link:
    """Only synthesized data. No ports, cables, ECU or program images involved."""
    def __init__(self):
        self.commands=[]
        self.rx=[]
        self.ms=0
        self.stop_count=0
        self.lost=False
        self.id='047906030N'
        self.omit=None
        self.drop=None
        self.missing_rpm=False
        self.no_reply=False
        self.dead=False
        self.cancel=None

    def write(self,data):
        if data==b'?\n':self.rx.append(metrics.READY)
        elif data==b'!\n':
            self.stop_count+=1
            self.rx=['FL1|END|STOP']
        elif data!=b'+\n':
            self.commands.append(data.decode().strip())
            a,b=data.strip()[1:].split(b':')
            p=int(a)
            self.rx=[f'FL1|BEGIN|{p}|{int(b)}']
            if self.no_reply:
                self.no_reply=False
                self.rx.append('FL1|END|RX_TIMEOUT')
                return len(data)
            self.rx.append(metrics.frame(self.ms,0,1,246,self.id.encode()))
            if self.id!='047906030N':
                self.rx+=['FL1|ID|OTHER','FL1|END|OTHER_ECU']
                return len(data)
            self.rx+=['FL1|ID|MATCH']
            if p==2:
                self.rx.extend([metrics.frame(self.ms,0,5,252,bytes.fromhex('020103')),'FL1|DTC|DONE'])
            for g in metrics.PROFILES[p][1]:
                if g==self.omit:
                    self.rx.append(metrics.frame(self.ms,g,3,10,b''))
                    continue
                self.rx.append(metrics.frame(self.ms,g,5,2,metrics.header(g)))
                for j in range(7):
                    self.ms+=850
                    body=metrics.example(g,j)
                    if g==5 and len(self.commands)==1 and (self.missing_rpm or j in (0,2)):
                        body=bytes([0])+body[1:]
                    if p==3 and self.dead and g==4:body=bytes([0])+body[1:]
                    if p==3 and g==7:body=body[:3]+b'\x01'
                    self.rx.append(metrics.frame(self.ms,g,7+2*j,244,body))
                    if j==3 and p==self.drop:self.rx.append('DISCONNECT')
            self.rx.append('FL1|END|OK')
        return len(data)

    def read_until(self,term,size):
        line=self.rx.pop(0)
        if line=='DISCONNECT':raise OSError('Odpojení USB')
        if self.cancel and len(self.commands)==3 and line.startswith('FL1|RX|'):
            self.cancel()
        return (line+'\n').encode()

    def __enter__(self):return self
    def __exit__(self,*args):return False


class TestTrip(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.folder=Path(td.name)
        self.job=trip.Trip(self.folder,True)
        self.link=Link()

    def simulate(self):
        link=self.link
        self.job.run(lambda j:j.acquire(lambda s:trip.capture.wire(s,link),0))
        result=inspect(self.job.archive)
        self.assertEqual(self.job.state['status'],result['result'])
        return result

    def test_device(self):
        wrong=[dev(6,'00:00:00:11:22:33'),dev(1,None),dev(13,pid=8),dev(8,vid=42)]
        self.assertIsNone(trip.find_port(wrong))
        self.assertEqual(trip.find_port(wrong+[dev(12,'1cdbd4c3bea8')]),'COM12')
        with self.assertRaises(RuntimeError):trip.find_port([dev(12),dev(15)])
        with patch.object(trip,'find_port',return_value='COM12'),patch('serial.Serial') as serial:
            with self.assertRaises(RuntimeError):trip.open_adapter('COM3')
            serial.assert_not_called()

    def test_complete(self):
        r=self.simulate()
        self.assertEqual(self.link.commands,['R7:120','R2:10','R3:45','R4:35','R6:15','R7:10'])
        self.assertEqual(r['result'],'OK')
        self.assertEqual(r['missing'],[])
        self.assertEqual(self.job.records[0]['samples'],5)
        self.assertEqual(r['WOT_007_4'],7)
        self.assertEqual(r['DTC'],['00513 / 03'])
        self.assertEqual(self.link.stop_count,1)
        self.assertEqual(set(r['groups']),set(trip.EXPECTED))

    def test_no_engine(self):
        self.link.missing_rpm=True
        self.assertEqual(self.simulate()['result'],'NO_ENGINE')
        self.assertEqual(self.link.commands,['R7:120'])

    def test_no_ignition_yet(self):
        self.link.no_reply=True
        self.assertEqual(self.simulate()['result'],'OK')
        self.assertEqual(self.link.commands[:2],['R7:120','R7:120'])

    def test_different_engine(self):
        self.link.id='047906030B'
        self.assertEqual(self.simulate()['result'],'OTHER_ECU')
        self.assertEqual(len(self.link.commands),1)

    def test_skip(self):
        self.link.omit=18
        r=self.simulate()
        self.assertEqual((r['result'],r['missing']),('PARTIAL',[18]))

    def test_rpm_fallback(self):
        self.link.omit=5
        r=self.simulate()
        self.assertEqual(r['result'],'PARTIAL')
        self.assertEqual(self.link.commands[1],'R8:120')

    def test_disconnect(self):
        self.link.drop=3
        r=self.simulate()
        self.assertEqual(r['result'],'ERROR')
        self.assertGreater(r['samples'],35)
        self.assertEqual(len(self.link.commands),3)

    def test_engine_off(self):
        self.link.dead=True
        self.assertEqual(self.simulate()['result'],'ENGINE_STOP')
        self.assertEqual(len(self.link.commands),3)

    def test_manual_stop(self):
        self.link.cancel=self.job.cancel
        r=self.simulate()
        self.assertEqual(r['result'],'STOP')
        self.assertGreater(r['samples'],0)

    def test_demo(self):
        with patch.object(trip,'find_port',side_effect=AssertionError):
            self.job.run(lambda j:autodiag.demo(j,True))
        self.assertEqual(self.job.state['title'],'Hotovo')
        r=inspect(self.job.archive)
        self.assertEqual((r['samples'],r['source']),(114,'DEMO'))
        with zipfile.ZipFile(self.job.archive) as z:
            self.assertTrue(all('AUTO_' not in name for name in z.namelist()))
            self.assertEqual(len(z.namelist()),21)
            self.assertEqual(json.loads(z.read('jizda.json'))['result'],'OK')

    def test_full_path_with_fake_handle(self):
        t=trip.Trip(self.folder,False)
        normal=t.acquire
        t.acquire=lambda io,gap:normal(io,0)
        with patch.object(trip,'find_port',return_value='COM42'),patch.object(trip,'open_adapter',return_value=self.link) as fake:
            t.run()
        fake.assert_called_once_with('COM42')
        self.assertEqual(inspect(t.archive)['result'],'OK')

    def test_storage_and_integrity(self):
        with patch.object(trip.os,'replace',side_effect=PermissionError('Soubor je otevřen')):
            self.job.run(lambda j:autodiag.demo(j,True))
        self.assertEqual(self.job.state['status'],'FILE_ERROR')
        self.assertTrue(list(self.job.path.glob('*/prenos.txt')))
        self.assertFalse(self.job.archive.exists())

if __name__=='__main__':unittest.main()
