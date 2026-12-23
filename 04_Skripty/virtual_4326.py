"""Instruction-level slices of the 4326 calibration path. No hardware interface or ROM writes."""
import json
import argparse
from pathlib import Path
from verify_lookup_coverage_2026_12_15 import Helper, inputs, word, OWN, REF
from verify_transient_e102_2026_12_04 import C166Path, s16
from verify_full_load_lambda_2026_12_04 import cab8_path
from verify_full_load_exit_fuel_2026_12_04 import FullLoad, sat_u16, sat_s16
from verify_spark_command_chain_2026_12_04 import signed_byte

OUT = Path(__file__).resolve().parents[1]/"03_Analyzy"/"RE_2026-12-16"/"virtualni_ecu"
SLICES=((0x4122,0x42EE),(0x4508,0x4632),(0x4D98,0x50D2),(0x1593E,0x15962),
        (0x1521A,0x1529A),(0x84A8,0x84B6),(0x8C26,0x8CB0),(0xACF6,0xAD20),
        (0x2CC0,0x2D1A),(0x2D50,0x2DAA),(0x1578E,0x157D2),(0x8F1E,0x8F9C),
        (0x19A44,0x19A70),(0x15660,0x15684),(0x1597A,0x15992),(0x9712,0x9748),
        (0x156FC,0x1578E),(0x8932,0x8940),(0x48C8,0x48D4),(0x49CA,0x49D6),
        (0x7622,0x7662),(0x86C2,0x86C6),(0x151BC,0x151DA))


class C167(C166Path):
    """Small interpreter, stopping at explicit interfaces. Unimplemented opcodes raise."""
    def __init__(self,rom):
        super().__init__(rom,{},0)
        self.lookup=Helper(rom)
        self.trace=[]
        self.stack=[]
        self.carry=0
        self.calls=[]

    def call(self,pc,fn):
        x,y,z=self.r[12:15]
        if 0x1C264<=fn<0x1C564:
            h=self.lookup
            h.reads.clear()
            v=h.run(fn,x,y)
            if fn in (0x1C264,0x1C2B4,0x1C302,0x1C354,0x1C4BA,0x1C4E0,0x1C50A):
                return
            self.calls.append(dict(pc=f"{pc:05X}",table=f"{0x10000+x:05X}",value=v,
                                   bytes=[f"{i:05X}" for i in h.reads]))
        elif fn==0x1C106: v=sat_u16(x*y//256)
        elif fn==0x1C11A: v=min(255,(x<<8)//y)
        elif fn==0x1BF6A: v=sat_u16(x+y)
        elif fn==0x1C010: v=max(0,x-y)
        elif fn==0x1C01E:
            # Signed first factor, unsigned second. The ROM negates the
            # high word after multiplying magnitudes (truncate toward zero).
            v=(-1 if s16(x)<0 else 1)*((abs(s16(x))*y)>>16)
        elif fn==0x1C080: v=((x&255)*(y&255))>>8
        elif fn==0x1C0CA: v=sat_u16((x*y)>>12)
        elif fn==0x1BF46: v=sat_u16(x+s16(y))
        elif fn==0x1C160: v=sat_u16(x*y//z)
        elif fn==0x1BEEC: v=sat_s16(s16(x)+s16(y))
        elif fn==0x1C0DE: v=sat_u16((x*y)>>15)
        elif fn==0x1BFE8: v=max(0,(x&255)-(y&255))
        elif fn==0x08328: v=(((x-128)*y+32768)&65535)>>8
        elif fn==0x1BF26: v=min(255,max(0,(x&255)+signed_byte(y&255)))
        else: raise ValueError(f"{pc:05X} unknown helper {fn:05X}")
        self.r[4]=v&65535

    def block(self,pc,end):
        r=self.r
        start=pc
        for _ in range(500):
            if pc==end:
                if self.stack: raise ValueError("unbalanced MD stack")
                return
            if not start<=pc<end: raise ValueError(f"Outside slice at {pc:05X}")
            self.trace.append(pc)
            op,arg=self.rom[pc:pc+2]
            hi,lo=arg>>4,arg&15
            m=word(self.rom,pc+2)
            nxt=pc+2
            if op in (0xDA,0xEA,0x8A,0x9A,0xF2,0xF3,0xF6,0xF7,0xC2,0xD4,0xF4,0xE6,
                      0xE7,0x06,0x07,0x26,0x42,0x43,0x46,0x47,0x12,0x16,0x02,0x04,0x05,0x22):
                nxt+=2
            if op==0xDA: self.call(pc,(arg<<16)+m)
            elif op==0xEA and arg==0: nxt=(pc&0x10000)+m
            elif op==0xEA and arg in (0x20,0x30,0xE0):
                a,b=self.flags
                if {0x20:a==b,0x30:a!=b,0xE0:not self.carry and a!=b}[arg]:
                    nxt=(pc&0x10000)+m
            elif op in (0x8A,0x9A):
                bit=(self.get(0xFD00+2*arg)>>(m>>12))&1
                if bit==int(op==0x8A): nxt+=2*signed_byte(m&255)
            elif op&15==13:
                a,b=self.flags
                take={0:True,2:a==b,3:a!=b,8:bool(self.carry),9:not self.carry,
                      10:s16(a)>s16(b),11:s16(a)<=s16(b),12:s16(a)<s16(b),13:s16(a)>=s16(b),
                      14:not self.carry and a!=b,15:bool(self.carry) or a==b}[op>>4]
                if take: nxt+=2*signed_byte(arg)
            elif op==0x49 and lo<8:
                a=self.byte(hi)
                self.flags=signed_byte(a)&65535,lo
                self.carry=int(a<lo)
            elif op in (0x42,0x46,0x47,0x48,0x40):
                if op==0x40: a,b=r[hi],r[lo]
                elif op==0x48: a,b=r[hi],lo
                elif op==0x47: a,b=self.byte(lo),m&255
                else: a,b=r[lo],self.get(m) if op==0x42 else m
                self.flags=a,b
                self.carry=int(a<b)
            elif op in (0xF2,0xC2):
                r[lo]=self.get(m)&(255 if op==0xC2 else 65535)
                self.flags=r[lo],0
            elif op==0x43:
                # Byte signed relations use sign extension. Carry remains unsigned.
                a,b=self.byte(lo),self.get(m)&255
                self.flags=signed_byte(a)&65535,signed_byte(b)&65535
                self.carry=int(a<b)
            elif op==0xF3:
                self.put_byte(lo,self.get(m))
                self.flags=signed_byte(self.byte(lo))&65535,0
            elif op==0xF6: self.put(m,0 if arg==0x8E else r[lo])
            elif op==0xF7: self.memory[m]=0 if arg==0x8E else 255 if arg==0x8F else self.byte(lo)
            elif op==0xE6: r[lo]=m
            elif op==0xE7: self.put_byte(lo,m)
            elif op==0xE0: r[lo]=hi
            elif op==0xE1:  # MOVB Rbn, #data4, e.g. the branch tags at 8BB0 and 8BC6
                self.put_byte(lo,hi)
                self.flags=hi,0
            elif op==0xF0: r[hi]=r[lo]
            elif op==0xC0: r[lo]=self.byte(hi)
            elif op==0xD0: r[lo]=signed_byte(self.byte(hi))&65535
            elif op==0xD4: r[hi]=self.get((r[lo]+m)&65535)
            elif op==0xF4: self.put_byte(hi,self.get((r[lo]+m)&65535))
            elif op==0x68: r[hi]&=lo
            elif op==0x66:
                r[lo]&=m
                self.flags=r[lo],0
                nxt+=2
            elif op==0x5C:
                self.carry=(r[lo]>>(16-hi))&1
                r[lo]=(r[lo]<<hi)&65535
            elif op==0x7C: r[lo]>>=hi
            elif op==0xBC: r[lo]=(s16(r[lo])>>hi)&65535
            elif op==0xB1: self.put_byte(hi,255-self.byte(hi))
            elif op in (0x06,0x26): r[lo]=(r[lo]+(m if op==6 else -m))&65535
            elif op==0x07: self.put_byte(lo,self.byte(lo)+m)
            elif op in (0x02,0x22,0x04,0x05):
                if op in (0x04,0x05) and m<0x4000:raise ValueError("ROM destination")
                if op==0x05:
                    v=(self.get(m)&255)+self.byte(lo)
                    self.memory[m]=v&255
                    self.carry=int(v>255)
                    self.flags=signed_byte(v&255)&65535,0
                else:
                    v=r[lo]+(-self.get(m) if op==0x22 else self.get(m))
                    if op==0x04:self.put(m,v)
                    else:r[lo]=v&65535
                    self.carry=int(not 0<=v<=65535)
                    self.flags=v&65535,0
            elif op==0x29 and lo<8:
                v=self.byte(hi)-lo
                self.put_byte(hi,v)
                self.carry=int(v<0)
                self.flags=signed_byte(v&255)&65535,0
            elif op in (0x00,0x20):
                v=r[hi]+(r[lo] if op==0 else -r[lo])
                self.carry=int(not 0<=v<=65535)
                r[hi]=v&65535
            elif op==0x1B:
                prod=r[hi]*r[lo]
                self.put(0xFE0E,prod)
                self.put(0xFE0C,prod>>16)
            elif op==0x16 and arg==6:
                self.put(0xFE0C,self.get(0xFE0C)+m+self.carry)
            elif op==0x12: r[lo]=(r[lo]+self.get(m)+self.carry)&65535
            elif op==0xEC and arg in (6,7): self.stack.append(self.get(0xFE00+2*arg))
            elif op==0xFC and arg>=0xF0: r[lo]=self.stack.pop()
            elif op&15 in (14,15) and arg<128:
                addr=0xFD00+2*arg
                bit=op>>4
                self.put(addr,(self.get(addr)&~(1<<bit))|((op&1)<<bit))
            else: raise ValueError(f"{pc:05X} unmodeled opcode {op:02X} {arg:02X}")
            pc=nxt
        raise ValueError("slice exceeded its instruction budget")

    def compare(self,command,interval,short=False):
        if not (0<=command<=255 and 1<=interval<=65535): raise ValueError("invalid raw interval or slot")
        self.put(0xF7E8 if short else 0xF7C0,interval)
        self.r[6],self.r[8]=255-command,0
        self.block(*((0x2D50,0x2DAA) if short else (0x2CC0,0x2D1A)))
        return self.get(0xF76E)


class Lab:
    def __init__(self,images):
        self.own=images[OWN]
        self.rom=images[REF]
        assert self.own[0x10000:]==self.rom[0x10000:]
        for a,b in SLICES:
            assert all(blob[a:b]==self.rom[a:b] for k,blob in images.items() if k!=OWN)
            assert all(x==y or x==255 for x,y in zip(self.own[a:b],self.rom[a:b]))
        self.c=C167(self.rom)
        self.full=FullLoad()
        self.last=None

    def step(self,rpm=4000,map_raw=184,angle=160,coolant=171,intake=104,ac=False,mode=3,
             reference=184,knock=128,interval=1875,short_interval=480,tick=False,reset=False):
        """One ordered evaluation with explicit external modes and optional timer tick."""
        if mode not in (2,3) or not 1<=rpm<=8160: raise ValueError("mode 2 or 3, 1..8160 rpm")
        if knock>128: raise ValueError("knock slot exceeds its neutral value")
        if any(not isinstance(x,int) or not 0<=x<=255 for x in (map_raw,angle,coolant,intake,reference,knock)):
            raise ValueError("raw inputs must be bytes")
        c=self.c
        c.trace.clear()
        c.calls.clear()
        c.put(0xE002,rpm)
        for address,v in [(0xE24E,rpm>>5),(0xE258,map_raw),(0xE25A,reference),(0xE253,coolant),
                          (0xE254,intake),(0xE28D,abs(coolant-intake)),(0xF69C,self.rom[0x1009B])]:
            c.memory[address]=v
        c.put(0xFD18,16*int(ac))
        c.put(0xFD2E,0)
        branch=cab8_path(self.rom,rpm,angle,coolant,10000,False,mode==2)
        self.full.qualify(branch)
        if tick: self.full.bank_tick()
        c.put(0xFD16,mode|(int(self.full.active)<<10))
        state={0xE002:rpm,0xE24E:rpm>>5,0xE253:coolant,0xFD00:0x40 if self.last else 0,
               0xFD34:int(mode==2),0xFD28:0,0xFD48:0,0xE06C:angle<<8,0xE102:0,0xE106:0,0xE100:0}
        if self.last: state.update(self.last)
        tx=C166Path(self.rom,state,angle<<8)
        tx.run()
        self.last={a:tx.get(a) for a in (0xE06C,0xE102,0xE106,0xE100)}
        c.put(0xE100,self.last[0xE100])
        c.put(0xE10C,0)
        c.put(0xE0F2,0)
        c.put(0xE0EC,4096)
        c.put(0xE144,4096)
        c.put(0xE13E,0)
        if reset:
            c.put(0xE0FE,0)
        c.block(0x4122,0x42EE)
        c.block(0x4508,0x4632)
        c.block(0x156FC,0x157D2)
        c.block(0x8F1E,0x8F9C)
        idle_component=c.r[6]
        c.block(0x15660,0x15684)
        c.block(0x1593E,0x15962)
        c.block(0x1597A,0x15992)
        c.block(0x1521A,0x1529A)
        c.r[6]=c.memory[0xE2C4]
        if mode==3: c.block(0x84A8,0x84B6)
        c.r[9]=min(255,max(0,s16(c.r[6])))<<8
        c.block(0x8C26,0x8CB0)
        c.block(0x19A44,0x19E00)
        c.memory[0xE2E9]=knock
        c.memory[c.r[0]+1]=0
        c.block(0xACF6,0xAD20)
        slot=255-c.memory[0xF872]
        delay=c.compare(slot,interval)
        alt=c.compare(slot,short_interval,True)
        voltage=Helper(self.rom)
        voltage.run(0x1C264,0x5EC,138)
        battery=voltage.run(0x1C3A8,0x1052)<<3
        assert self.rom[0x10194]==0
        missing=sorted({p for p in set(c.trace)|tx.visited if self.own[p:p+2]!=self.rom[p:p+2]})
        return {"rpm":rpm,"map_raw":map_raw,"angle":angle,"coolant":coolant,"intake":intake,
                "ac":int(ac),"mode":mode,"knock":knock,"branch":branch,"pending":self.full.pending,"active":self.full.active,
                "base":c.get(0xE0EE),"E291":c.memory[0xE291],"E0F0":c.get(0xE0F0),"ramp":c.get(0xE0FE),
                "E106":self.last[0xE106],"E102":s16(self.last[0xE102]),"E100":s16(c.get(0xE100)),
                "E0EC":c.get(0xE0EC),"E0E6":c.get(0xE0E6),"pulse":sat_u16(c.get(0xE0E6)+battery),
                "idle_component":idle_component,"E2CD":c.memory[0xE2CD],"E2CE":c.memory[0xE2CE],
                "E2C4":c.memory[0xE2C4],"E2CC":c.memory[0xE2CC],
                "E2C5":c.memory[0xE2C5],"q":c.memory[0xE67D],"slot":slot,
                "D":interval,"P":short_interval,"offset_D":delay,"offset_P":alt,
                "trace":[f"{p:05X}" for p in c.trace],"tx_trace_set":[f"{p:05X}" for p in sorted(tx.visited)],
                "reference_pcs":[f"{p:05X}" for p in missing],"lookups":list(c.calls)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Offline Simos 2P 4326 trace. Input is a JSON list of step arguments.")
    parser.add_argument("--sequence",type=Path)
    args=parser.parse_args()
    lab=Lab(inputs()[0])
    seq=json.loads(args.sequence.read_text(encoding="utf-8")) if args.sequence else [{"tick":True}]+[{}]*4
    print(json.dumps([lab.step(**v) for v in seq],indent=2))
