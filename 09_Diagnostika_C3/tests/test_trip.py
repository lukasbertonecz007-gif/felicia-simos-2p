from pathlib import Path
import csv
import hashlib
import io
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
import vag4091
from simos_4091_decode import decode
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


def simos_frames(p,version=b'7016',cycles=3):
    """Synthetic SIMOS dialogue. Only the first group gets its own 02."""
    groups=metrics.PROFILES[p][1]
    blocks=[(0,246,x) for x in (b'047906030N  ',b'SIMOS 2P    ',b'       '+version,bytes(5))]
    blocks.append((0,9,b''))
    if p==2:blocks.extend([(0,252,b'\xff\xff\x88'),(0,9,b'')])
    blocks.append((groups[0],2,metrics.header(groups[0])))
    order=([g for g in groups for _ in range(cycles)] if p==2 else groups*cycles)
    for i,g in enumerate(order):
        body=metrics.example(g,i)
        if g==7:body=body[:3]+b'\x04'
        blocks.append((g,244,body))
    return [metrics.frame(i*175,g,(i*2+1)&255,k,b) for i,(g,k,b) in enumerate(blocks)]


class SingleHeaderLink(Link):
    def write(self,data):
        if not data.startswith(b'R'):return super().write(data)
        self.commands.append(data.decode().strip())
        p,seconds=map(int,data[1:].split(b':'))
        self.rx=[f'FL1|BEGIN|{p}|{seconds}']+simos_frames(p)
        self.rx.insert(6,'FL1|ID|MATCH')
        if p==2:self.rx.insert(9,'FL1|DTC|DONE')
        self.rx.append('FL1|END|OK')
        return len(data)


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
        self.assertEqual(self.link.commands,['R7:120','R6:15','R4:35','R10:10','R2:10',
                                              'R12:10','R11:10','R3:45','R7:10'])
        self.assertEqual(r['result'],'OK')
        self.assertEqual(r['missing'],[])
        self.assertEqual(self.job.records[0]['samples'],5)
        self.assertEqual(r['WOT_007_4'],7)
        self.assertEqual(r['DTC'],['00513 / 03'])
        self.assertEqual(self.link.stop_count,1)
        self.assertEqual(set(r['groups']),set(trip.EXPECTED))
        self.assertEqual(set(trip.EXPECTED),{1,3,4,5,7,11,12,15,16,17,18})
        self.assertTrue(r['vag_csv_verified'])

    def test_vag_export_and_offsets(self):
        self.link=SingleHeaderLink()
        r=self.simulate()
        with zipfile.ZipFile(self.job.archive) as z:
            data=z.read(vag4091.CSV_NAME)
        rows=list(csv.DictReader(io.StringIO(data.decode('utf-8-sig')),delimiter=';'))
        self.assertEqual(len(rows),4*r['samples'])
        fields={row['skupina.pole']:row for row in rows}
        self.assertEqual(len(fields),44)
        self.assertEqual(set(autodiag.ORDER),metrics.ALLOWED)
        self.assertEqual(fields['G018.4']['popis pole ROM hex'],'0x1843A')
        self.assertEqual(fields['G018.4']['rutina ROM hex'],'0x19A2C')
        self.assertEqual(fields['G018.4']['model CZ 409.1'],'-36,1')
        self.assertEqual(fields['G018.4']['hodnota Simos'],'33')
        self.assertIn('HÚ',fields['G018.4']['poznámka'])
        self.assertEqual(fields['G007.4']['hodnota Simos'],'0b0100')
        self.assertEqual(fields['G007.4']['podklad'],'ROM')
        self.assertEqual(fields['G016.3']['zdroj F4 v referenci'],'F6A3')
        self.assertEqual(fields['G017.2']['zdroj F4 v referenci'],'F67C horní bajt')
        self.assertEqual(fields['G004.2']['jednotka Simos'],'kPa')
        self.assertEqual(fields['G011.3']['jednotka Simos'],'raw')
        self.assertTrue(all(row['zdroj']=='DEMO' for row in rows))
        dest=self.folder/'replayed.csv'
        inspect(self.job.archive,vag_csv=dest)
        self.assertEqual(dest.read_bytes(),data)

    def test_vag_all_field_conversions(self):
        for g in trip.EXPECTED:
            for b in range(256):
                reference=decode(metrics.DEFS,g,bytes([b])*4)
                for i,f in enumerate(reference['fields']):
                    val,unit,_=vag4091.display(g,i,b)
                    self.assertEqual(val.removeprefix('0b'),f['display_model'].replace('.',','))
                    self.assertEqual(unit,f['unit'])

    def test_vag_recomputed_even_if_hashes_match(self):
        self.simulate()
        with zipfile.ZipFile(self.job.archive) as z:
            files={key:z.read(key) for key in z.namelist() if key!='sha256.json'}
        name=vag4091.CSV_NAME
        files[name]=files[name].replace(b'G018.4',b'G018.1',1)
        path=self.folder/'wronggroup.zip'
        with zipfile.ZipFile(path,'x') as out:
            for key,body in files.items():out.writestr(key,body)
            out.writestr('sha256.json',json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in files.items()}))
        with self.assertRaisesRegex(ValueError,'Tabulka VAG'):inspect(path)

    def test_vag_no_f4_assumptions_for_e7(self):
        d=metrics.Decoder(6)
        d.process(metrics.frame(10,0,1,246,b'047906030N'))
        v=vag4091.VagLog('DEMO')
        v.add(1,'time',d.process(metrics.frame(20,18,3,244,b'\x19\x50\x80\x21')))
        self.assertEqual(len(v.data().splitlines()),1)
        v.add(1,'time',d.process(metrics.frame(30,18,5,231,bytes([1,160,25])+bytes(9))))
        rows=list(csv.DictReader(io.StringIO(v.data().decode('utf-8-sig')),delimiter=';'))
        self.assertEqual(len(rows),4)
        for r in rows:
            self.assertEqual(r['odpověď'],'E7')
            self.assertFalse(r['model CZ 409.1'] or r['zdroj F4 v referenci'] or r['rutina ROM hex'])

    def test_early_interruption_preserves_priority_groups(self):
        self.link.drop=10
        r=self.simulate()
        self.assertEqual(r['result'],'ERROR')
        self.assertTrue({15,16,18}<=r['groups'].keys())
        self.assertTrue(r['vag_csv_verified'])
        self.assertEqual(r['dtc_state'],'nečteno')
        self.assertIn(1,r['groups_outside_recording'])

    def test_fragmented_reads_and_no_secondary_headers(self):
        class Split(SingleHeaderLink):
            def __init__(self):
                super().__init__()
                self.parts=[]
            def read_until(self,term,size):
                if not self.parts:
                    b=super().read_until(term,size)
                    if b.startswith(b'FL1|END|'):return b
                    self.parts=[b[:2],b'',b[2:7],b[7:-1],b[-1:]]
                part=self.parts.pop(0)
                assert len(part)<=size
                return part
        self.link=Split()
        r=self.simulate()
        self.assertEqual((r['result'],r['raw_only'],r['missing']),('OK',0,[]))
        self.assertEqual(r['rom_groups'],{4:3,7:6,11:3,12:3,16:3})
        self.assertEqual(r['recovered_from_raw'],{})
        self.assertEqual(r['WOT_007_4'],0)
        self.assertTrue(all(x['usb_joined']>0 for x in self.job.records))
        self.assertEqual(self.link.stop_count,1)
        out=self.folder/'export.csv'
        inspect(self.job.archive,out)
        self.assertEqual(len(out.read_text(encoding='utf-8-sig').splitlines()),r['samples']+1)
        with self.assertRaises(FileExistsError):inspect(self.job.archive,out)

    def test_simulated_chain_and_rollover(self):
        for p in (2,3,4,5):
            for version in (b'7014',b'7016'):
                d=metrics.Decoder(p)
                rows=[d.process(x) for x in simos_frames(p,version,135)]
                self.assertFalse(any(x['status']=='RAW' for x in rows))
                self.assertEqual(rows[-1]['basis'],'ROM')
                self.assertIn(version.decode(),rows[-1]['note'])
                if p==2:
                    f=next(x for x in rows if x['g']==11)
                    self.assertEqual(f['fields'][2]['u'],'raw')

    def test_old_archive_verify_first_then_recover(self):
        self.link=SingleHeaderLink()
        # Generate an old-style synthetic trip and strip only the new metadata.
        with patch.object(trip,'Decoder',lambda p:metrics.Decoder()):
            self.job.run(lambda j:j.acquire(lambda s:trip.capture.wire(s,self.link),0))
        with zipfile.ZipFile(self.job.archive) as z:
            files={name:z.read(name) for name in z.namelist() if name!='sha256.json'}
        meta=json.loads(files['jizda.json'])
        del meta['decoder']
        del meta['vag_format'],meta['planned_groups'],files[vag4091.CSV_NAME]
        files['jizda.json']=json.dumps(meta).encode()
        def pack(path):
            with zipfile.ZipFile(path,'x') as out:
                for name,b in files.items():out.writestr(name,b)
                out.writestr('sha256.json',json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in files.items()}))
        archive=self.folder/'legacy.zip'
        pack(archive)
        out=self.folder/'recovered.csv'
        r=inspect(archive,out)
        self.assertEqual(r['result'],'PARTIAL')
        self.assertEqual(r['recovered_from_raw'],{4:3,7:6,11:3,12:3,16:3})
        self.assertEqual((r['still_missing'],r['after_replay'][4]),([],6))
        self.assertIn(';RAW;ROM;',out.read_text(encoding='utf-8-sig'))
        table=next(a['folder'] for a in meta['attempts'] if a['profile']==2)+'/mereni.csv'
        files[table]=files[table].replace(b';RAW;',b';SAMPLE;',1)
        broken=self.folder/'different.zip'
        pack(broken)
        with self.assertRaisesRegex(ValueError,'Neshoda TXT a CSV'):
            inspect(broken,self.folder/'wrong.csv')
        self.assertFalse((self.folder/'wrong.csv').exists())

    def test_unfinished_line_still_times_out(self):
        link=Link()
        pieces=iter([(metrics.READY+'\n').encode(),b'FL1|BEGIN|4|35\n',b'FL1|RX|'])
        clock=SimpleNamespace(now=0)
        def read(*args):
            clock.now+=.2
            if clock.now>16:raise AssertionError('No timeout')
            return next(pieces,b'')
        link.read_until=read
        s=trip.capture.Session(self.folder,'DEMO',4,'DEMO','',35)
        clock.monotonic=lambda:s.since+clock.now
        with patch.object(trip.capture,'time',clock):
            s.run(lambda a:trip.capture.wire(a,link))
        self.assertEqual(s.reason,'ERROR')
        self.assertIn('12 s',s.message)
        self.assertEqual(link.stop_count,1)

    def test_never_infer_on_conflicting_evidence(self):
        def replay(lines,p=3):
            d=metrics.Decoder(p)
            return [d.process(x) for x in lines][-1]['status']
        rows=simos_frames(3,cycles=1)
        self.assertEqual(replay(rows),'SAMPLE')
        self.assertEqual(replay(rows,None),'RAW')
        self.assertEqual(replay(rows,4),'RAW')
        self.assertEqual(replay(simos_frames(3,b'9999')),'RAW')
        self.assertEqual(replay(rows[:5]+rows[6:]),'RAW')
        self.assertEqual(replay(rows[:-1]+[rows[-1].replace('|15|F4','|17|F4')]),'RAW')
        for k,b in [(2,metrics.header(4)),(9,b''),(10,b''),(244,bytes(3)),(231,bytes(12))]:
            self.assertEqual(replay(rows[:-1]+[metrics.frame(1,7,15,k,b),metrics.frame(2,7,17,244,bytes(4))]),'RAW')
        self.assertEqual(replay(rows[:5]+[metrics.frame(5,4,11,2,metrics.header(5))]+rows[6:]),'RAW')
        self.assertEqual(replay(rows[:-1]+[metrics.frame(5,11,15,244,bytes(4))]),'RAW')

    def test_truncated_or_merged_usb_line(self):
        for bad in ([b'x'*256],[b'FL1|RX|19|',b'FL1|END|OK\n']):
            link=Link()
            parts=iter([(metrics.READY+'\n').encode(),b'FL1|BEGIN|4|35\n']+bad)
            link.read_until=lambda *a:next(parts)
            s=trip.capture.Session(self.folder,'DEMO',4,'Série','',35)
            s.run(lambda a:trip.capture.wire(a,link))
            self.assertEqual(s.reason,'ERROR')
            self.assertIn('USB',s.message)
            self.assertEqual(link.stop_count,1)
            self.assertEqual(s.samples,0)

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
        self.assertEqual((len(self.link.commands),self.link.commands[-1]),(8,'R3:45'))

    def test_engine_off(self):
        self.link.dead=True
        self.assertEqual(self.simulate()['result'],'ENGINE_STOP')
        self.assertEqual((len(self.link.commands),self.link.commands[-1]),(8,'R3:45'))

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
        self.assertEqual((r['samples'],r['source']),(144,'DEMO'))
        with zipfile.ZipFile(self.job.archive) as z:
            self.assertTrue(all('AUTO_' not in name for name in z.namelist()))
            self.assertEqual(len(z.namelist()),31)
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
