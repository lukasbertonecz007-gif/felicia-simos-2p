"""Physical event fixtures are synthetic and never opened as real ECU data."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
import crank
import autodiag
import metrics
import road
from check_trip import inspect


def signals(width=48,ref=51,spark=None,invert=False,periods=(72000,)*6):
    events=[]
    t=0
    for period in periods:
        for i,degrees in enumerate([0,width,180,224,227,230]):
            name='g28_rise' if bool(i%2)!=invert else 'g28_fall'
            events.append((t+period*degrees/360,name))
        if ref is not None:events.append((t+period*ref/360,'tdc14'))
        if spark is not None:events.append((t+period*spark/360,'spark14'))
        t+=period
    events.append((t,'g28_rise' if invert else 'g28_fall'))
    return sorted(events)


def edge_csv(edges):
    return 'time_us;event\n'+''.join(f'{t};{event}\n' for t,event in edges)


def samples():
    rows=['time_ms,g28,tdc14,spark14']
    for i in range(-1,720*5+1):
        x=i%720
        rows.append(f'{i*.1},{int(96<=x<360 or 448<=x<454 or 460<=x)},{int(100<=x<106)},{int(76<=x<80)}')
    return '\n'.join(rows)


def result(events):
    return crank.analyze(*crank.parse(io.StringIO(edge_csv(events))))[0]


class PhysicalTests(unittest.TestCase):
    def test_spark_plus_independent_angle(self):
        for advance in (-3,0,9,15):
            events=signals(width=48,ref=None,spark=50-advance)
            lines=['time_us,event,strobe_btdc_deg']
            lines.extend(f'{t},{name},'+(str(advance) if name=='spark14' else '') for t,name in events)
            r,rows=crank.analyze(*crank.parse(io.StringIO('\n'.join(lines))))
            self.assertEqual(r['reference'],'strobe')
            self.assertNotIn('spark_before_deg',r)
            self.assertEqual(r['input_strobe_deg']['median'],advance)
            self.assertEqual(r['start_before_deg']['median'],50)
            self.assertEqual(r['end_before_deg']['median'],2)
            self.assertAlmostEqual(rows[0]['estimated_tdc14_us'],10000)
        for value in ('','NaN','-inf','180'):
            with self.assertRaises(ValueError):
                crank.parse(io.StringIO('time_us,event,strobe_btdc_deg\n500,spark14,'+value))

    def test_width_independent_of_phase(self):
        for width in (47,48,54):
            for offset in (-6,0,3.5,9):
                for invert in (False,True):
                    r=result(signals(width,width+offset,invert=invert))
                    self.assertEqual(r['revolutions'],6)
                    self.assertEqual(r['width_deg']['median'],width)
                    self.assertEqual(r['start_before_deg']['median'],width+offset)
                    self.assertEqual(r['end_before_deg']['median'],offset)
                    self.assertEqual(r['end_edge'],'fall' if invert else 'rise')
                    self.assertNotIn('spark_before_deg',r)
                    self.assertFalse(r['calibration_verified'])

    def test_same_g28_without_reference_never_gives_tdc(self):
        r=result(signals(ref=None))
        self.assertIsNone(r['reference'])
        self.assertFalse(any('before' in key for key in r))
        self.assertAlmostEqual(r['width_deg']['median'],48)
        with self.assertRaises(ValueError):result(signals(ref=None,spark=32))

    def test_sampled_trace_and_export(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'scope.csv'
            p.write_text(samples(),encoding='utf-8-sig')
            r,rows=crank.read_capture(p)
            self.assertEqual(r['input_sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertEqual(r['revolutions'],5)
            self.assertEqual(r['width_deg']['median'],48)
            self.assertEqual(r['end_before_deg']['median'],2)
            self.assertEqual(r['spark_before_deg']['median'],12)
            out=crank.save_result(td,r,rows)
            self.assertEqual(json.loads((out/'vysledek.json').read_text(encoding='utf-8')),r)
            self.assertEqual(len((out/'otacky.csv').read_bytes().splitlines()),6)

    def test_speed_and_start_phase(self):
        for us in (24000,60000,72000,90000):
            for skip in range(8):
                r=result(signals(48,50,53,periods=(us,)*7)[skip:])
                self.assertEqual(r['spark_before_deg']['median'],-3)
                self.assertEqual(r['end_before_deg']['median'],2)

    def test_reject_ambiguous_and_incomplete_inputs(self):
        data=signals()
        for seq in [data[:14],data[:13]+data[14:],data[:11]+data[13:],
                    sorted(data+[(1234,'tdc14')]),signals(ref=230),signals(spark=222),
                    signals(periods=(72000,72000,82000,72000)),
                    [(t,e) for t,e in data if e!='tdc14' or t>72000]]:
            with self.assertRaises(ValueError):result(seq)
        for s in ['ms ESP;018.4 q\n510;35','time_us,g28\n3,5',
                  'time_s;event\nNaN;tdc14','time_ms;event\n10;g28_rise\n9;g28_fall',
                  'time_ms;g28;tdc14\n0;1;0\n1;0;0','time_us,event\n1,unknown']:
            with self.assertRaises(ValueError):crank.parse(io.StringIO(s))
        with self.assertRaises(ValueError):crank.analyze(crank.parse(io.StringIO(edge_csv(data)))[0],300)

    def test_command_csv_is_unreferenced(self):
        d=metrics.Decoder(6)
        d.process(metrics.frame(10,0,1,246,b'047906030N'))
        d.process(metrics.frame(11,18,3,2,metrics.header(18)))
        stream=io.StringIO()
        timing=road.Timing('DEMO',stream)
        for i,q in enumerate([4,31,32,36,64,65]):
            r=d.process(metrics.frame(120+170*i,18,5+2*i,244,bytes([25,77,128,q])))
            timing.add(1 if i<4 else 2,'time',r)
        self.assertEqual((timing.valid,timing.unknown),(5,1))
        rows=list(csv.reader(io.StringIO(stream.getvalue()),delimiter=';'))[1:]
        self.assertEqual(rows[1][9:16],['800','831','38,5','128','31','107','110'])
        self.assertEqual([r[4] for r in rows],['','170','170','170','','170'])
        self.assertEqual(rows[4][14:16],['239','255'])
        self.assertEqual(rows[5][14:16],['',''])
        with self.assertRaises(ValueError):crank.parse(io.StringIO(stream.getvalue()))

    def test_timing_zip_and_verification(self):
        with tempfile.TemporaryDirectory() as td:
            for mode in ('drive','mix','spark','coolant','test'):
                job=autodiag.Trip(td,True,mode=mode)
                job.run(lambda j:autodiag.demo(j,True))
                is_timing=mode in ('spark','mix')
                out=Path(td)/(mode+'.csv')
                report=inspect(job.archive,timing_csv=out)
                self.assertEqual(report['timing_csv_verified'],is_timing)
                self.assertEqual(report['timing_valid'],job.counts[18])
                self.assertIsNone(report['mechanical_tdc'])
                with zipfile.ZipFile(job.archive) as z:
                    self.assertEqual(road.TIMING_NAME in z.namelist(),is_timing)
                    if not is_timing:continue
                    self.assertEqual(z.read(road.TIMING_NAME),out.read_bytes())
                    parts={k:z.read(k) for k in z.namelist() if k!='sha256.json'}
                parts[road.TIMING_NAME]+=b'0'
                changed=Path(td)/(mode+'-bad.zip')
                with zipfile.ZipFile(changed,'x') as z:
                    for k,v in parts.items():z.writestr(k,v)
                    z.writestr('sha256.json',json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in parts.items()}))
                with self.assertRaisesRegex(ValueError,'018'):inspect(changed)
