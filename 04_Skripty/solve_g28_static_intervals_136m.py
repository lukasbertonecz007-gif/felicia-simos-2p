"""Feasible crank offsets from two static levels. Open intervals, no fitted zero."""
import csv
import hashlib
import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from verify_g28_edge_hypotheses import intervals as earlier_interval_test
from verify_g28_edge_hypotheses import signal as earlier_signal

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / '03_Analyzy/RE_2026-12-17'
OUT = ROOT / '03_Analyzy/RE_2026-12-18'
SOURCES = [OLD/'rysky_G28.json', OLD/'G28_dvojice.json',
           OLD/'oscilogram_2008.json', OUT/'G28_hypotezy.json']


def combine(parts):
    """Union of open intervals. Exactly touching boundaries stay excluded."""
    out = []
    for left,right in sorted(parts):
        if left >= right:
            continue
        if out and left < out[-1][1]:
            out[-1] = (out[-1][0],max(out[-1][1],right))
        else:
            out.append((left,right))
    return out


def states(w,split,a,b):
    # beta=0 is the END of the plain pulse, leading edges 180 degrees apart.
    # The split pulse may be slightly wider than the plain one in the trace.
    z = 180-w+split
    bounds = [F(0),180-w,z-a,z-b,z,360-w,F(360)]
    assert all(l<r for l,r in zip(bounds,bounds[1:]))
    return bounds


def solve(bounds,inverted,lo,hi,universal):
    """Require L at the initial position, H at final position.

    For H=(a,b), the union of H-s over lo<=s<=hi is (a-hi,b-lo).
    Its intersection is (a-lo,b-hi). For 'all', a connected sampling range
    must fit entirely inside one H interval. No endpoints are silently joined.
    """
    assert 0<lo<=hi<360
    levels = {0:[],1:[]}
    for j,(a,b) in enumerate(zip(bounds,bounds[1:])):
        for offset in (-360,0,360):
            levels[(1-j%2)^int(inverted)].append((a+offset,b+offset))
    out=[]
    for (l,r),(a,b) in product(levels[0],levels[1]):
        lower,upper=(a-lo,b-hi) if universal else (a-hi,b-lo)
        out.append((max(0,l,lower),min(360,r,upper)))
    # Keep intervals crossing 180 intact. Zero is always an edge.
    return sorted((l-360,r-360) if l>=180 else (l,r) for l,r in combine(out))


def value(bounds,inverted,phase):
    """Independent point evaluator. Undefined on every transition."""
    x=phase%360
    if x in bounds:
        return None
    low=(bounds[1]<x<bounds[2] or bounds[3]<x<bounds[4] or bounds[5]<x)
    return int(low==inverted)


def check(bounds,inverted,lo,hi,possible,robust):
    # Independent sweep at and between every possible change of level or
    # interval membership, not just every integer degree.
    events=sorted({F(0),F(360)} | {
        F(e-shift)%360 for e in bounds for shift in (0,lo,hi)})
    samples=events+[(a+b)/2 for a,b in zip(events,events[1:])]
    for beta in samples:
        stops=sorted({lo,hi}|{(e-beta)%360 for e in bounds if lo<(e-beta)%360<hi})
        probes=stops+[(l+r)/2 for l,r in zip(stops,stops[1:])]
        answers=[value(bounds,inverted,beta)==0 and value(bounds,inverted,beta+t)==1
                 for t in probes]
        assert any(answers)==any(a<beta+offset<b for a,b in possible for offset in (-360,0))
        assert all(answers)==any(a<beta+offset<b for a,b in robust for offset in (-360,0))
    return len(samples)


def compare_to_prior(width,inner,inverted,lo,hi,possible,robust):
    """Run the earlier forward model independently of the inverse solver."""
    for j in range(3600):
        x=j/10
        sig=earlier_signal(0,width,x,0,inner,inverted)
        out=earlier_interval_test(float(lo),float(hi),width,x,0,inner,inverted)
        # Compare on the exact rational grid, especially at decimal endpoints.
        candidates=F(j,10),F(j-3600,10)
        tested=[any(a<v<b for a,b in parts for v in candidates) for parts in (possible,robust)]
        assert tested==[sig=='L' and 'H' in out,sig=='L' and out==['H']],(x,sig,out)
    return 3600


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    marks,pairs,scope,prior=[json.loads(path.read_text(encoding='utf-8'),parse_float=F)
                            for path in SOURCES]
    digests={path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in SOURCES}
    for path in SOURCES[:-1]:
        assert digests[path.name]==prior['source_sha256'][path.name]
    assert pairs['channel_pairs']=={'CC4':'1/4','CC5':'2/3'}
    assert marks['observations']['assumed_zero_signal_V']==F('0.7')
    assert marks['observations']['reported_end_signal_V']==5
    photos=[v[k] for v in marks['picture'].values() for k in ('bolt_deg','circle_deg')]
    low,high=prior['photo_angle_range_deg']
    ranges={'fixed_210':(F(210),F(210)), 'six_estimates':(min(photos),max(photos)),
            'photo_stress':(low,high)}
    x=scope['median_x']
    fac=180/(x[4]-x[0])
    a,b=(x[3]-x[1])*fac,(x[3]-x[2])*fac
    waves={'48_trace_tooth':states(48,48,a,b),
           '48_test_tooth':states(48,48,4,F('1.6')),
           '54_trace_tooth':states(54,54,a,b),
           '54_test_tooth':states(54,54,4,F('1.6')),
           'trace_2008':states((x[5]-x[4])*fac,(x[3]-x[0])*fac,a,b)}
    seen=[]
    checked=0
    cross_checks=0
    for (model,bounds),inverted,(name,(lo,hi)) in product(waves.items(),(False,True),ranges.items()):
        possible=solve(bounds,inverted,lo,hi,False)
        robust=solve(bounds,inverted,lo,hi,True)
        checked+=check(bounds,inverted,lo,hi,possible,robust)
        if model!='trace_2008':
            width=int(model[:2])
            inner=(float(a),float(b)) if '_trace_' in model else (4,1.6)
            cross_checks+=compare_to_prior(width,inner,inverted,lo,hi,possible,robust)
        assert value(bounds,inverted,F(0)) is None
        assert not any(l<6<r for l,r in possible)
        for quantifier,pieces in (('some',possible),('all',robust)):
            for left,right in pieces:
                seen.append(dict(model=model,inverted=int(inverted),stop_set=name,
                                 criterion=quantifier,beta_open_from=round(float(left),6),
                                 beta_open_to=round(float(right),6)))
        if not inverted:
            assert all(any(l<v<r for l,r in robust) for v in (-1,-5,-10,-15,-20))
            if name=='photo_stress' and model.startswith(('48_','54_')):
                assert (180-lo,0) in robust
    results=dict(input_hashes=digests,stop_ranges={k:list(map(float,v)) for k,v in ranges.items()},
                 edges_from_plain_end={k:list(map(float,v)) for k,v in waves.items()},
                 independently_checked_points=checked,checks=len(waves)*2*len(ranges),
                 forward_model_checks=cross_checks,
                 semantics='beta = delta_BTDC + zero_error_ATDC, modulo 360',
                 boundary_convention='open; on-edge level unknown',
                 identified_mechanical_offset=None,identified_spark_advance=None)
    (OUT/'G28_intervaly.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
    with (OUT/'G28_intervaly.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=seen[0].keys())
        w.writeheader()
        w.writerows(seen)
    print(checked, 'independent probes,',len(seen),'open intervals')


if __name__=='__main__':
    main()
