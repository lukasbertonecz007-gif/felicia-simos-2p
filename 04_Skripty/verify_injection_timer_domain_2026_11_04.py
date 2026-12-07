"""Read-only proof: E0E8 contributes without rescaling to T1 compare counts."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'03_Analyzy/RE_2026-11-04'
def sha(b):return hashlib.sha256(b).hexdigest().upper()

def main():
    manifest=json.loads((OUT/'discrete_phase_trim.json').read_text(encoding='utf-8'))['image_manifest']
    images={n:(ROOT/v['path']).read_bytes() for n,v in manifest.items()}
    ref=images['OK4326']
    probes={
        0x43DE:'E6FCEC05 C2FD52E2 DA0164C2 E6FC5210 DA01A8C3 C084 5C34 F6F446F7',
        0x7C54:'E6FCEC05 C2FD52E2 DA0164C2 E6FC5210 DA01A8C3 C084 5C34 F6F446F7',
        0x46A4:'F6F4E8E0 F0C4 F2FD46F7 DA016ABF F6F442F7',
        0x1BF6A:'00CD 9A880310 E6F4FFFF DB00 F04C DB00',
        0x203A:'8A342700 8A342510 8A342330 8A342150',
        0x204A:'F2F242F7 2D1E 0ABF8000 9A3505D0 02F256F7 9D02 E6F2FFFF F032 D120 3EE0 02F252FE F6F286FE',
        0x2288:'F2F242F7',
    }
    # The equivalent CC0 interval path and every instruction in the central CC3 proof
    # are exported in the previous targeted Ghidra probe, rather than inferred from xrefs.
    listing=(OUT/'rpm_limiter_probe/state_targets_listing.tsv').read_text(encoding='utf-8')
    expected_decodes={0x204A:'mov r2,0xf742',0x2058:'add r2,0xf756',
                      0x2068:'add r2,0xfe52',0x206C:'mov 0xfe86,r2',
                      0x2288:'mov r2,0xf742',0x22A6:'add r2,0xfe52',0x22AA:'mov 0xfe80,r2'}
    lines={int(c[0],16):c for line in listing.splitlines() if len(c:=line.split('\t'))>=3
           and len(c[0])==6 and all(ch in '0123456789abcdefABCDEF' for ch in c[0])}
    for p,decode in expected_decodes.items():
        assert lines[p][2].lower()==decode,(hex(p),lines.get(p))
        probes[p]=lines[p][1]
    for name,b in images.items():
        assert sha(b)==manifest[name]['sha256']
        for p,h in probes.items():
            raw=bytes.fromhex(h);assert b[p:p+len(raw)]==raw,(name,hex(p))
        assert b[0x105EC:0x105F5]==bytes.fromhex('08 31 3F 4D 5C 6B 7A 8A 99')
        assert b[0x11052:0x1105A]==bytes([191,89,57,40,30,22,18,15])
    result={'date':'2026-11-04','image_manifest':manifest,'raw_anchor_checks':len(probes)*len(images),
            'anchors':{f'0x{p:05X}':h.replace(' ','').upper() for p,h in probes.items()},
            'producer':'46A4 storesE0E8, then46A8..46B2 callsBF6A to formF742=sat_u16(E0E8+F746)',
            'helper':'1BF6A is saturating unsigned addition, without a shift/multiply/divide',
            'CC3_consumer':'204A..206C: loadF742, optional saturating addF756 whenFD6A.13=1, addcurrentT1(FE52), storeCC3(FE86)',
            'CC0_consumer':'2288..22AA: analogous path fromF742 through optional correction toT1 andCC0(FE80)',
            'unit_conclusion':'In the traced unsaturated active path, one raw increment ofE0E8 contributes oneT1 compare count. This identifies the timer-count domain without measuring the clock.',
            'nominal_time_if_T1_4us':'4us perE0E8 raw count before the traced additionalpulse corrections, not a direct11EAC cell conversion',
            'voltage_offset_table':{'table_offset':'0x11052','axis_offset':'0x105EC',
                                    'axis_input':'E252 battery-voltage byte',
                                    'axis_V':[4.9,6.3,7.7,9.2,10.7,12.2,13.8,15.3],
                                    'values_raw':[191,89,57,40,30,22,18,15],
                                    'values_T1_counts':[1528,712,456,320,240,176,144,120],
                                    'nominal_ms_if_T1_4us':[6.112,2.848,1.824,1.280,0.960,0.704,0.576,0.480],
                                    'formula':'F746=8*interpolated_u8(11052,E252); F742=sat_u16(E0E8+F746)',
                                    'lookup_mode':'interpolating','output_unit_proven':'T1 counts, raw lookup result multiplied by8',
                                    'physical_role':'Voltage-dependent additive timing term in injection compare duration path',
                                    'physical_mechanism':'Injector opening/dead-time interpretation not independently measured',
                                    'ms_scale_status':'NOMINAL_IF_T1_4us; not an electrical timing measurement'},
            'limits':['Branches can skip compare updates; saturating sums can hide an input increment.',
                      'Late-compare recovery and other scheduler states can change realized outputs.',
                      'T1 tick in seconds still depends on the active CPUclock and prescaler.',
                      'Own has FF gaps elsewhere in the complete producer function, despite these anchors being preserved.',
                      'No physical injector-pin timing was measured; no11EAC engineering-unit override was made.'],
            'inputs_unchanged':True,'modified_bin_written':False,'hardware_access':False}
    for n,v in manifest.items():assert sha((ROOT/v['path']).read_bytes())==v['sha256']
    (OUT/'injection_timer_domain.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'raw_anchor_checks':result['raw_anchor_checks'],'inputs_unchanged':True}))
if __name__=='__main__':main()
