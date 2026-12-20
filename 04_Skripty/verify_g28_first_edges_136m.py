"""First-edge tests for the 5WP4326 CC15 path. Read-only ROM inputs.

The initial levels are synthetic alternatives, not measurements of the sensor.
Do not model events during the supply ramp, ADC, T6 timeouts or ignition.
"""
import csv
import json
from hashlib import sha256
from pathlib import Path

from virtual_4326 import OWN, inputs, word
from verify_cc15_steady_4326 import Slice
from verify_reference_4326_2026_12_17 import acquire, admitted

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'03_Analyzy/RE_2026-12-19'
TRACE=ROOT/'03_Analyzy/RE_2026-12-17/oscilogram_2008.json'


def exact(rom,pc,h):
    b=bytes.fromhex(h)
    if rom[pc:pc+len(b)]!=b:
        raise ValueError(f'Unexpected code at {pc:05X}')


def check_code(images):
    rom=images[OWN]
    spans=((0x7C,0x80),(0x180,0x184),(0x200,0x6CE),(0xC24,0xC5A),
           (0x1705E,0x170A0),(0x17D7E,0x17D82),(0x17322,0x17378),(0x3F02,0x3F1E))
    for a,b in spans:
        assert all(r[a:b]==rom[a:b] for r in images.values())
    for pc,h in {
        0x17D7E:'DA015E70',0x1705E:'9bc0',0x180:'fa004a0c',
        0xC4A:'c6087ef8 cc00 e6f00802 e105 fc08 fb88',
        0x17068:'2e37 6e37 f78e7df8',0x1707c:'1aacb0f0 e6cb7300',
        0x7C:'fa000002',0x200:'c6087ef8 cc00 9c00 3f37',
        0x23e:'8ae006f0',0x2bc:'8ae01bf0',0x3a0:'8ae01bf0',
        0x48c:'9ae001f0 0d1c',0x4c6:'ea00d405',0x516:'8a375d40',
        0x5D0:'2f37 5f37 9a376420',0x688:'e6f0d606',0x6a0:'f0ec f0fd f0ca f0db',
        0x270:'e6f07802',0x354:'e6f05c03',0x438:'e6f04004',
        0x3F08:'8ae007f0',
        0x17322:'f2fcc0ff 52fc62fd 56fc0044 66fc0047',
        0x1735E:'f2f4c0ff 52f462fd 56f40044 604c 66f40047 52f462fd f6f462fd'
    }.items(): exact(rom,pc,h)
    for pc in (0x20a,0x278,0x35c,0x448):
        exact(rom,pc,'f3f77df8 0971 9d02 e7f7ff00 f7f77df8')
    return {f'{a:05X}-{b-1:05X}':sha256(rom[a:b]).hexdigest() for a,b in spans}


def poll_test(rom):
    # 17322..17374: the first mask prevents bit 15 from participating,
    # the second also prevents it from updating the retained word.
    xor1,mask1=word(rom,0x1732C),word(rom,0x17330)
    xor2,mask2=word(rom,0x17368),word(rom,0x1736E)
    assert xor1==xor2==0x4400 and mask1==mask2==0x4700
    for raw in range(65536):
        for xor,mask in ((xor1,mask1),(xor2,mask2)):
            assert ((raw^xor)&mask)==((raw^xor^0x8000)&mask)
    return dict(mask_hex=f'{mask1:04X}',input_count_per_mask=65536,
                includes_P2_15=bool(mask1&0x8000))


def capture(cpu,index,level,now):
    # Replay the timer and pin parts of 0208, 0278, 035C, 0440. Do not execute
    # writes to unrelated SFRs/interrupts. Valid intervals, no lost edges.
    rom=cpu.rom
    stage=min(index,3)
    entry=(0x208,0x278,0x35c,0x440)[stage]
    assert cpu.r[0]==entry
    cpu.m[0xF87D]=min(255,cpu.m[0xF87D]+1)
    cpu.m[0xFE9E]=now&65535
    cpu.m[0xFE52]=(now+1)&65535
    cpu.m[0xF6BC]=((now+1)>>16)&65535
    pin_pc=(0x23e,0x2bc,0x3a0,0x48c)[stage]
    cpu.run((0x21a,0x288,0x36c,0x458)[stage],{pin_pc})
    assert cpu.u32(0xF7C4)==now&0xffffffff
    # P2.15 is SFR FFC0.15 (not an internal RAM bit).
    op,reg,rel,bit=rom[pin_pc:pin_pc+4]
    assert (reg,bit)==(0xe0,0xf0) and op in (0x8a,0x9a)
    pc=pin_pc+4+(2*rel if level==(op==0x8a) else 0)
    exit_pc=cpu.run(pc,{0x258,0x32a,0x342,0x40e,0x426,0x4fe,0x5d4})
    assert (cpu.m[0xFE48],cpu.r[1])==((0xff4c,2) if level else (0x1704,1))
    if stage<3:
        cpu.r[0]=word(rom,(0x272,0x356,0x43a)[stage])
        return None
    # No error flag at 0516. Only a high level enters the ratio test.
    assert exit_pc==(0x4fe if level else 0x5d4)
    triple=[cpu.r[j]+(cpu.r[j+1]<<16) for j in (14,12,10)]
    found=acquire(rom,*triple,now) if level else None
    assert bool(found)==bool(level and admitted(*triple))
    if found:
        cpu.r[0]=word(rom,0x68a)
    else:
        cpu.run(0x6a0,{0x6a8})
    return found


def drive(rom,intervals,first,model,invert,clock):
    """Intervals are times TO successive edges. Edge 0 is the long plain gap's start."""
    cpu=Slice(rom)
    cpu.r[0]=word(rom,0xC52)
    before=(1-first%2)^invert
    previous=before if model=='position' else int(model=='fixed_high')
    start=previous
    count=0
    for n in range(18):
        idx=(first+n)%6
        level=(idx%2)^invert
        clock+=intervals[idx]
        if previous==level:
            continue
        previous=level
        found=capture(cpu,count,level,clock)
        count+=1
        assert cpu.m[0xF87D]==count
        if found:
            assert cpu.r[0]==0x6d6
            return start,count,n+1,idx
    return start,count,18,None


def main():
    if not __debug__: raise RuntimeError('Assertions required')
    images,_=inputs()
    spans=check_code(images)
    poll=poll_test(images[OWN])
    coords=json.loads(TRACE.read_text(encoding='utf-8'))['median_x']
    # Recorded snippet has split pulse first and lacks the next large gap.
    # Close one synthetic cycle by assuming a second half-turn of the same length.
    a,b,c,g,s=[round((v-u)*20) for u,v in zip(coords,coords[1:])]
    patterns={'nominal48':[1320,480,1320,440,24,16],
              'nominal54':[1260,540,1260,500,24,16],
              'trace_extended':[g,s,a+b+c+g-s,a,b,c]}
    results=[]
    for label,seq in patterns.items():
        assert seq[1]+seq[2]==seq[0]+sum(seq[3:])
        for first in range(6):
            for model in ('position','fixed_low','fixed_high'):
                for invert in (0,1):
                    tests=[drive(rom,seq,first,model,invert,clock)
                           for rom in images.values() for clock in (0,0xffff,0x1ffff)]
                    assert len(set(tests))==1
                    initial,seen,physical,idx=tests[0]
                    results.append(dict(pattern=label,next_edge_index=first,model=model,
                                        inverted=invert,initial_level=initial,CC15_events=seen,
                                        target_edges_passed=physical,locked_index=idx))
    for r in results:
        if not r['inverted']:
            assert r['locked_index']==5 and r['CC15_events']>=4
        else:
            assert r['locked_index'] is None
    # A stable pin cannot add a capture transition. The ISR isn't invoked in
    # this case. No claim is made about power-supply transient edges.
    out=dict(rom_sha256={k:sha256(v).hexdigest() for k,v in images.items()},
             spans=spans,inputs=patterns,poll=poll,scenarios=len(results),
             replays=len(results)*len(images)*3,first_valid_capture_count=4,
             actual_sensor_power_on_behavior=None,physical_TDC=None)
    OUT.mkdir(exist_ok=True)
    (OUT/'G28_prvni_hrany.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    with (OUT/'G28_prvni_hrany.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=results[0].keys())
        w.writeheader()
        w.writerows(results)
    for model in ('position','fixed_low','fixed_high'):
        selected=[r for r in results if r['model']==model and not r['inverted']]
        print(model,len(selected),[r['target_edges_passed'] for r in selected[:6]])


if __name__=='__main__':
    main()
