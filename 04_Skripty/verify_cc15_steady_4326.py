"""Replay CC15 after lock. Read ROM bytes only. No ECU or programmer interface."""
import csv
import json
from collections import defaultdict
from hashlib import sha256

from compare_virtual_4326_2026_12_17 import OUT
from verify_reference_4326_2026_12_17 import acquire
from virtual_4326 import C167, OWN, REF, inputs, word

STATES = (0x06D6,0x07E2,0x0874,0x0980,0x09FC,0x0A78)
INTERVALS = (0xF7DC,0xF7C8,0xF7CC,0xF7D0,0xF7D4,0xF7D8)
# Entry, first fall-through address, long branch destination, threshold, source.
GATES = (
    (0x2726,0x273C,0x2824,4400,'P'),
    (0x2E76,0x2E8E,0x2F76,4400,'P'),
    (0x2878,0x2890,0x2978,16500,'D'),
    (0x2A10,0x2A28,0x2B10,16500,'D'),
    (0x2B90,0x2BB8,0x2CA0,16500,'D'),
    (0x2FCA,0x2FE2,0x30CA,16500,'D'),
    (0x3162,0x317A,0x3262,16500,'D'),
    (0x32E2,0x330A,0x33F2,16500,'D'),
)
SLOW = (
    (0x282C,0x2840,0x2870),(0x2988,0x299C,0x29CC),(0x2B20,0x2B34,0x2B64),
    (0x2DCC,0x2DE6,0x2DE0),(0x2F7E,0x2F92,0x2FC2),(0x30DA,0x30EE,0x311E),
    (0x3272,0x3286,0x32B6),(0x3520,0x353A,0x3534)
)
GATES += tuple((*g,62500,'D') for g in SLOW)


class Slice:
    """Subset for the six IRQ states and the period comparisons, no peripheral scheduling."""
    def __init__(self, rom):
        self.rom = rom
        self.m = defaultdict(int, {0xFF1E:65535,0xFF1C:0})
        self.r = [0]*16
        self.used = set()
        self.traps = []

    def u32(self, a):
        return self.m[a]+(self.m[a+2]<<16)

    def put32(self, a, v):
        self.m[a],self.m[a+2] = v&65535,(v>>16)&65535

    def run(self, start, ends):
        pc = start
        r,m,rom = self.r,self.m,self.rom
        stack = []
        cmp = carry = 0
        for _ in range(260):
            if pc in ends:
                return pc
            self.used.add(pc)
            op,arg = rom[pc:pc+2]
            hi,lo = arg>>4,arg&15
            w = word(rom,pc+2)
            pc += 4 if op in (0xC6,0xE6,0xF2,0xF3,0xF6,0xF7,0x8A,0x9A,0x22,0x32,0x02,
                              0x46,0x5A,0x4A,0x74,0xEA) else 2
            if op==0xC6:
                assert arg==0x87 and w==0
                stack.append(m[0xFF0E])
                m[0xFF0E]=0
            elif op==0xEC:
                stack.append(m[0xFE00+2*arg])
            elif op==0xFC:
                m[0xFE00+2*arg]=stack.pop()
            elif op==0xF2:
                if arg>=0xF0:
                    r[lo]=m[w]
                else:
                    m[0xFE00+2*arg]=m[w]
            elif op==0xF6:
                m[w]=r[lo] if arg>=0xF0 else m[0xFE00+2*arg]
            elif op==0xE6:
                if arg>=0xF0:
                    r[lo]=w
                else:
                    m[0xFE00+2*arg]=w
            elif op==0xF0:
                r[hi]=r[lo]
            elif op==0xE0:
                r[lo]=hi
            elif op in (0xF3,0xF7,0x09,0x49,0xE1):
                # Only RH3 is used by the modulo-four slot counter.
                assert arg in (0xF7,0x71,0x74,0x07)
                b=r[3]>>8
                if op==0xF3: b=m[w]&255
                if op==0x09: b=(b+1)&255
                if op==0x49: cmp=b-4
                if op==0xE1: b=0
                if op==0xF7: m[w]=(m[w]&0xFF00)|b
                r[3]=(r[3]&255)|(b<<8)
            elif op in (0x20,0x30,0x22,0x32,0x00,0x10,0x18,0x02):
                dst=lo if op&2 else hi
                val=m[w] if op&2 else (lo if op==0x18 else r[lo])
                if op&16: val+=carry
                v=r[dst]+(-val if op&32 else val)
                carry=int(not 0<=v<=65535)
                r[dst]=v&65535
            elif op==0x74:
                m[w]|=r[lo]
            elif op==0x5C:
                assert hi==1
                carry=r[lo]>>15
                r[lo]=(r[lo]*2)&65535
            elif op==0x1B:
                v=r[hi]*r[lo]
                m[0xFE0E],m[0xFE0C]=v&65535,v>>16
            elif op==0x40:
                cmp=r[hi]-r[lo]
            elif op==0x48:
                cmp=r[hi]-lo
            elif op==0x46:
                cmp=r[lo]-w
            elif op in (0x8A,0x9A):
                src=r[lo] if arg>=0xF0 else m[0xFD00+2*arg]
                assert w&255<128
                if ((src>>(w>>12))&1)==int(op==0x8A):
                    pc+=2*(w&255)
            elif op in (0x0D,0xED,0x8D,0x9D,0xFD,0xEA):
                cond=hi if op==0xEA else op>>4
                take={0:True,8:cmp<0,9:cmp>=0,14:cmp>0,15:cmp<=0}[cond]
                if take:
                    pc=w if op==0xEA else pc+2*(arg if arg<128 else arg-256)
            elif op in (0x5A,0x4A):
                src,dst=0xFD00+2*arg,0xFD00+2*(w&255)
                bit=1<<(w>>12)
                assert w>>12==(w>>8)&15
                if op==0x4A: m[dst]&=~bit
                m[dst]|=m[src]&bit
            elif op&15 in (14,15):
                address=0xFD00+arg*2 if arg<128 else 0xFF00+(arg-128)*2
                mask=1<<(op>>4)
                m[address]=(m[address]&~mask)|((op&1)*mask)
            elif op==0x9B:
                assert arg==0xC2
                self.traps.append(pc-2)  # CC12 math is not part of this capture slice.
            elif op==0xD1:
                assert arg==0x20  # no concurrent interrupts
            else:
                raise ValueError(f'Unsupported instruction {op:02X} {arg:02X} near {pc:04X}')
        raise RuntimeError('step budget exhausted')

    def edge(self, dt):
        # Supply a correct overflow word and T1 one tick after the latched CC15.
        t=(self.u32(0xF7C4)+dt)&0xFFFFFFFF
        self.m[0xF6BC]=((t+1)>>16)&65535
        self.m[0xFE9E]=t&65535
        self.m[0xFE52]=(t+1)&65535
        start=self.r[0]
        # Stop on entry to any error path, before its peripheral side effects.
        stop=self.run(start,{0xC20,0xC02,0x71A,0x826,0x8B8,0x9BC,0xA38,0xAC4})
        assert self.u32(0xF7C4)==t
        return stop


def new_cycle(rom,D,P,b,c,t):
    a=P-b-c
    lock=acquire(rom,a,b,c,t)
    assert lock and lock['D']==D
    cpu=Slice(rom)
    cpu.r[0]=STATES[0]
    cpu.m[0xFD6E]=lock['FD6E']
    cpu.m[0xF87C]=3
    for adr,x in ((0xF7C4,t),(0xF7F8,t-P),(0xF7F4,t-P-D),(0xF7C0,D),
                  (0xF7C8,P),(0xF7E8,P),(0xF7CC,lock['gap']),(0xF7DC,lock['gap'])):
        cpu.put32(adr,x)
    return cpu,[D-P,P,D-P,a,b,c]


def replay(rom,deg,D,t,turns):
    P=deg*D//180
    q=D//45
    cpu,steps=new_cycle(rom,D,P,q*3//5,q-q*3//5,t)
    assert sum(steps)==D*2
    rows=[]
    for turn in range(turns):
        for i,dt in enumerate(steps):
            assert cpu.r[0]==STATES[i]
            assert cpu.edge(dt)==0xC20
            assert cpu.r[0]==STATES[(i+1)%6]
            assert cpu.u32(INTERVALS[i])==dt
            assert cpu.u32(0xF7C0)==D
            if i==5:
                assert cpu.u32(0xF7E8)==P and cpu.m[0xFD6E]&0x34==0x24
                assert not cpu.m[0xFDF0]&0x1FF
            rows.append(dict(width_deg_if_D_180=deg,initial_t=t,turn=turn+1,handler=f'{STATES[i]:04X}',dt=dt,
                          timestamp=cpu.u32(0xF7C4),D=cpu.u32(0xF7C0),P1=cpu.u32(0xF7C8),
                          P2=cpu.u32(0xF7E8),gap1=cpu.u32(0xF7CC),gap2=cpu.u32(0xF7DC),
                          FD6E=f'{cpu.m[0xFD6E]:04X}',F87C=cpu.m[0xF87C]&255))
    assert cpu.traps==[0x7AE,0x862,0x94C,0xBF0]*turns
    return rows


def negative_controls(rom):
    results=[]
    for i,err in enumerate((0x71A,0x826,0x8B8,0x9BC,0xA38,0xAC4)):
        for dt in (9,10):
            cpu,steps=new_cycle(rom,1800,480,24,16,0x10010)
            for step in steps[:i]:
                assert cpu.edge(step)==0xC20
            stop=cpu.edge(dt)
            assert stop==(err if dt==9 else 0xC20)
            results.append(dict(state=f'{STATES[i]:04X}',ticks=dt,stop=f'{stop:04X}'))
    for tail,err in (((440,24,50),0x80),((600,24,10),0x100)):
        cpu,steps=new_cycle(rom,1800,480,24,16,0x10010)
        for step in steps[:3]+list(tail[:-1]):
            assert cpu.edge(step)==0xC20
        assert cpu.edge(tail[-1])==0xC02 and cpu.m[0xFDF0]==err
        assert cpu.m[0xFD6E]&0x20==0
        results.append(dict(tail=tail,stop='0C02',FDF0=f'{err:04X}'))
    return results


def verify_schedule(images):
    """Fixed external input. Simulate only phase dispatch and handler state transfers."""
    own,rom=images[OWN],images[REF]
    anchors = {
        0xE4:'fa002226',0x18C:'fa000c38',0x1707C:'1aacb0f0e6cb7300',
        0x17090:'0a904f0bd190e6280000',0x17268:'9bc60a93f050d180e6b93200',
        0x0690:'d180e6280000f22850f06fa86f90',0x06C6:'d1800ab9c0c0',
        0xBF8:'f68e50f0e6f0d606',0x381A:'e6f33226e6f0ca26e6f1762e',
        0x2622:'c608d6f8cc00f2f4c4f7f6f47ef79c03',
        0x2648:'e6390100e6f35226',0x2670:'22391effe6f37a26',
        0x2690:'22391effe6f39a26',0x26B8:'e03404f472fee6f33226',
        0x26C8:'9c00',0x2E18:'9c01',0x2D50:'e6f400e0f2f5e8f7',
        0x34A4:'e6f400e0f2f5c8f7',0x2CC0:'e6f40080f2f5c0f7',
        0x3412:'e6f40080f2f5c0f7'
    }
    for pc,h in anchors.items():
        assert all(im[pc:pc+len(h)//2]==bytes.fromhex(h) for im in images.values()),hex(pc)
    assert all(v[0x2622:0x26CA]==own[0x2622:0x26CA] for v in images.values())
    # Both subdispatchers are called once in each phase. Check direct call targets.
    for pc in (0x2642,0x266E,0x268E,0x269A):
        assert rom[pc]==0xBB and pc+2+2*rom[pc+1]==0x26C8
    for pc in (0x2644,0x2652,0x268A,0x26B4):
        assert rom[pc:pc+4]==bytes.fromhex('ca00182e')
    return {f'{pc:05X}':h for pc,h in anchors.items()}


def schedule(images,deg,D):
    # Start with the CC25 request forced at lock, then matches at T7=1,2,3,6.
    # Same-priority arbitration assumes CC15 first, and no lost or delayed events.
    cpu=Slice(images[REF])
    rom=cpu.rom
    P=deg*D//180
    assert P*180==deg*D
    cpu.put32(0xF7C0,D)
    cpu.put32(0xF7E8,P)
    jmp={start:(small,large) for start,small,large,_,_ in GATES}
    fixed={0x2CB8:0x2D42,0x2D48:0x2DC6,0x340A:0x3494,0x349C:0x351A,
           0x2B6C:0x2B88,0x32BE:0x32DA}
    state=[word(rom,0x3820),word(rom,0x3824)]
    phase=word(rom,0x381C)
    rows=[]
    for index in range(17):
        n=index%4
        assert phase==(0x2632,0x2652,0x267A,0x269A)[n]
        t7=(6,1,2,3)[n] if index else 0
        if index: assert t7==target
        target=(1,t7+1,t7+1,t7+(rom[0x26B9]>>4))[n]
        edge=('0A78','06D6','07E2','0874')[n] if index else 'lock'
        row=dict(deg_if_D_180=deg,D=D,P=P,event=index,edge=edge,
                 phase=f'{phase:04X}',T7_match=t7,next_target=target)
        phase=word(rom,(0x264E,0x2676,0x2696,0x26C0)[n])
        for k,channel in enumerate(('CC5','CC4')):
            entry=state[k]
            pc=cpu.run(entry,set(jmp[entry])) if entry in jmp else fixed.get(entry,entry)
            assert rom[pc:pc+2]==bytes([0xE6,0xF0+k]), (hex(entry),hex(pc))
            state[k]=word(rom,pc+2)
            lo,hi=min(entry,pc),max(entry,pc)+4
            assert all(v[lo:hi]==rom[lo:hi] for name,v in images.items() if name!=OWN)
            row[channel]=f'{entry:04X}'
            row[channel+'_mov']=f'{pc:04X}'
            row[channel+'_next']=f'{state[k]:04X}'
            row[channel+'_own_span']=images[OWN][lo:hi]==rom[lo:hi]
        rows.append(row)
    return rows


def geometry(rom):
    # Choose a half-turn divisible by both 512 and 180. No real clock is assumed.
    D=23040
    phase=C167(rom)
    phase.put(0xF75A,111)
    phase.put(0xF75C,222)
    rows=[]
    for complement in range(256):
        a=255-complement
        delay=phase.compare(a,D)
        assert delay==45*(1+complement)
        phase.r[6]=phase.r[7]=complement
        phase.block(0x2D20,0x2D34)
        phase.block(0x3472,0x3486)
        assert phase.get(0xF76A)==phase.get(0xF770)==(111 if complement<136 else 222)
        row=dict(complement=complement,command=a,delay_D=delay,deg_after_anchor=delay*180/D,
                 minimum_source='F75A' if complement<136 else 'F75C')
        for deg in (48,54):
            P=D*deg//180
            secondary=phase.compare(a,P,True)
            # Compare unwrapped algebra only. The actual register is unsigned 16-bit.
            diff=(7*P+4)//8-(P*a*502+32768)//65536
            assert secondary==diff%65536
            row[f'predicted_P_{deg}']=P
            row[f'P_{deg}_raw_register']=secondary
            row[f'P_{deg}_unwrapped']=diff
            row[f'P_{deg}_plus_unwrapped_minus_D']=P+diff-delay
        rows.append(row)
    stats={}
    for deg in (48,54):
        first=next(x for x in rows if x['delay_D']>=x[f'predicted_P_{deg}'])
        stats[deg]=dict(first_complement_at_or_after_P=first['complement'],
                        intercept_error_T1=rows[-1][f'P_{deg}_plus_unwrapped_minus_D'],
                        first_negative_P_command=min(x['command'] for x in rows if x[f'P_{deg}_unwrapped']<0))
    assert [s['first_complement_at_or_after_P'] for s in stats.values()]==[136,153]
    assert [s['intercept_error_T1'] for s in stats.values()]==[0,1440]
    return D,rows,stats


def main():
    if not __debug__: raise RuntimeError('Assertions required')
    images,_=inputs()
    rom=images[OWN]
    assert all(v[0x48C:0xC22]==rom[0x48C:0xC22] for v in images.values())
    assert rom[0x48C:0x492]==bytes.fromhex('9ae001f00d1c')
    assert rom[0x4C6:0x4CA]==bytes.fromhex('ea00d405')
    assert rom[0x184:0x188]==bytes.fromhex('fa00023f')
    assert rom[0x3F08:0x3F0C]==bytes.fromhex('8ae007f0')
    rows=[]
    for deg in (48,54):
        for D in (1800,4500,9000,15300,16200,18000,22500,36000):
            for t in (0x10010,0xFFFE,0xFFFFFFFF-(D-deg*D//180),0x80000000):
                rows.extend(replay(rom,deg,D,t,4))
    gates=[]
    for start,short,long,threshold,key in GATES:
        end=short+4
        assert all(v[start:end]==images[REF][start:end] for k,v in images.items() if k!=OWN)
        direct=rom[start:end]==images[REF][start:end]
        gate=Slice(rom if direct else images[REF])
        for x in (0,1,threshold-1,threshold,threshold+1,62500,65535,65536,0x10001,0xFFFFFFFF):
            gate.put32(0xF7E8 if key=='P' else 0xF7C0,x)
            assert gate.run(start,{short,long})==(short if x<threshold else long)
        gates.append(dict(pc=f'{start:04X}',key=key,threshold=threshold,
                          own=direct,short=f'{short:04X}',long=f'{long:04X}'))
    assert rom[0x2D20:0x2D34]==bytes.fromhex('46f688009d03f2f45af70d02f2f45cf7f6f46af7')
    assert rom[0x3472:0x3486]==bytes.fromhex('46f788009d03f2f45af70d02f2f45cf7f6f470f7')
    d,calcs,around=geometry(rom)
    anchors=verify_schedule(images)
    dispatch=[]
    for D in (1800,14400,15300,16200,16500,18000,36000):
        pair=[schedule(images,deg,D) for deg in (48,54)]
        for seq in pair:
            assert [(r['CC5'],r['CC4']) for r in seq[-4:]]==[(r['CC5'],r['CC4']) for r in seq[-8:-4]]
            dispatch.extend(seq)
        for r,s in zip(*pair):
            assert r['edge']==s['edge']
            if r['event']>=8:
                assert (r['CC5'],r['CC4'])==(s['CC5'],s['CC4'])
    report=dict(sha256={k:sha256(v).hexdigest() for k,v in images.items()},
                rows=len(rows),turns_per_width=len(rows)//12,
                gates=gates,cutoff_D=d,cutoff=around,physical_TDC=None,
                controls=negative_controls(rom),anchors=anchors,dispatch_rows=len(dispatch))
    for file,items in (('cc15_prubeh.csv',rows),('cc25_faze.csv',dispatch),('cc5_hranice.csv',calcs)):
        with (OUT/file).open('w',encoding='utf-8-sig',newline='') as fp:
            writer=csv.DictWriter(fp,fieldnames=items[0].keys())
            writer.writeheader()
            writer.writerows(items)
    (OUT/'cc15_overeni.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(len(rows),around,[x['pc'] for x in gates if not x['own']])


if __name__=='__main__':
    main()
