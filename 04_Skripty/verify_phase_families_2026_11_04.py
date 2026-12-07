"""Compare local C166 partial-product arithmetic with closed-form phase equations."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'03_Analyzy/RE_2026-11-04'
def sha(b):return hashlib.sha256(b).hexdigest().upper()
def round_product(a,b):
    p=a*b
    return ((p>>16)+((p>>15)&1))&65535
def phase_register(p,a,k):
    product=p*a;lo=product&65535;hi=product>>16
    low_product=lo*k;high_product=hi*k
    # SHL R5,#1 supplies bit15(low_product) to ADDC R10,MDL.
    return ((low_product>>16)+(high_product&65535)+((low_product>>15)&1))&65535

def main():
    manifest=json.loads((OUT/'discrete_phase_trim.json').read_text(encoding='utf-8'))['image_manifest']
    images={n:(ROOT/v['path']).read_bytes() for n,v in manifest.items()}
    probes={
        0x2D50:'E6F400E0 F2F5E8F7 1B54 F2F50EFE 5C15 16060000 F2F40CFE F6F476F7',
        0x2D6C:'F2F4E8F7 E6F5FF00 2056 1B54 F2FA0CFE F2F50EFE E6F4F601 1B54 EC06 EC07 1BA4 FCF5 FCFA 5C15 12FA0EFE F2F576F7 205A F6F56EF7',
        0x2DA0:'2058 9D01 E005 F6F56CF7',
    }
    for n,b in images.items():
        assert sha(b)==manifest[n]['sha256']
        for p,h in probes.items():
            raw=bytes.fromhex(h);assert b[p:p+len(raw)]==raw,(n,hex(p))
    refs={}
    for a,z in ((0x2CB8,0x2DAA),(0x349C,0x3500)):
        assert images['OK4326'][a:z]==images['AC4329'][a:z]
        refs[f'{a:05X}-{z-1:05X}']=sha(images['OK4326'][a:z])
    phase_cases=0;base_cases=0
    for p in range(65536):
        actual=round_product(p,0xE000)
        assert actual==(7*p+4)//8
        base_cases+=1
        for a in (0,1,114,115,119,128,170,255):
            for k in (128,502):
                actual=phase_register(p,a,k)
                expected=((p*a*k+32768)//65536)&65535
                assert actual==expected
                phase_cases+=1
    assert round_product(5,0xE000)==4 and (7*5+7)//8==5
    p=1000;a=255
    base=round_product(p,0xE000);phase=phase_register(p,a,502)
    alt_result=(base-phase)&65535
    assert base==875 and phase==1953 and alt_result==64458
    result={'date':'2026-11-04','image_manifest':manifest,'raw_anchor_checks':len(probes)*3,
            'reference_code_windows':refs,'base_cases':base_cases,'partial_product_cases':phase_cases,
            'common_phase':'floor((D*A+256)/512), A in0..255, D in0..65535',
            'alternate_base':'floor((7*P+4)/8)',
            'alternate_phase_word':'floor((P*A*502+32768)/65536) mod65536',
            'alternate_result_word':'(alternate_base-alternate_phase_word) mod65536',
            'rejected_ceil_counterexample':{'P':5,'actual_round_half_up':4,'rejected_ceil':5},
            'unrestricted_input_wrap_example':{'P':p,'A':a,'base':base,'phase':phase,'stored_F76E_or_F774':alt_result},
            'limits':['Arithmetic tests use unrestricted local inputs, not demonstrated live state combinations.',
                      'Wrap example is not a claim of a live engine fault or a reachable input tuple.',
                      'No physical degree conversion follows from coefficient equality alone.',
                      'CC4 alternate code is reference-only where own FF gaps interrupt instructions.'],
            'inputs_unchanged':True,'modified_bin_written':False,'hardware_access':False}
    for n,v in manifest.items():assert sha((ROOT/v['path']).read_bytes())==v['sha256']
    (OUT/'phase_families_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'raw_anchor_checks':result['raw_anchor_checks'],'base_cases':base_cases,
                      'partial_product_cases':phase_cases,'inputs_unchanged':True}))
if __name__=='__main__':main()
