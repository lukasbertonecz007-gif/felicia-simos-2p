"""Read Fig. 1 of Dziubinski et al. (2008) or reconstruct the audit from the retained coordinates."""
import argparse
import csv
import hashlib
import itertools
import json
import statistics
from pathlib import Path

from verify_cc15_steady_4326 import Slice, STATES, OUT
from verify_reference_4326_2026_12_17 import acquire
from virtual_4326 import inputs, OWN

SOURCE = 'https://www.combustion-engines.eu/pdf-117280-46474?filename=Computerized-diagnostic-f.pdf#page=3'
DIGEST = '699871c3f7462872d0e038dd27dc5ffee5e65461608994013bb561f8747d1c78'
COORDS = OUT/'oscilogram_2008_hrany.csv'


def extract(path):
    from pypdf import PdfReader
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Different PDF. Verify identity, geometry and trace before use.')
    image = PdfReader(path).pages[2].images[0].image
    assert image.size == (1394,623)
    pixels = image.convert('RGB').load()
    for level in (50,80,110,140):
        for y in range(201,267):
            xs=[]
            for x in range(97,1022):
                r,g,b=pixels[x,y]
                if b-max(r,g)>=level:
                    xs.append(x)
            groups=itertools.groupby(enumerate(xs),lambda t:t[1]-t[0])
            edges=[]
            for _,group in groups:
                seq=[x for _,x in group]
                edges.append((seq[0]+seq[-1])/2)
            if len(edges)==6:
                yield [level,y]+edges


def widths(edges):
    x0,_,_,x3,x4,x5=edges
    return [180*(x3-x0)/(x4-x0),180*(x5-x4)/(x4-x0)]


def limits(values):
    return [[round(min(arr),4),round(max(arr),4)] for arr in zip(*values)]


def replay(rom,edges,scale):
    # No actual T1 rate needed. No completion of the partial revolution by repeating points.
    a,b,c,gap,plain=[round((v-u)*scale) for u,v in zip(edges,edges[1:])]
    t=0x20000
    lock=acquire(rom,a,b,c,t)
    assert lock is not None
    cpu=Slice(rom)
    cpu.r[0]=STATES[0]
    cpu.m[0xFD6E]=lock['FD6E']
    cpu.m[0xF87C]=3
    for adr,x in ((0xF7C4,t),(0xF7F8,t-lock['P']),(0xF7F4,t-lock['P']-lock['D']),
                  (0xF7C0,lock['D']),(0xF7C8,lock['P']),(0xF7E8,lock['P']),
                  (0xF7CC,lock['gap']),(0xF7DC,lock['gap'])):
        cpu.put32(adr,x)
    for k,dt in enumerate((gap,plain)):
        assert cpu.edge(dt)==0xC20 and cpu.r[0]==STATES[k+1]
    D=cpu.u32(0xF7C0)
    assert (D,cpu.u32(0xF7E8),cpu.u32(0xF7C8))==(a+b+c+gap,a+b+c,plain)
    return dict(scale=scale,initial_D=lock['D'],measured_interval_D=D,
                P_split=cpu.u32(0xF7E8),P_plain=cpu.u32(0xF7C8),
                equivalent_widths=[180*cpu.u32(k)/D for k in (0xF7E8,0xF7C8)])


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('--pdf',type=Path)
    path=parser.parse_args().pdf
    if path:
        rows=list(extract(path))
    else:
        with COORDS.open(encoding='ascii',newline='') as fp:
            it=csv.reader(fp)
            next(it)
            rows=[[int(r[0]),int(r[1]),*map(float,r[2:])] for r in it]
    assert len({tuple(r[:2]) for r in rows})==len(rows)
    edges=[statistics.median(c) for c in zip(*(r[2:] for r in rows))]
    assert edges==[349,427.5,435.5,440.5,694.5,784.5]
    images,_=inputs()
    checks=[]
    for scale in (10,20,50,100):
        result=replay(images[OWN],edges,scale)
        assert all(replay(rom,edges,scale)==result for rom in images.values())
        assert result['equivalent_widths']==widths(edges)
        checks.append(result)
    unique=sorted(set(tuple(r[2:]) for r in rows))
    for e in unique:
        assert replay(images[OWN],e,20)['equivalent_widths']==widths(e)
    # Stress-test reading precision only. No estimate of rotational irregularity.
    corners=[widths([x+d for x,d in zip(edges,v)]) for v in itertools.product((-2,2),repeat=6)]
    D=edges[4]-edges[0]
    report=dict(source=SOURCE,pdf_sha256=DIGEST,figure='p. 27 Fig. 1, image 0, page index 2',
                retained=len(rows),attempted=264,unique_readouts=len(unique),median_x=edges,
                D_falling_px=D,D_rising_px=edges[5]-edges[3],
                widths_if_uniform_and_D_180=widths(edges),
                widths_if_rising_denominator=[angle*D/(edges[5]-edges[3]) for angle in widths(edges)],
                observed_readout_limits=limits(map(widths,unique)),two_pixel_stress=limits(corners),
                expected_pixels={w:D*w/180 for w in (48,54)},replay=checks,
                sha256_rom={k:hashlib.sha256(v).hexdigest() for k,v in images.items()},
                physical_TDC=None,engine_code=None,ecu_number=None)
    if path:
        with COORDS.open('w',newline='',encoding='ascii') as fp:
            writer=csv.writer(fp)
            writer.writerow(['blue_margin','y','down','up_inner','down_inner','up','down_next','up_next'])
            writer.writerows(rows)
    (OUT/'oscilogram_2008.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
