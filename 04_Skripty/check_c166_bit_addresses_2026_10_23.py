"""Check a small, explicitly selected set of C166 bit opcodes against raw BIN.

Not a full disassembler. No automatic function, hardware-output or map naming.
Architectural source: Infineon C166 ISA v2.0, short addressing table, pp.132-133.
"""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'03_Analyzy/RE_2026-10-23/offline_next'

def target(q,bit):
    if not 0<=q<=255 or not 0<=bit<=15: raise ValueError('Invalid bit operand')
    if q<0x80:
        return {'space':'IRAM','word_address':f'0x{0xfd00+2*q:04X}','bit':bit}
    if q<0xf0:
        return {'space':'SFR_or_ESFR_depending_on_EXT_R_context',
                'normal_word_address':f'0x{0xff00+2*(q&0x7f):04X}',
                'extended_word_address':f'0x{0xf100+2*(q&0x7f):04X}','bit':bit}
    return {'space':'GPR','word_address_expression':f'CP + {2*(q&15)}','bit':bit}

def simple_bit(raw):
    if len(raw)==2 and raw[0]&15 in (14,15):
        return {'mnemonic':'BCLR' if raw[0]&15==14 else 'BSET',
                'operand':target(raw[1],raw[0]>>4)}
    if len(raw)==4 and raw[0] in (0x8a,0x9a,0xaa,0xba) and raw[3]&15==0:
        return {'mnemonic':{0x8a:'JB',0x9a:'JNB',0xaa:'JBC',0xba:'JNBS'}[raw[0]],
                'operand':target(raw[1],raw[3]>>4)}
    raise ValueError('Outside the explicitly supported bit-opcode subset')

PROBES={
    0x1c2b4:('2E06','BCLR MDH.2'),
    0x1c2d8:('2F06','BSET MDH.2'),
    0x1c302:('3E06','BCLR MDH.3'),
    0x1c354:('3E06','BCLR MDH.3'),
    0x4350:('6E00','BCLR DPP0.6'),
    0x883e:('9A020D40','JNB DPP2.4,...'),
    0x8842:('8A090B10','JB SP.1,...'),
    0x887c:('8A212790','JB T3.9,...'),
    0x88b2:('AF21','BSET T3.10'),
}

def main():
    paths={
        'own_4326':ROOT/'01_Originalni_dumpy/AM27C010@PLCC32(0).BIN',
        'OK4326':ROOT/'02_Stazene_podklady/OKSkodn___S.4326',
        'AC4329':next((ROOT/'01_Originalni_dumpy').glob('*5WP4329*.BIN')),
    }
    results=[]
    for label,p in paths.items():
        b=p.read_bytes(); before=hashlib.sha256(b).hexdigest(); probes=[]
        for address,(hexstring,old) in PROBES.items():
            expected=bytes.fromhex(hexstring); actual=b[address:address+len(expected)]
            if actual!=expected: raise RuntimeError(f'Unexpected raw bytes {label}:{address:06X}')
            decoded=simple_bit(actual)
            if decoded['operand']['space']!='IRAM': raise RuntimeError('Unexpected address-space classification')
            probes.append({'offset':f'0x{address:05X}','hex':actual.hex(' ').upper(),
                'old_perl_label':old,'corrected':decoded})
        after=hashlib.sha256(p.read_bytes()).hexdigest()
        if before!=after: raise RuntimeError('Source changed')
        results.append({'label':label,'path':str(p.relative_to(ROOT)),
                        'sha256':before,'source_unchanged':True,'probes':probes})
    # Architectural boundary examples, including context-dependent cases.
    assert target(0,6)['word_address']=='0xFD00'
    assert target(0x21,9)['word_address']=='0xFD42'
    assert target(0x7f,15)['word_address']=='0xFDFE'
    assert target(0xa1,9)['normal_word_address']=='0xFF42'
    assert target(0xf0,1)['word_address_expression']=='CP + 0'
    report={'source':'Infineon C166 Instruction Set Manual V2.0, printed pp.132-133',
        'url':'https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf',
        'scope':'Nine selected raw bit instructions per image, not whole-firmware decoding',
        'hardware_variant':'SAK-C167SR-LM as confirmed by the user',
        'results':results,
        'conclusion':'Perl labels for bit operands Q<0x80 use the wrong base; the checked targets are IRAM, not the named SFRs.'}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'bit_address_checks.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'images':len(results),'checked_raw_bit_instructions':len(results)*len(PROBES),
                      'all_pass':True,'sources_unchanged':True},indent=2))

if __name__=='__main__':main()
