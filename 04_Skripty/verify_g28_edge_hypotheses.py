"""Compare published edge coordinates against the existing static G28 readings.

All angles are crank degrees. A positive delta denotes an edge before TDC.
No vehicle, timing calibration or raw image is accessed by this calculation.
"""
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / '03_Analyzy/RE_2026-12-17'
OUT = ROOT / '03_Analyzy/RE_2026-12-18'
SOURCES = (OLD/'rysky_G28.json', OLD/'G28_dvojice.json', OLD/'oscilogram_2008.json',
           OUT/'G28_start.json', OUT/'G28_start.csv')


def load(f):
    return json.loads(f.read_text(encoding='utf-8'))


def signal(t, width, delta, zero_error, inner, inverted):
    # t=0 at the user's mark. zero_error > 0 means the mark is AFTER true TDC.
    # Ending edge of plain window at -delta, split window ends 180 degrees later.
    u=(t+zero_error+delta)%360
    bounds=[0,180-width,180-inner[0],180-inner[1],180,360-width,360]
    if any(abs(u-x)<1e-8 for x in bounds):
        return 'edge'
    low=(bounds[1]<u<bounds[2] or bounds[3]<u<bounds[4] or bounds[5]<u)
    return 'L' if low != inverted else 'H'


def intervals(lo,hi,width,delta,zero_error,inner,inverted):
    # Partition the full interval at every transition. Include endpoints, edge
    # samples and one interior point of every constant open interval.
    beta=zero_error+delta
    boundaries=[0,180-width,180-inner[0],180-inner[1],180,360-width]
    cuts={lo,hi}
    for angle in boundaries:
        t=(angle-beta)%360
        if lo<t<hi:
            cuts.add(t)
    cuts=sorted(cuts)
    probes=cuts+[(a+b)/2 for a,b in zip(cuts,cuts[1:])]
    return sorted({signal(t,width,delta,zero_error,inner,inverted) for t in probes})


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    marks,pairs,scope,crank=map(load,SOURCES[:4])
    assert marks['observations']==dict(assumed_zero_signal_V=0.7,supply_V=5.0,
                                        reported_end_signal_V=5.0)
    assert pairs['channel_pairs']=={'CC4':'1/4','CC5':'2/3'}
    assert crank['nominal_TDC'] is None
    stop=[v['coordinate_test_deg'] for v in marks['picture'].values()]
    lo=min(x[0] for x in stop)
    hi=max(x[1] for x in stop)
    assert 180<lo<hi<222
    x=scope['median_x']
    inner=[(x[3]-x[i])*180/(x[4]-x[0]) for i in (1,2)]
    with SOURCES[4].open(encoding='utf-8-sig',newline='') as fp:
        runs=list(csv.DictReader(fp))
    assert len(runs)==72
    for r in runs:
        assert r['software_high']=='True' and r['new_target']==r['stamp_2']
        assert 180*int(r['P'])==int(r['D'])*int(r['assumed_width_deg'])

    tests=[]
    # Diagnostic hypotheses only. Neither the two negative offsets nor the
    # deliberately displaced zero are measurements or tuning suggestions.
    for width in (48,54):
        for delta,err in ((0,0),(6,0),(-1,0),(-5,0),(6,-7)):
            for inverted in (False,True):
                def pair(model):
                    return (signal(0,width,delta,err,model,inverted),
                            intervals(lo,hi,width,delta,err,model,inverted))
                initial,final=pair(inner)
                assert (initial,final)==pair((4,1.6))
                if delta==6 and err==0:
                    assert final==[initial] and initial!='edge'
                if delta==0:
                    assert initial=='edge'
                if delta+err in (-1,-5) and not inverted:
                    assert initial=='L' and final==['H']
                tests.append(dict(width_deg=width,leading_edge_BTDC=delta+width,
                    trailing_edge_BTDC=delta,mark_error_ATDC=err,inverted=int(inverted),
                    initial=initial,final_over_photo_range='/'.join(final)))
    # Two distinct pulse patterns with different mechanical indexing but exactly
    # the same marker-relative signals at all times, not just at the two samples.
    for tick in range(3600):
        for w in (48,54):
            assert signal(tick/10,w,6,-7,inner,False)==signal(tick/10,w,-1,0,inner,False)
    # If TDC is exact, delta=6 cannot explain different initial and final levels.
    # Compute the two distances from the sampled positions to the nearest edges.
    margins={}
    for w in (48,54):
        assert 180-6 < lo <= hi < 360-w-6
        margins[w]=dict(first_sample_distance_deg=6,
                        end_range_clearance_deg=min(lo-174,360-w-6-hi))
    # Unit conversion of elapsed time only, no assumed sensor or coil latency.
    sensitivity=[dict(rpm=n,deg_per_ms=6*n/1000,ms_per_6deg=1000/n)
                 for n in (150,250,400)]
    assert math.isclose(sensitivity[1]['ms_per_6deg'],4)
    with (OUT/'G28_hypotezy.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=tests[0].keys())
        writer.writeheader()
        writer.writerows(tests)
    result=dict(source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in SOURCES},
                initial_and_final_v=marks['observations'],photo_angle_range_deg=[lo,hi],
                two_internal_notch_models_deg_before_end=[inner,[4,1.6]],
                sample_cases=len(tests),same_trace_checks=7200,
                margins_under_6deg_hypothesis=margins,delay_sensitivity=sensitivity,
                verified_mechanical_offset=None,verified_cranking_spark_BTDC=None)
    (OUT/'G28_hypotezy.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',
                                         encoding='utf-8')
    print(len(tests),'cases, photo range:',lo,hi,'degrees. No absolute origin assigned.')


if __name__=='__main__':
    main()
