"""Replay the two slow-speed compares relative to the measured crank edges only."""
from hashlib import sha256
from pathlib import Path
from itertools import product
import csv
import json

from virtual_4326 import C167, Lab, OWN, REF, inputs, word
from verify_cc15_steady_4326 import schedule, verify_schedule

OUT = Path(__file__).resolve().parents[1]/"03_Analyzy"/"RE_2026-12-18"
U = 65535
SLOTS = {
    4: (0x3272,0x32BE,0x32DE,0x36D0,0x3714,0x3766,0xF770,0xF877,0xFE88,7),
    5: (0x2B20,0x2B6C,0x2B8C,0x3580,0x35C4,0x3616,0xF76A,0xF876,0xFE8A,4)
}


def signed(v):
    return v-65536 if v>=32768 else v


class Compare(C167):
    """Only the instructions on the selected CC25 and CC4/5 branches.

    Explicit caller selects the code bank and models interrupt service times.
    No background task, coil, or unscheduled compare match is simulated.
    """
    def call(self,pc,fn):
        if fn==0x1C0BC:
            self.block(fn,0x1C0C8)
        else:
            super().call(pc,fn)

    def service(self,ch,handler,now):
        """One interrupt request at an explicitly supplied time. CP switching by caller."""
        _,_,_,first,second,_,_,sel,_,_=SLOTS[ch]
        irq=0xFF80+2*(ch-4)
        assert self.get(irq)&192==192
        self.put(irq,self.get(irq)&~128)
        self.put(0xFE52,now)
        caller=self.r
        self.r=handler
        pc=0x36C0 if ch==4 else 0x3570
        self.execute(pc,pc+4)
        entry=word(self.rom,(0x180C2 if ch==4 else 0x180BC)+self.memory[sel])
        assert entry in (first,second,SLOTS[ch][5])
        self.execute(entry,0x3808 if ch==4 else 0x36B8)
        self.r=caller

    def execute(self,pc,stop):
        r=self.r
        lhs=rhs=None
        for _ in range(90):
            if pc==stop: return
            op,arg=self.rom[pc:pc+2]
            hi,lo=arg>>4,arg&15
            w=word(self.rom,pc+2)
            bitaddr=(0xFD00 if arg<128 else 0xFE00)+arg*2
            self.trace.append(pc)
            nxt=pc+(4 if op in (0x8A,0x9A,0x0A,0xF2,0xF6,0xF7,0x02,0x22,0x42,0x46,0xE6,0xEA) else 2)
            if op in (0x8A,0x9A):
                assert w&255<128
                if ((self.get(bitaddr)>>(w>>12))&1)==int(op==0x8A):
                    nxt+=2*(w&255)
            elif op==0x0A:
                # BFLDL: immediate mask and data in increasing byte addresses.
                a=bitaddr
                mask=w&255
                self.put(a,(self.get(a)&~mask)|((w>>8)&mask))
            elif op&15 in (14,15):
                a=bitaddr
                self.put(a,(self.get(a)&~(1<<int(op>>4)))|((op&1)<<(op>>4)))
            elif op==0xF2: r[lo]=self.get(w)
            elif op==0xF6: self.put(w,r[lo])
            elif op==0xF7: self.memory[w]=self.byte(lo)
            elif op==0xE6: r[lo]=w
            elif op==0xE0: r[lo]=hi
            elif op==0xE1: self.put_byte(lo,hi)
            elif op==0xF0: r[hi]=r[lo]
            elif op==0x02: r[lo]=(r[lo]+self.get(w))&U
            elif op==0x22: r[lo]=(r[lo]-self.get(w))&U
            elif op==0x20: r[hi]=(r[hi]-r[lo])&U
            elif op==0x40: lhs,rhs=r[hi],r[lo]
            elif op==0x42: lhs,rhs=r[lo],self.get(w)
            elif op==0x46: lhs,rhs=r[lo],w
            elif op==0x48: lhs,rhs=r[hi],lo
            elif op==0xEA and arg==0: nxt=w
            elif op==0x0D: nxt+=2*signed(arg if arg<128 else arg+0xFF00)
            elif op in (0x8D,0x9D,0xAD,0xED):
                assert lhs is not None and arg<128
                if {0x8D:lhs<rhs,0x9D:lhs>=rhs,0xAD:signed(lhs)>signed(rhs),0xED:lhs>rhs}[op]:
                    nxt+=2*arg
            else: raise ValueError(f'Unsupported instruction at {pc:04X}: {op:02X} {arg:02X}')
            pc=nxt
        raise RuntimeError(f'Unexpected path near {pc:04X}')


def terms(rom,V,temp,rpm8):
    c=Compare(rom)
    c.memory.update({0xE252:V,0xE253:temp,0xE24E:rpm8,0xF696:rom[0x10095]})
    c.block(0x7C54,0x7CE6)
    width,mini,maxi,initial=(c.get(a) for a in range(0xF758,0xF760,2))
    assert (mini,maxi,initial)==(width*31//256,width*255//128,65000)
    return width,mini,maxi,initial


def trial(rom,ch,D,P,origin,delay,mini,tag,done=False):
    start,edge,end,first,second,third,spacing,sel,cc,bit=SLOTS[ch]
    c=Compare(rom)
    cc25=[0]*16
    c.r=cc25
    cc25[6]=cc25[7]=tag
    handler=[0]*16
    irq=0xFF80+2*(ch-4)
    c.put(0xF7C0,D)
    c.put(0xF7C2,D>>16)
    c.put(0xF75A,mini)
    c.put(0xF75E,word(rom,0x103A2))
    c.put(0xF7C4,origin)
    c.block(0x2628,0x2630)
    c.execute(start,0x356A if ch==4 else 0x2E16)
    assert c.r[5-ch]==edge
    assert (c.get(spacing),c.get(spacing+2),c.get(spacing+4))==(65000,0,65000)

    c.service(ch,handler,origin+delay)
    assert c.memory[sel]==2 and not c.get(0xFFC0)&(1<<ch)
    assert handler[10-ch]==origin
    c.service(ch,handler,origin+delay+1)
    long_target=c.get(cc)
    assert long_target==(origin+65000)&U and c.memory[sel]==4
    assert c.get(irq)&192==64 and not c.get(0xFD4E)&(1<<bit)
    # Intervening internal tooth transitions never update F77E in this schedule.
    c.put(0xF7C4,origin+P)
    c.block(0x2628,0x2630)
    if done: c.put(0xFD4E,c.get(0xFD4E)|(1<<bit))
    c.execute(edge,end)
    if done:
        assert c.memory[sel]==4 and c.get(irq)&192==64 and c.get(spacing+4)==65000
        return 'skipped'
    assert (c.get(spacing),c.get(spacing+4),c.memory[sel])==(mini,0,2)
    c.service(ch,handler,origin+P+delay)
    compare=c.get(cc)
    assert compare==(origin+max(P,mini))&U
    finished=bool(c.get(0xFD4E)&(1<<bit))
    assert finished==(P+delay>=mini)
    assert bool(c.get(0xFFC0)&(1<<ch))==finished
    assert c.memory[sel]==4
    assert ((0x3748 if ch==4 else 0x35F8) in c.trace)==finished
    return (long_target,compare,finished)


def fast_example(images,D,P,latency,origin):
    """Mode 1, neutral corrections, CC5. Only accept paths with start strictly inside P."""
    rom=images[REF]
    c=Compare(rom)
    rpm=7500000//D
    c.put(0xE002,rpm)
    c.memory[0xE253]=177
    c.execute(0x737C,0x7384)
    assert c.get(0xFD12)&63==2 and c.get(0xFD16)&7==1
    assert rpm>>5 < min(rom[0x10D55:0x10D59])
    c.block(0x41EC,0x42EE)
    assert 0x4218 in c.trace and c.calls[-1]['table']=='10FBE'
    c.block(0x839A,0x83A8)
    assert c.flags==(1,1) and rom[0x83A8:0x83AC]==bytes.fromhex('ea204287')
    c.block(0x8742,0x87DE)
    assert c.get(0xE1E4)==c.memory[0xE2C4]<<8
    # FD2E.1 clear, FD12.1 set. Skip flag housekeeping that does not alter R9.
    c.block(0x883A,0x8860)
    assert c.trace[-3:]==[0x883A,0x8842,0x885C]
    assert rom[0x886E:0x8872]==bytes.fromhex('ea00268c')
    assert c.r[9]==c.get(0xE1E4)
    c.block(0x8C26,0x8CB0)
    c.memory[0xE2EA]=128
    c.r[0]=0xED00
    c.memory[0xED02]=0
    c.block(0xAD20,0xAD4A)
    tag=c.memory[0xF873]
    assert 255-tag==c.memory[0xE2C4]
    c.r=[0]*16
    c.r[6]=tag
    handler=[0]*16
    w,mini,maxi,_=terms(rom,138,177,rpm>>5)
    assert (w,mini,maxi)==(750,90,1494)
    c.put(0xF75A,mini)
    c.put(0xF75C,maxi)
    c.put(0xF758,w)
    c.put(0xF760,0)
    for adr in (0xF7C0,0xF7E0,0xF7E4): c.put(adr,D)
    c.put(0xF7E8,P)
    # Previous half-turn, same D. Both differences vanish, so delta*F760 is zero.
    c.execute(0x2BB8,0x2BCA)
    c.block(0x2BD2,0x2BEA)
    c.execute(0x2BEA,0x2BF2)
    c.block(0x2BF2,0x2C00)
    c.execute(0x2C00,0x2C04)
    assert c.r[4]==0
    c.execute(0x2C22,0x2C26)
    assert c.r[4]==w  # no carry from zero plus the width
    c.block(0x2C2C,0x2C80)
    assert c.r[8]==w and c.r[5]>D
    c.execute(0x2C86,0x2CA4)
    assert not c.get(0xFF82)&128
    c.put(0xF7C4,origin)
    c.block(0x2628,0x2630)
    c.block(0x2CC0,0x2D1A)
    c.block(0x2D20,0x2D34)
    c.execute(0x2D34,0x2D46)
    t0=c.get(0xF76C)
    target=c.get(0xF76E)
    assert latency<t0<P-latency and t0==target-w
    assert target==(D+1)//2-((255-tag)*D+256)//512
    c.service(5,handler,origin+latency)
    assert c.get(0xFE8A)==(origin+t0)&U
    # CC5 hardware toggle at the initial match, with a pending interrupt.
    assert c.get(0xFF54)&0xF0==0xD0 and c.get(0xFFC0)&32
    c.put(0xFFC0,c.get(0xFFC0)&~32)
    c.put(0xFF82,c.get(0xFF82)|128)
    c.service(5,handler,origin+t0+latency)
    extended=(c.get(0xFE8A)-origin)&U
    assert extended==t0+maxi and P+latency<extended
    assert not c.get(0xFD4E)&16
    c.put(0xF7C4,origin+P)
    c.block(0x2628,0x2630)
    c.block(0x2D50,0x2DAA)
    c.execute(0x2DB0,0x2DCA)
    q=signed(c.get(0xF76E))
    assert q==(7*P+4)//8-((255-tag)*P*502+32768)//65536
    assert c.get(0xF76A)==mini and P+q>=t0+mini
    # 2DBC selects the first handler even though the pin is already low.
    # 3580 -> 35B6 requests a second service and preserves R5.
    assert c.memory[0xF876]==0
    c.service(5,handler,origin+P+latency//2)
    assert c.memory[0xF876]==2 and handler[5]==(origin+t0)&U
    c.service(5,handler,origin+P+latency)
    immediate=bool(c.get(0xFFC0)&32)
    assert immediate==(q<=latency)
    assert c.get(0xFE8A)==(origin+P+q)&U
    return dict(D=D,P=P,rpm_input=rpm,command=255-tag,delay_to_T1_read=latency,
                original_target=target,start_T1=t0,with_minimum=extended,
                raw_P_offset=c.get(0xF76E),algebraic_P_offset=q,
                result='software_high' if immediate else 'future_compare')


def running(images,origin,delay):
    """Previous half-turn prepares CC5 before the chosen main falling edge."""
    D,P=1875,500
    lab=Lab(images)
    for j in range(10):
        state=lab.step(rpm=4000,map_raw=184,angle=160,tick=j==0,interval=D,short_interval=P)
    assert state['E2C5']==state['slot']==173
    result=running_slot(images,origin,delay,state['slot'])
    assert result['start']==-446 and result['end']==304
    return result


def running_slot(images,origin,delay,slot):
    """Same 4000 rpm timing path, with an explicit input from an offline model."""
    D,P=1875,500
    assert 0<=slot<=255
    rom=images[REF]
    c=Compare(rom)
    handler=[0]*16
    w,mini,maxi,_=terms(rom,138,171,125)
    assert (w,mini,maxi)==(750,90,1494)
    c.put(0xF75A,mini)
    c.put(0xF75C,maxi)
    c.put(0xF758,w)
    c.put(0xF760,0)
    c.r[6]=255-slot  # Equal command in every slot of this controlled example.
    for a in (0xF7C0,0xF7E0,0xF7E4): c.put(a,D)
    c.put(0xF7E8,P)
    def stamp(t):
        c.put(0xF7C4,origin+t)
        c.block(0x2628,0x2630)
    def toggle(t):
        assert c.get(0xFE8A)==(origin+t)&U and c.get(0xFF54)&0xF0==0xD0
        c.put(0xFFC0,c.get(0xFFC0)^32)
        c.put(0xFF82,c.get(0xFF82)|128)
        c.service(5,handler,origin+t+delay)
    assert [r['CC5'] for r in schedule(images,48,D)[-4:]]==['2B90','2CB0','2CB8','2D48']
    stamp(-D)
    c.execute(0x2BB8,0x2BCA)
    c.block(0x2BD2,0x2BEA)
    c.execute(0x2BEA,0x2BF2)
    c.block(0x2BF2,0x2C00)
    c.execute(0x2C00,0x2C04)
    assert c.r[4]==0
    c.execute(0x2C22,0x2C26)
    c.block(0x2C2C,0x2C80)
    assert c.r[8]==w
    c.execute(0x2C86,0x2CA4)
    c.service(5,handler,origin-D+delay)
    begin=signed((c.get(0xFE8A)-origin)&U)
    assert -D+P<begin<0
    stamp(-D+P)
    c.execute(0x2CB0,0x2E16)
    toggle(begin)
    interim=(c.get(0xFE8A)-origin)&U
    assert interim==begin+maxi and not c.get(0xFFC0)&32
    stamp(0)
    c.block(0x2CC0,0x2D1A)
    c.block(0x2D20,0x2D34)
    c.execute(0x2D34,0x2D46)
    assert c.get(0xF76A)==mini
    c.service(5,handler,origin+delay)
    c.service(5,handler,origin+delay*2)
    end=(c.get(0xFE8A)-origin)&U
    assert end==(D+1)//2-(slot*D+256)//512 and end-begin==w and end+delay<P
    toggle(end)
    assert c.get(0xFFC0)&32 and c.get(0xFD4E)&16
    stamp(P)
    c.block(0x2D50,0x2DAA)
    c.execute(0x2DB0,0x2DCA)
    assert 0x2DB4 not in c.trace and not c.get(0xFF82)&128
    return dict(D=D,P=P,command=slot,start=begin,interim=interim,
                end=end,until_P=P-end,deg_before_end_of_window=(P-end)*180/D)


def calibration_test(rom):
    # Test the suggestion that repeated, rounded degree values could recover
    # a unique origin. Use integer arithmetic at 1/256 degree resolution.
    out={}
    for a,n in ((0x10FB6,8),(0x10FBE,16),(0x10FCE,64),(0x111BA,256)):
        values=rom[a:a+n]
        slopes=[90*(256-v) for v in values]
        def residual(lead,grid):
            return [((lead*256-x+grid*128)%(grid*256))-grid*128 for x in slopes]
        # A translation by a full grid spacing never changes the signed residual.
        for grid in (1,5):
            for lead in range(0,91):
                assert residual(lead,grid)==residual(lead+grid,grid)
        out[f'{a:05X}']=dict(nodes=n,range_raw=[min(values),max(values)],
                              distinct=len(set(values)),grid_invariance_deg=[1,5])
    return out


def main():
    if not __debug__: raise RuntimeError('Assertions required')
    images,inventory=inputs()
    verify_schedule(images)
    ref=images[REF]
    spans={}
    for a,b in [(0x103A2,0x103A4),(0x7C54,0x7CE6),(0x2628,0x2630),(0x2B20,0x2B8C),
                (0x3272,0x32DE),(0x356C,0x3616),(0x36BC,0x3766),(0x180BC,0x180C8),
                (0x17268,0x172CA),(0x10FB6,0x1100E),(0x11D88,0x11DA8),
                (0x2BB8,0x2DCA),(0x41EC,0x4220),(0x839A,0x83AC),(0x8742,0x87DE),
                (0x8C26,0x8CB0),(0xAD20,0xAD4A),(0x737C,0x7384),(0x883A,0x8872),
                (0x1C0BC,0x1C0CA),(0x1C0DE,0x1C106)]:
        assert all(blob[a:b]==ref[a:b] for k,blob in images.items() if k!=OWN)
        missing=[i for i in range(a,b) if images[OWN][i]!=ref[i]]
        assert all(images[OWN][i]==255 for i in missing)
        spans[f'{a:05X}-{b-1:05X}']=dict(own_exact=not missing,sha256=sha256(ref[a:b]).hexdigest())
    assert ref[0x180BC:0x180C8]==bytes.fromhex('8035c4351636d03614376637')
    # D=7,500,000/rpm: 120..455 rpm lies entirely below E24E=41.
    env=[terms(images[OWN],v,t,8) for v,t in product(range(256),(76,77))]
    assert max(x[1] for x in env)<4400
    rows=[]
    traces=0
    for degree,D in product((48,54),(16500,18000,22500,30000,45000,62490)):
        sched=schedule(images,degree,D)
        assert [(r['CC4'],r['CC5']) for r in sched[-4:]]==[
            ('3272','2A10'),('32BE','2B18'),('3162','2B20'),('326A','2B6C')]
        P=D*degree//180
        for ch,origin in product((4,5),(0,60000,65535)):
            for tag in (0,122,137,255):
                for mini in (min(x[1] for x in env),max(x[1] for x in env)):
                    val=trial(ref,ch,D,P,origin,5,mini,tag)
                    assert val[2] and val[1]==(origin+P)&U
                    traces+=1
            rows.append(dict(channel=ch,assumed_width_deg=degree,D=D,P=P,
                             stamp_1=origin,first_target=val[0],stamp_2=(origin+P)&U,
                             new_target=val[1],software_high=val[2]))
    for ch in (4,5):
        assert trial(ref,ch,30000,8000,60000,7,90,137,True)=='skipped'
        assert trial(ref,ch,30000,50,65530,7,90,137)==(64994,84,False)
        for tag in range(256):
            assert trial(ref,ch,30000,8000,60000,7,90,tag)==(59464,2464,True)
            traces+=1
    fast=[]
    for D in (16470,15000,14400,13500,12000,11250,10800):
        for deg in (48,54):
            seq=schedule(images,deg,D)
            assert [r['CC5'] for r in seq[-4:]]==['2B90','2CB0','2CB8','2D48']
            for delay in (1,5,20,50):
                P=D*deg//180
                v=fast_example(images,D,P,delay,0)
                assert fast_example(images,D,P,delay,65000)==v
                fast.append(v)
    max_minimum=max(x[1] for x in env)
    for D in range(16500,62500):
        for deg in (48,54):
            assert max_minimum < D*deg/180 < 65000
    running_cases=[running(images,t,d) for t,d in product((0,100,1700,60000,65535),(1,5,20,50))]
    assert all(v==running_cases[0] for v in running_cases)
    report=dict(interval_cases=traces,controls=4,spans=spans,minimum_range=[
        min(x[1] for x in env),max(x[1] for x in env)],assumptions=dict(
        T1_reads_after_edge=[5,7],applied_to='slow steady branch',other_interrupts=False),
        nominal_TDC=None,status=inventory['counts'],fast_trials=len(fast)*2,
        running_example=running_cases[0],running_cases=len(running_cases),
        grid_test=calibration_test(images[OWN]),
        sha256={k:sha256(v).hexdigest() for k,v in images.items()})
    OUT.mkdir(exist_ok=True)
    with (OUT/'G28_start.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    (OUT/'G28_start.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with (OUT/'G28_prechod.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=fast[0].keys())
        w.writeheader()
        w.writerows(fast)
    print(traces,report['minimum_range'],len(rows))


if __name__=='__main__':
    main()
