"""Synthetic, accelerated trips. No physical serial devices or personal data."""
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
import autodiag
import capture
from check_trip import inspect
import metrics
import road
import trip
from test_trip import Link,SingleHeaderLink,simos_frames


class Mileage:
    """Run the actual FL1 wire loop with a virtual millisecond clock."""
    def __init__(self,job,limit):
        self.job=job
        self.limit=limit
        self.ms=0
        self.commands=[]
        self.samples=0
        self.start=datetime(2026,1,1,tzinfo=timezone.utc)

    def utc(self):
        return (self.start+timedelta(milliseconds=self.ms)).isoformat(timespec='milliseconds')

    def write(self,data):
        if data==b'?\n':self.lines=iter([metrics.READY])
        elif data==b'!\n':self.lines=iter(['FL1|END|STOP'])
        elif data!=b'+\n':
            assert data in (b'R7:120\n',b'R3:600\n')
            self.commands.append(data)
            self.lines=self.session(*map(int,data[1:].split(b':')))
        return len(data)

    def read_until(self,term,size):
        return (next(self.lines)+'\n').encode()

    def session(self,p,seconds):
        yield f'FL1|BEGIN|{p}|{seconds}'
        self.ms+=5150
        for i,line in enumerate(simos_frames(p,cycles=1)[:6]):
            if i==5:yield 'FL1|ID|MATCH'
            parts=line.split('|')
            parts[2]=str(self.ms-1050+175*i)
            yield '|'.join(parts)
        groups=metrics.PROFILES[p][1]
        start=self.ms
        index=0
        while self.ms-start<seconds*1000:
            g=groups[index%len(groups)]
            self.ms+=172
            data=metrics.example(g,index)
            if p==3:
                self.samples+=1
                if self.samples==self.limit:self.job.cancel()
                if self.samples==500:
                    # Check actual, unclosed on-disk files during the first block.
                    assert not self.job.done.is_set() and not self.job.archive.exists()
                    assert len((self.job.path/road.CSV_NAME).read_bytes().splitlines())==502
                    assert (self.job.session.folder/'prenos.txt').stat().st_size>10000
            yield metrics.frame(self.ms,g,(13+2*index)%256,244,data)
            index+=1
        yield 'FL1|END|OK'


class RoadTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)

    def test_long_drive_across_two_restarts(self):
        job=trip.Trip(self.path,True,mode='drive')
        link=Mileage(job,8500)
        with patch.object(capture,'utc',link.utc):
            job.run(lambda j:j.acquire(lambda s:capture.wire(s,link),0))
        self.assertEqual(job.state['status'],'OK',job.state)
        self.assertEqual(link.commands,[b'R7:120\n']+[b'R3:600\n']*3)
        report=inspect(job.archive)
        self.assertTrue(report['road_csv_verified'] and report['vag_csv_verified'])
        self.assertEqual(report['groups'],{5:2,4:4251,7:4249})
        self.assertEqual(report['session_gaps_ms'],[5322]*3)
        self.assertEqual(report['main_groups'],[4,7])
        self.assertGreater(link.ms,24*60*1000)
        with zipfile.ZipFile(job.archive) as z:
            rows=list(csv.DictReader(io.StringIO(z.read('prubeh.csv').decode('utf-8-sig')),delimiter=';'))
            self.assertEqual(len(rows),8502)
            self.assertTrue(all(r['zdroj']=='DEMO' for r in rows))
            self.assertTrue(all(bool(r['klapka °'])==(r['skupina']=='007') for r in rows))
            self.assertTrue(all(bool(r['vstřik ms'])==(r['skupina']=='004') for r in rows))
            self.assertEqual(int(rows[-1]['ms ESP']),link.ms)
            self.assertEqual(json.loads(z.read('jizda.json'))['attempts'][-1]['reason'],'STOP')

    def test_demos_do_not_open_ports(self):
        with patch.object(trip,'find_port',side_effect=AssertionError):
            for mode in road.PLANS:
                job=trip.Trip(self.path,True,mode=mode)
                job.run(lambda j:autodiag.demo(j,True))
                r=inspect(job.archive)
                self.assertEqual((r['result'],r['road_mode'],r['main_groups']),('OK',mode,road.groups(mode)))
                self.assertEqual(job.state['title'],'Hotovo')

    def test_usb_loss_and_device_renumbering(self):
        import serial
        job=trip.Trip(self.path,mode='drive')
        class Adapter(SingleHeaderLink):
            closed=False
            def close(self):self.closed=True
        class Disconnect(Adapter):
            def read_until(self,*args):
                if len(self.commands)==2 and len(self.rx)==4:
                    raise serial.SerialException('USB lost')
                return super().read_until(*args)
        class Back(Adapter):
            def read_until(self,*args):
                if len(self.rx)==2:job.cancel()
                return super().read_until(*args)
        a,b=Disconnect(),Back()
        real=job.acquire
        job.acquire=lambda run,gap:real(run,0)
        with patch.object(trip,'find_port',side_effect=['COM31','COM31','COM32']),\
             patch.object(trip,'open_adapter',side_effect=[a,b]) as opening,\
             patch('threading.Event.wait',return_value=False):
            job.run()
        self.assertEqual([x.args[0] for x in opening.call_args_list],['COM31','COM32'])
        self.assertTrue(a.closed and b.closed)
        r=inspect(job.archive)
        self.assertEqual((r['result'],r['interruptions']),('PARTIAL',1))
        self.assertEqual([x['reason'] for x in job.records],['STOP','USB_LOST','STOP'])
        self.assertGreater(job.records[-1]['samples'],1)

    def test_lost_after_retries(self):
        job=trip.Trip(self.path,True,mode='drive')
        link=SingleHeaderLink()
        def run(s):
            if len(job.records)>=2:return 'RX_TIMEOUT'
            return capture.wire(s,link)
        job.run(lambda j:j.acquire(run,0))
        r=inspect(job.archive)
        self.assertEqual((r['result'],r['interruptions']),('LOST',4))
        self.assertEqual(r['groups'],{5:2,4:3,7:3})

    def test_intact_link_with_zero_rpm_and_skipped_group(self):
        for omitted in (None,7):
            job=trip.Trip(self.path,True,mode='drive')
            link=Link()
            link.dead=True
            link.omit=omitted
            link.cancel=job.cancel
            job.run(lambda j:j.acquire(lambda s:capture.wire(s,link),0))
            r=inspect(job.archive)
            self.assertEqual(link.commands,['R7:120','R3:600','R3:600'])
            self.assertEqual(r['result'],'OK' if omitted is None else 'PARTIAL')
            self.assertEqual(r['missing'],[] if omitted is None else [7])

    def test_disk_unavailable_before_recording(self):
        job=trip.Trip(self.path,True,mode='drive')
        with patch.object(road,'RoadFiles',side_effect=PermissionError()):
            job.run(lambda j:autodiag.demo(j,True))
        self.assertFalse(job.archive.exists())
        self.assertEqual(job.state['status'],'FILE_ERROR')

    def test_unknown_ecu_has_no_road_commands(self):
        job=trip.Trip(self.path,True,mode='drive')
        link=Link()
        link.id='047906030B'
        job.run(lambda j:j.acquire(lambda s:capture.wire(s,link),0))
        self.assertEqual(link.commands,['R7:120'])
        self.assertEqual(inspect(job.archive)['result'],'OTHER_ECU')

    def test_stop_before_and_between_blocks(self):
        for at in (0,1,2):
            job=trip.Trip(self.path,True,mode='mix')
            link=SingleHeaderLink()
            single=job.run_one
            def wrapped(*a,**kw):
                s=single(*a,**kw)
                if len(job.records)==at:job.cancel()
                return s
            job.run_one=wrapped
            if not at:job.cancel()
            job.run(lambda j:j.acquire(lambda s:capture.wire(s,link),0))
            r=inspect(job.archive)
            self.assertEqual(len(job.records),at)
            self.assertEqual(r['result'],'OK' if at==2 else 'STOP')
            if at==2:self.assertIn(18,r['missing'])

    def test_wrong_version_on_reinitialization(self):
        job=trip.Trip(self.path,True,mode='drive')
        class Changed(SingleHeaderLink):
            def read_until(self,*args):
                value=super().read_until(*args)
                if len(self.commands)==3:return value.replace(b'37303136',b'37303134')
                if len(self.commands)>3:raise AssertionError()
                return value
        link=Changed()
        job.run(lambda j:j.acquire(lambda s:capture.wire(s,link),0))
        r=inspect(job.archive)
        self.assertEqual(r['result'],'ERROR')
        self.assertIn('změnila',job.state['detail'])
        self.assertEqual(len(link.commands),3)

    def test_timeline_corruption(self):
        job=trip.Trip(self.path,True,mode='drive')
        job.run(lambda j:autodiag.demo(j,True))
        with zipfile.ZipFile(job.archive) as z:parts={k:z.read(k) for k in z.namelist() if k!='sha256.json'}
        parts[road.CSV_NAME]=parts[road.CSV_NAME].replace(b';004;',b';007;',1)
        path=self.path/'other.zip'
        with zipfile.ZipFile(path,'x') as out:
            for name,data in parts.items():out.writestr(name,data)
            out.writestr('sha256.json',json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in parts.items()}))
        with self.assertRaisesRegex(ValueError,'Průběh jízdy'):inspect(path)


if __name__=='__main__':unittest.main()
