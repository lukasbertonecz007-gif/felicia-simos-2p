"""Replay a bounded CC15 acquisition slice from the original 4326 with synthetic intervals."""
import json
from hashlib import sha256
from compare_virtual_4326_2026_12_17 import OUT
from virtual_4326 import C167, OWN, inputs, word


def acquire(rom, a, b, c, timestamp=0x10010):
    """Entry at 051A after the earlier gates. RD inputs R14, R12, R10 in time order."""
    reg = [0]*16
    for k,x in ((14,a),(12,b),(10,c)):
        reg[k],reg[k+1] = x & 65535,x >> 16
    mem = {0xFD6E:0,0xF7C4:timestamp & 65535,0xF7C6:timestamp >> 16}
    carry = 0
    pc = 0x51A
    trace = []
    while pc != 0x688:
        assert 0x51A <= pc < 0x688 and len(trace)<200
        trace.append(pc)
        op, arg = rom[pc:pc+2]
        hi, lo = arg >> 4, arg & 15
        operand = word(rom,pc+2)
        pc += 4 if op in (0xE6,0xF2,0xF6,0x9A,0x22,0x32,0x02,0x12) else 2
        if op == 0xE6:
            reg[lo] = operand
        elif op == 0x1B:
            product=reg[hi]*reg[lo]
            mem[0xFE0E],mem[0xFE0C]=product & 65535,product >> 16
        elif op == 0xF2:
            reg[lo] = mem[operand]
        elif op == 0xF6:
            assert hi==15 or arg in (6,7)
            mem[operand] = reg[lo] if hi==15 else mem[0xFE00+2*arg]
        elif op == 0x5C:
            assert hi==1
            carry = reg[lo]>>15
            reg[lo] = (reg[lo]*2)&65535
        elif op in (0x00,0x10,0x20,0x30,0x18,0x02,0x12,0x22,0x32):
            dst = lo if op & 2 else hi
            y = mem[operand] if op & 2 else (lo if op==0x18 else reg[lo])
            if op & 16:
                y += carry
            v = reg[dst] + (-y if op & 32 else y)
            reg[dst],carry = v & 65535,int(v<0 or v>65535)
        elif op == 0x40:
            comparison = reg[hi]-reg[lo]
        elif op in (0xED,0x8D,0x9D,0xFD):
            assert arg<128
            if {0xED:comparison>0,0x8D:comparison<0,0x9D:comparison>=0,0xFD:comparison<=0}[op]:
                pc += 2*arg
        elif op in (0x5E,0x2F,0x5F):
            assert arg == 0x37
            mask = 1 << (op >> 4)
            if op & 1:
                mem[0xFD6E] |= mask
            else:
                mem[0xFD6E] &= ~mask
        elif op==0x9A:
            assert arg==0x37 and operand==0x2064
            if not mem[0xFD6E]&4:
                assert pc+2*(operand&255)==0x6A0
                return None
        else:
            raise ValueError(f"Unknown acquisition instruction {op:02x} {arg:02x}")
    def dword(p):
        return mem[p]+(mem[p+2]<<16)
    assert dword(0xF7D0)==a and dword(0xF7D4)==b and dword(0xF7D8)==c
    assert dword(0xF7F8)==(timestamp-a-b-c)&0xFFFFFFFF
    assert dword(0xF7F4)==(timestamp-a-b-c-45*((b+c)&65535))&0xFFFFFFFF
    assert dword(0xF7C8)==dword(0xF7E8)==a+b+c
    assert dword(0xF7CC)==dword(0xF7DC)==33*((b+c)&65535)
    assert dword(0xF7C0)==45*((b+c)&65535)
    return dict(intervals=[a,b,c],D=dword(0xF7C0),P=dword(0xF7E8),gap=dword(0xF7CC),
                FD6E=mem[0xFD6E],instructions=len(trace))


def admitted(a,b,c):
    def mul(x,k):
        return (x*k+32768)//65536
    return (mul(b,0x3333)<c<b+mul(b,0x8000) and
            mul(a,0x560)<c<mul(a,0x23D7))


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    images,_ = inputs()
    rom = images[OWN]
    spans = {}
    for lo,hi in ((0x51A,0x688),(0x6D6,0xC02),(0x2CC0,0x2D1A)):
        assert all(im[lo:hi]==rom[lo:hi] for im in images.values())
        spans[f'{lo:05X}-{hi-1:05X}'] = sha256(rom[lo:hi]).hexdigest()
    count = accepted = 0
    for a in (220, 440, 500, 880, 2500, 66000):
        for b in (12, 24, 60, 200, 1900):
            for c in [*range(10,101),160,320,1310,1390,1700,2900]:
                r=acquire(rom,a,b,c)
                assert (r is not None)==admitted(a,b,c), (a,b,c)
                if r:
                    assert r["FD6E"]==0x24
                count+=1
                accepted+=int(r is not None)
    cases = [acquire(rom,a,24,16) for a in (440,500)]
    for case in cases:
        assert case and case['D']==1800 and case['gap']==1320
        case['residual_T1'] = case['D']-case['gap']-case['P']
    assert [r['residual_T1'] for r in cases]==[0,-60]
    cpu=C167(rom)
    delay=cpu.compare(173,1875)
    assert delay==304
    # Pure coordinate change. Two rotations of the exact same waveform produce
    # the very same three intervals. No crank-to-TDC offset enters this slice.
    result=dict(sha256={k:sha256(v).hexdigest() for k,v in images.items()}, spans=spans,
                conditions_tested=count,accepted=accepted, synthetic_cases=cases,
                relative_test=dict(command=173,D=1875,delay=delay,
                                   degrees_after_anchor_if_D_half_turn=180*delay/1875),
                absolute_reference_136M=None)
    (OUT/'reference_136M.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(count,accepted,cases,delay)


if __name__=='__main__':
    main()
