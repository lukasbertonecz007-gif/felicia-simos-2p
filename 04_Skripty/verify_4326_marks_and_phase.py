"""Re-check pulley paint positions and identifiability of the G28 phase offline.

Default uses the recorded landmarks. --photos re-detects the paint centroids
in the three original front views without generating or changing any image.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import median
from itertools import product

from virtual_4326 import inputs, OWN

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '03_Analyzy/RE_2026-12-17'
# Bolt centre, fixed/mobile blue samples, manually selected visible rim points.
# These are different views of the same end position, not successive crank events.
SAMPLES = {
    '8633': ((250,379),(137,153),(247,572),
             [(246,155),(322,168),(391,206),(444,276),(468,362),(458,430),
              (422,496),(355,558),(250,591),(155,575),(85,527),(45,459),
              (31,375),(49,289),(91,226)]),
    '8634': ((230,495),(119,316),(218,681),
             [(261,282),(336,307),(402,368),(437,452),(433,539),(405,598),
              (342,661),(282,689),(219,700),(133,677),(62,617),(25,538),
              (23,454),(50,382),(87,342)]),
    '8635': ((243,492),(133,312),(229,679),
             [(274,279),(354,310),(420,377),(447,451),(442,538),(406,605),
              (353,657),(290,687),(231,697),(148,679),(80,630),(44,549),
              (38,461),(57,396),(88,351)])
}


def blue_centres(name, points):
    import cv2
    import numpy as np
    from PIL import Image
    path, = (ROOT/'.codex-attachments').rglob(name+'.jpg')
    with Image.open(path) as image:
        assert image.size==(560,1280)
        red,green,blue=np.asarray(image.convert('RGB'),dtype=np.int16).transpose(2,0,1)
    centers=[]
    for level in (25,35,40):
        mask=(blue-red>level)&(blue-green>-12)&(green-red>5)&(blue>135)
        _,_,stats,xy=cv2.connectedComponentsWithStats(mask.astype('uint8'))
        pair=[]
        for px,py in points:
            ids=[j for j,(x,y) in enumerate(xy) if abs(x-px)<20 and abs(y-py)<28]
            i=max(ids,key=lambda j:stats[j,-1])
            assert stats[i,-1]>=50
            pair.append(xy[i].tolist())
        centers.append(pair)
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),centers=centers)


def angle(origin, point):
    return math.degrees(math.atan2(point[1]-origin[1],point[0]-origin[0]))


def separation(origin, a, b):
    return (angle(origin,b)-angle(origin,a))%360


def circle(points):
    # Algebraic least-squares fit, approximate projected centre only.
    mx,my=[sum(col)/len(col) for col in zip(*points)]
    x2=y2=xy=kx=ky=0
    for x,y in points:
        x-=mx
        y-=my
        x2+=x*x
        y2+=y*y
        xy+=x*y
        kx+=x*(x*x+y*y)/2
        ky+=y*(x*x+y*y)/2
    det=x2*y2-xy**2
    center=(mx+(kx*y2-ky*xy)/det,my+(ky*x2-kx*xy)/det)
    radii=[math.dist(point,center) for point in points]
    return center, max(radii)-min(radii)


def photos(recheck):
    result={}
    for name,(bolt,fixed,moving,points) in SAMPLES.items():
        center,spread=circle(points)
        raw=separation(bolt,fixed,moving)
        fit=separation(center,fixed,moving)
        # Sensitivity, not a confidence interval. Does not correct parallax.
        vals=[]
        for o in (bolt,center):
            for dx,dy,ax,ay,bx,by in product((-4,4),repeat=6):
                vals.append(separation((o[0]+dx,o[1]+dy),(fixed[0]+ax,fixed[1]+ay),
                                       (moving[0]+bx,moving[1]+by)))
        rec=dict(bolt=bolt,fixed=fixed,moving=moving,circle_center=center,
                 radius_spread_px=spread,bolt_deg=raw,circle_deg=fit,
                 coordinate_test_deg=[min(vals),max(vals)])
        if recheck:
            pix=blue_centres(name,(fixed,moving))
            for a,b in pix['centers']:
                assert math.dist(a,fixed)<4 and math.dist(b,moving)<4
            rec['pixels']=pix
        result[name]=rec
    return result


def edges(width,split_first,inner):
    # Formation of the two low windows, relative to a main falling edge.
    start=0 if split_first else 180
    a,b=inner
    return sorted([0,width,180,180+width,start+width-a,start+width-b])


def transitions(wave,lead,stop):
    # lead = angle by which reference falling edge precedes the assumed zero.
    return sorted((e-lead)%360 for e in wave if 0<(e-lead)%360<=stop)


def is_low(wave,phase):
    return sum(e<=phase%360 for e in wave)%2==1


def run():
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('--photos',action='store_true')
    args=parser.parse_args()
    images,inventory=inputs()
    ids={k:[rom[a:a+n].decode('ascii') for a,n in ((0x18000,7),(0x1007F,4),(0x18014,10))]
         for k,rom in images.items()}
    assert ids[OWN]==['5WP4326','7014','047906030N']
    picture=photos(args.photos)
    estimates=[v[k] for v in picture.values() for k in ('bolt_deg','circle_deg')]
    low=min(v['coordinate_test_deg'][0] for v in picture.values())
    high=max(v['coordinate_test_deg'][1] for v in picture.values())
    assert 180<low<high<240
    trace=json.loads((OUT/'oscilogram_2008.json').read_text(encoding='utf-8'))
    x=trace['median_x']
    inner=[(x[3]-x[n])*180/(x[4]-x[0]) for n in (1,2)]
    cases=[]
    observed=[(v-x[0])*180/(x[4]-x[0]) for v in x]
    for width in (48,54,'trace_2008'):
        for split_first in (True,False):
            if width=='trace_2008':
                wave=sorted((e+(0 if split_first else 180))%360 for e in observed)
            else:
                wave=edges(width,split_first,inner)
            longest=max(b-a for a,b in zip(wave,wave[1:]+[360]))
            if width!='trace_2008':
                assert longest==180-width
            assert low>longest
            for inverted in (False,True):
                for stop in (low,median(estimates),high):
                    options=[]
                    for j in range(3600):
                        lead=j/10
                        if is_low(wave,lead)==inverted or is_low(wave,lead+stop)!=inverted:
                            continue
                        crossings=transitions(wave,lead,stop)
                        assert len(crossings)>=3 and len(crossings)%2
                        options.append(len(crossings))
                    assert options
                    cases.append(dict(width_deg=width,split_first=split_first,
                                      inverted=inverted,stop_deg=round(stop,3),max_gap=round(longest,3),
                                      possible_transition_counts=sorted(set(options))))
    # Distinct exact alignments with identical readings at all three projected angles.
    examples=[]
    for lead in (30,38):
        for first in (True,False):
            wave=edges(48,first,inner)
            assert is_low(wave,lead)
            assert all(not is_low(wave,lead+a) for a in estimates)
            crossings=transitions(wave,lead,210)
            examples.append(dict(hypothetical_lead=lead,split_first=first,
                                 crossing_angles=[round(c,3) for c in crossings]))
    opening,closing=-22,17
    valves=dict(intake_open=opening,exhaust_close=closing,overlap=closing-opening,
                midpoint=(opening+closing)/2,intake_duration=22+180+52,
                exhaust_duration=57+180+17,check_clearance_mm=0.43)
    assert len(cases)==36
    out=dict(rom_id=ids,inventory=inventory['counts'],picture=picture,
             observations=dict(assumed_zero_signal_V=0.7,supply_V=5.0,reported_end_signal_V=5.0),
             nominal_stop_deg=median(estimates),two_level_model_cases=cases,
             illustrative_examples_only=examples,nominal_valves_136M=valves,
             measured_TDC_to_edge_deg=None,absolute_ignition_deg=None)
    dest=OUT/'rysky_G28.json'
    if not args.photos and dest.exists():
        # The default reproducibility run leaves the full photo audit intact.
        old=json.loads(dest.read_text(encoding='utf-8'))
        for name,record in old['picture'].items():
            record.pop('pixels',None)
        assert old==json.loads(json.dumps(out))
    else:
        dest.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('angles:',estimates, 'sensitivity:',low,high)
    print('example events:',examples)
    print('event counts:',sorted({n for z in cases for n in z['possible_transition_counts']}))


if __name__=='__main__':
    run()
