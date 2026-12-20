import csv
import json
from pathlib import Path
import tempfile
import sys
import subprocess
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'pc'))
import capture as c
import metrics as m
import felicia
from simos_4091_decode import decode

class Port:
    def __init__(self,lines):
        self.lines=iter(lines)
        self.sent=[]
    def write(self,b):
        self.sent.append(b)
        return len(b)
    def read_until(self,term,size):
        return (next(self.lines)+'\n').encode()

def identified():
    d=m.Decoder()
    d.process(m.frame(10,0,1,0xF6,b"047 906 0"))
    d.process(m.frame(50,0,3,0xF6,b"30 N SIMOS 2P"))
    assert d.match
    return d

class TestLogger(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root=Path(td.name)

    def ses(self,profile=8):
        return c.Session(self.root,'DEMO',profile,'Neznámá','',5)

    def test_all_byte_values(self):
        for g in m.ALLOWED:
            d=identified()
            self.assertEqual(d.process(m.frame(100,g,5,2,m.header(g)))['status'],'HEADER')
            for n in range(256):
                body=bytes([n]*4)
                row=d.process(m.frame(180,g,7,244,body))
                self.assertEqual(row['status'],'SAMPLE')
                ref=decode(m.DEFS,g,body)
                for i,x in enumerate(row['fields']):
                    if x['u']=='kPa':
                        self.assertEqual(x['v'],n/2)
                    elif x['u'] in ('q','raw'):
                        self.assertEqual(x['v'],n)
                    elif isinstance(x['v'],str): self.assertEqual(x['v'],ref['fields'][i]['display_model'])
                    else:
                        field=ref['fields'][i]
                        rule=m.DEFS['types'][field['type']]
                        # The older converter publishes a formatted string only.
                        decimals=int(rule['format'].split('.')[1][:-1])
                        self.assertAlmostEqual(x['v'],float(field['display_model']),
                                               delta=0.5*10**(-decimals)+1e-6)

    def test_header_scope_and_refusal(self):
        d=identified()
        def f(g,k,b):return d.process(m.frame(21,g,4,k,b))
        self.assertEqual(f(4,244,bytes(4))['status'],'RAW')
        self.assertEqual(f(4,2,m.header(7))['status'],'RAW')
        self.assertEqual(f(4,244,bytes(4))['status'],'RAW')
        self.assertEqual(f(4,2,m.header(4))['status'],'HEADER')
        self.assertEqual(f(7,244,bytes(4))['status'],'RAW')
        self.assertEqual(f(4,244,bytes(3))['status'],'RAW')
        self.assertEqual(f(4,244,bytes([125,184,80,0]))['fields'][1]['v'],92)
        self.assertEqual(f(4,10,b'')['status'],'SKIP')
        self.assertEqual(f(4,244,bytes(4))['status'],'RAW')
        self.assertEqual(f(4,231,bytes(11))['status'],'RAW')
        for s in ['FL1|RX|0|4|1|F4|F','FL1|RX|0|98|2|F4|0123','FL1|RX|0|4|256|02|00','FL1|RX|no']:
            with self.assertRaises(ValueError):d.process(s)
        new=m.Decoder()
        self.assertFalse(new.match)
        self.assertEqual(new.process(m.frame(35,0,1,246,b'047906030B'))['status'],'ID')
        self.assertEqual(new.process(m.frame(40,4,3,2,m.header(4)))['status'],'RAW')

    def test_wot_dtc_and_map(self):
        d=identified()
        d.process(m.frame(30,0,7,252,bytes.fromhex('020103020672')))
        self.assertEqual(d.faults,['00513 / 03','00518 / 72'])
        d.process(m.frame(40,7,9,2,m.header(7)))
        self.assertEqual(d.process(m.frame(50,7,11,244,bytes([149,128,128,1])))['fields'][3]['v'],'0001')
        v=c.locate(4000,184)
        self.assertEqual((v['11EAC']['serie'],v['11EAC']['V3'],v['111BA']['serie']),(1898,1956,175))
        self.assertEqual(len(c.locate(3504,181)['11EAC']['cells']),4)
        self.assertTrue(c.locate(320,210)['11EAC']['clamped'])

    def test_wire_and_replay(self):
        mock=ROOT/'build/fw-test.exe'
        stream=subprocess.check_output([str(mock)],text=True).splitlines()
        port=Port([m.READY]+stream)
        s=self.ses()
        s.seconds=30
        s.run(lambda a:c.wire(a,port))
        self.assertEqual(s.reason,'OK')
        self.assertEqual(s.samples,3)
        self.assertTrue(s.done.is_set())
        self.assertEqual(port.sent[:2],[b'?\n',b'R8:30\n'])
        self.assertTrue(all(x in (b'+\n',b'!\n') for x in port.sent[2:]))
        with (s.folder/'mereni.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f,delimiter=';'))
        valid=[r for r in rows if r['stav']=='SAMPLE']
        self.assertEqual([x['typ_hex'] for x in valid],['F4','F4','E7'])
        self.assertEqual([valid[0]['hodnota_1'],valid[0]['hodnota_2'],valid[0]['hodnota_3']],['800','37','2,1'])
        self.assertEqual(valid[-1]['hodnota_3'],'2,2')
        s2=c.Session(self.root,'REPLAY',0,'Neznámá','',5)
        s2.run(lambda a:c.replay(a,s.folder/'prenos.txt'))
        self.assertEqual(s2.samples,3)
        self.assertEqual(s2.reason,'REPLAY')
        self.assertEqual((s2.profile,s2.seconds),(8,30))
        self.assertEqual(s.decoder.identity,s2.decoder.identity)

    def test_usb_safety(self):
        p=Port(['APP_BOOT|Diagnostika_Felicia_KLine_ESP32|V0.5.0'])
        s=self.ses()
        s.run(lambda a:c.wire(a,p))
        self.assertEqual(s.reason,'ERROR')
        self.assertEqual(p.sent,[b'?\n'])
        s=self.ses()
        s.stop.set()
        p=Port([])
        self.assertEqual(c.wire(s,p),'STOP')
        self.assertFalse(p.sent)
        ctr=felicia.Controller(self.root,preview=True)
        with self.assertRaises(ValueError): ctr.execute('start',dict(profile=3,seconds=30,version='V3',port='COM1'))
        for command in ('send','flash','reset','clear'):
            with self.assertRaises(ValueError):ctr.execute(command,{})

    def test_no_hardware_in_demo(self):
        s=self.ses(2)
        with patch.object(c,'ports',side_effect=AssertionError),patch.object(c,'live',side_effect=AssertionError):
            s.run(lambda a:c.demo(a,True))
        self.assertEqual(s.reason,'DEMO')
        self.assertEqual(s.samples,280)
        summary=json.loads((s.folder/'souhrn.json').read_text(encoding="utf-8"))
        self.assertEqual(summary['source'],'DEMO')
        self.assertEqual(summary['dtc_status'],'bez závad')
        self.assertEqual(s.raw_count,0)

    def test_interrupted_and_wrong_profile(self):
        s=self.ses()
        s.stop.set()
        s.run(lambda a:c.demo(a,True))
        self.assertEqual(s.reason,'STOP')
        self.assertTrue((s.folder/'prenos.txt').read_text(encoding="utf-8").endswith("FL1|END|STOP\n"))
        p=Port([m.READY,'FL1|BEGIN|2|5'])
        other=self.ses()
        other.run(lambda a:c.wire(a,p))
        self.assertEqual(other.reason,'ERROR')
        self.assertEqual(p.sent[-1],b'!\n')

    def test_profiles_and_usb_inputs(self):
        import serial
        # A controlled fake serial device for the Windows-facing part. Never
        # substitute an actual serial port in these tests.
        class Adapter(Port):
            def __init__(self,*args,**kw):
                super().__init__([m.READY,'FL1|BEGIN|0|5',
                    m.frame(10,0,1,0xF6,b"047906030N"),'FL1|ID|MATCH','FL1|END|OK'])
                self.args=kw
            def __enter__(self):return self
            def __exit__(self,*exc):return False
            def open(self):
                assert self.port=='SIM' and self.args['baudrate']==115200
        with patch.object(c,'ports',return_value=[dict(port='SIM')]),patch.object(serial,'Serial',Adapter):
            s=c.Session(self.root,'AUTO',0,'Neznámá','SIM',5)
            s.run(c.live)
            self.assertEqual(s.reason,'OK')
            self.assertTrue(s.decoder.match)
        for i in m.PROFILES:
            s=self.ses(i)
            s.run(lambda a:c.demo(a,True))
            self.assertEqual(s.reason,'DEMO')
            self.assertEqual(s.raw_count,0)

if __name__=='__main__':unittest.main()
