"""Pair diagnostic fields with the two steady G28 windows. Offline only."""
import csv
import json
import hashlib
import itertools
from pathlib import Path

from virtual_4326 import C167, OWN, REF, inputs, word
from verify_cc15_steady_4326 import replay, schedule, verify_schedule, OUT

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / '02_Stazene_podklady/MPI_Simos_2P.pdf'
# Transcribed independently from the printed Czech manual 01-23, 05.99.
FIELDS = {'015.3': '1/4', '015.4': '2/3', '016.3': '2/3', '016.4': '1/4'}
SHORT = {'06D6': ('CC4', '340A', 0x3412, 7, 0xF774, 'plain'),
         '0874': ('CC5', '2CB8', 0x2CC0, 6, 0xF76E, 'split')}


def exact(rom, address, data):
    b = bytes.fromhex(data)
    assert rom[address:address+len(b)] == b, hex(address)


def source_checks(images):
    assert hashlib.sha256(MANUAL.read_bytes()).hexdigest() == (
        '70cae5bf68e51c2562995861311d7e7ddae35437515c453ed502388a6464c7ca')
    ranges = [(0x06C0,0x0C22),(0x2622,0x26CA),(0x3812,0x382A),
              (0xACF6,0xAD9E),(0x1BF26,0x1BF46),(0x16CA8,0x16D08),
              (0x19886,0x198A6),(0x19A44,0x19AE0),(0x2CC0,0x2D1A),
              (0x3412,0x346C),(0x16E88,0x16EAA),(0x18127,0x1812D),
              (0x3F08,0x3FA0),(0x0CBE,0x0CC6),(0x2008,0x2016),(0x2452,0x2460)]
    for lo,hi in ranges:
        assert all(r[lo:hi]==images[OWN][lo:hi] for r in images.values()), hex(lo)
    rom=images[OWN]
    verify_schedule(images)
    exact(rom,0x19886,'47f61200 ea202c9a 47f61100 ea20709a 47f61000 ea209c9a 47f60f00 ea20c09a')
    exact(rom,0x3826,'e6f272f8')
    exact(rom,0x2656,'0821 46f276f8 3d02 e6f272f8 a982 c086')
    exact(rom,0x269C,'0821 46f276f8 3d02 e6f272f8 a982 c087')
    exact(rom,0x2CE4,'2056')
    exact(rom,0x3436,'2057')
    exact(rom,0x6C0,'e137 f7f77cf8')
    assert [pc for pc in range(0,0x1C564,2) if rom[pc:pc+2]==b'\x9b\xc6']==[0x17268]
    for ptr in (0xF8D6,0xF8DA,0xF8E2,0xF8E4):
        hits=[pc for pc in range(2,0x1C564,2) if word(rom,pc)==ptr]
        assert hits==([0x2624,0x380E] if ptr==0xF8D6 else [])
    return {f'{a:05X}-{b-1:05X}':hashlib.sha256(rom[a:b]).hexdigest() for a,b in ranges}


def assign(rom, tags, base=173):
    """Run distinct corrections from E2E9..EC to both diagnostics and the four bytes."""
    app=C167(rom)
    app.r[0]=0xED00
    app.memory[0xE2C5]=base
    for k,t in enumerate(tags):
        app.memory[0xE2E9+k]=t
        app.memory[0xED01+k]=0
        app.put(0xE1F0+2*k,(21+k)<<8)
    app.block(0xACF6,0xAD9E)
    app.block(0x16CA8,0x16D08)
    fields={}
    for group,lo,hi in ((15,0x19AC0,0x19AE0),(16,0x19A9C,0x19ABC)):
        app.block(lo,hi)
        for field in (3,4):
            fields[f'{group:03d}.{field}']=app.memory[0xE679+field]
    order=[tags.index(fields[f]) for f in FIELDS]
    assert order==[0,3,1,2]
    pairs={slot:FIELDS[f] for slot,f in zip(order,FIELDS)}
    app.block(0x19A70,0x19A98)
    order17=[app.memory[0xE67A+i]-21 for i in range(4)]
    assert order17==[0,3,1,2]
    output=[app.memory[0xF872+k] for k in range(4)]
    assert output==[255-(base+t-128) for t in tags]
    return pairs,output,order17


def advance_pointer(irq,pc):
    # Only the two instructions absent from C167.block are modeled here.
    # 08 21 ADD R2,#1 ; A9 82 MOVB RL4,[R2].
    irq.r[2]=(irq.r[2]+1)&65535
    irq.block(pc+2,pc+12)
    ptr=irq.r[2]
    assert 0xF872 <= ptr <= 0xF875
    irq.put_byte(8,irq.memory[ptr])
    irq.block(pc+14,pc+16)
    return ptr-0xF872


def trace(rom,period,degree,tags,dispatch,edges):
    pairs,values,_=assign(rom,tags)
    irq=C167(rom)
    irq.block(0x3826,0x382A)
    for k,v in enumerate(values):
        irq.memory[0xF872+k]=v
    loaded={}
    results=[]
    for e,ev in zip(edges,dispatch[1:],strict=True):
        key=e['handler']
        assert key==ev['edge']
        if key not in SHORT:
            continue
        channel,entry,pc,reg,address,segment=SHORT[key]
        # 2652 calls CC4 before loading R6. 269A calls CC5 before loading R7.
        if ev[channel]==entry and reg in loaded:
            slot=loaded[reg]
            assert slot==e['F87C']
            assert irq.r[reg]==values[slot]
            irq.put(0xF7C0,e['D'])
            irq.r[8]=irq.r[9]=0
            irq.block(pc,pc+90)
            compare=irq.get(address)
            expected=(period+1)//2-((255-values[slot])*period+256)//512
            assert compare==expected
            assert pairs[slot]==('1/4' if segment=='plain' else '2/3')
            results.append(dict(width_deg=degree,D=period,turn=e['turn'],edge=key,
                                segment=segment,channel=channel,callback=entry,
                                slot=slot,stored=f'{0xF872+slot:04X}',source=f'{0xE2E9+slot:04X}',
                                pair=pairs[slot],command=255-values[slot],delay_T1=compare))
        update,other=(0x2656,6) if key=='06D6' else (0x269C,7)
        loaded[other]=advance_pointer(irq,update)
    steady=[row for row in results if row['turn']>=3]
    assert [row['slot'] for row in steady]==[0,1,2,3]
    return steady


def relative_checks(rom):
    # Injection path only. Identify both exact D*v/30 divisions and their destinations.
    start=bytes.fromhex('f2f3c0f7 1b35 e6f31e00 7b33 f2f30cfe 5c13 16070000 f2f50efe f6f5')
    end=bytes.fromhex('f2f3c0f7 1b34 e6f31e00 7b33 f2f30cfe 5c13 16070000 f2f40efe f6f4')
    sites={}
    for pc in range(0xCC8,0x1F82,2):
        if rom.startswith(start,pc):
            assert rom.startswith(end,pc+30)
            dest=word(rom,pc+28)
            assert dest in (0xF74E,0xF750) and word(rom,pc+58)==dest+4
            sites[f'{pc:04X}']=[f'{dest:04X}',f'{dest+4:04X}']
    assert len(sites)==18
    exact(rom,0xCBE,'f2f3c4f7 f6f34cf7')
    exact(rom,0x2008,'f2f24ef7 f032 02f24cf7 f6f286fe')
    exact(rom,0x2452,'f2f252f7 f032 02f24cf7 f6f28cfe')
    exact(rom,0x3F08,'8ae007f0')
    for pc in (0x3F22,0x3F6C):
        exact(rom,pc,'f207c0f7 f206c2f7 e6f11e00 7b11 f2f10cfe 5c11 16070000 f2f10efe')
    exact(rom,0x3F4A,'f2f19efe f6f198fe')
    windows={f'{a:05X}':sorted(set(rom[a:a+64])) for a in range(0x115E8,0x116E8,64)}
    counts={}
    for command in range(256):
        c=C167(rom)
        c.memory[0xE2C5]=command
        c.block(0x19A44,0x19E00)
        q=c.memory[0xE67D]
        assert q==min(64,(command+17)//4)
        counts.setdefault(q,[]).append(command)
    assert len(counts)==61
    return dict(injection_sites=sites,window_values=windows,diagnostic_018_4=counts)


def rotation_test(images,relative):
    """Keep the timing trace fixed and shift only the unobserved mechanical origin."""
    D=9000
    degree=48
    scale=D//180
    dispatch=schedule(images,degree,D)
    sample_data=json.loads((OUT/'rysky_G28.json').read_text(encoding='utf-8'))
    assert sample_data['observations']==dict(assumed_zero_signal_V=0.7,supply_V=5.0,
                                             reported_end_signal_V=5.0)
    stops=[point[k] for point in sample_data['picture'].values()
           for k in ('bolt_deg','circle_deg')]
    rom=images[OWN]
    samples=replay(rom,degree,D,0xFFFE,4)
    events=[e for e in samples if e['handler'] in ('06D6','07E2','0874','0A78')]
    channels=trace(rom,D,degree,(128,127,126,125),dispatch,events)
    cycle=[e for e in samples if e['turn']==3]
    ref=cycle[0]['timestamp']
    wave=[(e['timestamp']-ref)/scale for e in cycle]
    assert wave==[0,48,180,224,226.4,228]
    def level(angle):
        return 'L' if sum(x<=angle%360 for x in wave)%2 else 'H'
    # Demonstration at two arbitrary offsets, not fitted angles or suggestions.
    cases=[]
    for offset in (42,46):
        tdc=ref+scale*offset
        assert level(offset)=='L'
        assert all(level(offset+s)=='H' for s in stops)
        main=channels[0]
        assert main['slot']==0 and main['edge']=='06D6'
        # Illustrative CC12 window. Normal branch, no late compare. The numeric
        # example is a valid start/end combination from the 0/2 table pair.
        start,end=next((x,y) for x,y in zip(rom[0x11628:0x11668],rom[0x116A8:0x116E8])
                       if x==3 and y>=6)
        knock_base=cycle[1]['timestamp']
        q=D//30
        payload=next(raw for raw,commands in relative['diagnostic_018_4'].items()
                     if main['command'] in commands)
        ecu=dict(capture_T1=[e['timestamp'] for e in cycle],
                 example_compare_unwrapped_T1=ref+main['delay_T1'],
                 example_knock_window_T1=[knock_base+q*v for v in (start,end)],
                 injection_delays_T1=[D*v//30 for v in (10,60)],group_018_4=payload,
                 start=level(offset),stops=[level(offset+s) for s in stops])
        cases.append(dict(hypothetical_lead_deg=offset,unobserved_TDC_T1=tdc,
                          first_rise_after_zero_deg=degree-offset,observables=ecu))
    assert cases[0]['observables']==cases[1]['observables']
    assert cases[1]['unobserved_TDC_T1']-cases[0]['unobserved_TDC_T1']==4*scale
    # Even granting an exact second rising edge at 210 degrees, it could be
    # either of the rises on the split half-turn. The first rise was not logged.
    exact_stop=[]
    for stop in (210,*stops):
        examples=[]
        for rise in (3,5):
            phi=wave[rise]-stop
            assert level(phi)=='L'
            assert (level(phi+stop-0.01),level(phi+stop+0.01))==('L','H')
            earlier=[x-phi for x in wave if phi<x<phi+stop-0.001]
            assert earlier and 0<earlier[0]<=48
            examples.append(dict(rising_edge_number=rise+1,earlier_edge_count=len(earlier),
                                 first_rise_after_zero_deg=round(earlier[0],4)))
        assert examples[0]['earlier_edge_count']==2 and examples[1]['earlier_edge_count']==4
        exact_stop.append(dict(stop_deg=stop,synthetic_cases=examples))
    return dict(D=D,scale=scale,test_wave_deg=wave,end_positions_deg=stops,cases=cases,
                if_stop_were_exact_rising_edge=exact_stop)


def main():
    if not __debug__: raise RuntimeError('Assertions required')
    images,inventory=inputs()
    spans=source_checks(images)
    permutations=list(itertools.permutations((128,127,126,125)))
    rows=[]
    tests=0
    relative=relative_checks(images[OWN])
    for r in images.values():
        assert relative_checks(r)['injection_sites']==relative['injection_sites']
    for degree,D in itertools.product((48,54),(1800,4500,9000,14400,15300,16200)):
        dispatch=schedule(images,degree,D)
        for name,rom in images.items():
            capture=replay(rom,degree,D,0xFFFE,4)
            edges=[e for e in capture if e['handler'] in ('06D6','07E2','0874','0A78')]
            for tags in permutations:
                seq=trace(rom,D,degree,tags,dispatch,edges)
                tests+=len(seq)
                if tags==permutations[0] and name==OWN:
                    rows.extend(seq)
    assert tests==4608 and len(rows)==48
    _,_,group17=assign(images[OWN],permutations[0])
    report=dict(runs=tests//4,events=tests,own_spans=spans,diag_manual_015_016=FIELDS,
                diagnostic_017_word_indices=group17,relative=relative,
                channel_pairs={'CC4':'1/4','CC5':'2/3'},absolute_deg=None,
                demonstration=rotation_test(images,relative),
                status=inventory['counts'])
    with (OUT/'G28_dvojice.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    (OUT/'G28_dvojice.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(tests,'events. Example:',rows[:2])


if __name__=='__main__':
    main()
