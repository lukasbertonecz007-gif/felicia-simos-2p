"""Execute a narrow C166 arithmetic subset from two actual firmware helpers.

This is not an ECU emulator. No timers, interrupts, bus mapping or engine model.
Assumes ordinary C167 SFR addressing (DPP3=3, no EXT override), nonzero divisors,
and architectural MULU/DIVLU completion. Undefined overflow MDL is not consumed.
"""
from pathlib import Path
import hashlib
import json
import random

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'03_Analyzy/RE_2026-10-23/offline_next'
EXPECTED={
    0x1c106:bytes.fromhex('1BCD E6FD0001 7BDD 5D02 F2071EFF F2F40EFE DB00'),
    0x1c160:bytes.fromhex('1BCD 7BEE 5D03 F2F41EFF 0D02 F2F40EFE DB00'),
}

def run(code,a,b,divisor=1):
    if not all(0<=x<=65535 for x in (a,b,divisor)):raise ValueError('u16 input required')
    regs=[0]*16;regs[12]=a;regs[13]=b;regs[14]=divisor
    mdh=0;mdl=0;overflow=False;pc=0
    for _ in range(20):
        op=code[pc];arg=code[pc+1]
        if op==0x1b:
            product=regs[arg>>4]*regs[arg&15];mdh=product>>16;mdl=product&65535
            overflow=product>65535;pc+=2
        elif op==0xe6 and arg==0xfd:
            regs[13]=int.from_bytes(code[pc+2:pc+4],'little');pc+=4
        elif op==0x7b and arg in (0xdd,0xee):
            den=regs[arg&15]
            if den==0:raise ValueError('Division by zero is outside this runner scope')
            q,rem=divmod((mdh<<16)|mdl,den)
            overflow=q>65535
            mdl=None if overflow else q
            mdh=None if overflow else rem
            pc+=2
        elif op in (0x5d,0x0d):
            disp=arg if arg<128 else arg-256
            pc+=2+(2*disp if op==0x0d or not overflow else 0)
        elif op==0xf2:
            address=int.from_bytes(code[pc+2:pc+4],'little')
            value=65535 if address==0xff1e else mdl if address==0xfe0e else None
            if value is None:raise ValueError('Unsupported or undefined MDU read')
            if arg==0x07:mdl=value
            elif arg==0xf4:regs[4]=value
            else:raise ValueError('Unsupported MOV target')
            pc+=4
        elif op==0xdb and arg==0:
            return regs[4]
        else:raise ValueError(f'Unsupported opcode at {pc}: {code[pc:pc+4].hex()}')
    raise RuntimeError('Instruction step limit')

def main():
    sources=[ROOT/'01_Originalni_dumpy/AM27C010@PLCC32(0).BIN',
             ROOT/'02_Stazene_podklady/OKSkodn___S.4326',
             next((ROOT/'01_Originalni_dumpy').glob('*5WP4329*.BIN'))]
    inputs=[]
    for p in sources:
        data=p.read_bytes();digest=hashlib.sha256(data).hexdigest()
        for offset,expected in EXPECTED.items():
            if data[offset:offset+len(expected)]!=expected:raise RuntimeError('Helper bytes changed')
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise RuntimeError('Source changed')
        inputs.append({'path':str(p.relative_to(ROOT)),'sha256':digest,'helpers_byte_equal':True})
    rng=random.Random(20261023)
    edges=[0,1,127,128,255,256,257,32767,32768,65534,65535]
    pairs=[(a,b) for a in edges for b in edges]
    pairs += [(rng.randrange(65536),rng.randrange(65536)) for _ in range(10000)]
    for a,b in pairs:
        actual=run(EXPECTED[0x1c106],a,b)
        if actual!=min(65535,(a*b)>>8):raise RuntimeError('C106 formula disagreement')
    triples=[(a,b,d) for a in edges for b in edges for d in [1,2,255,256,2048,65535]]
    triples += [(rng.randrange(65536),rng.randrange(65536),rng.randrange(1,65536)) for _ in range(10000)]
    for a,b,d in triples:
        if run(EXPECTED[0x1c160],a,b,d)!=min(65535,(a*b)//d):raise RuntimeError('C160 formula disagreement')
    try:run(EXPECTED[0x1c160],1,1,0)
    except ValueError:pass
    else:raise RuntimeError('Zero-divisor scope guard failed')
    result={'inputs':inputs,'source_architecture':'Infineon C166 ISA V2.0 MULU and DIVLU descriptions',
        'source_url':'https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf',
        'helpers':{'01:C106':{'raw':EXPECTED[0x1c106].hex(' ').upper(),
                    'formula':'min(65535, floor(u16(R12) * u16(R13) / 256))','cases_passed':len(pairs)},
                   '01:C160':{'raw':EXPECTED[0x1c160].hex(' ').upper(),
                    'formula':'min(65535, floor(u16(R12) * u16(R13) / u16(R14))) for R14 > 0',
                    'cases_passed':len(triples)}},
        'main_map_followup':'At 0x041DE-0x041E8, E0F0 = min(65535, floor(E0EE * (2 * u8(E291)) / 256)); this establishes raw arithmetic only.',
        'limits':['Not run on a physical C167 CPU','Architectural subset model and independent algebraic reduction share the stated ISA assumptions',
                  'No physical map units or actuator association established','No division-by-zero or interrupted MDU execution modeled']}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'scalar_helper_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'C106_cases':len(pairs),'C160_cases':len(triples),'all_pass':True,
                      'scope':'two scalar helpers only; not an ECU emulator'},indent=2))

if __name__=='__main__':main()
