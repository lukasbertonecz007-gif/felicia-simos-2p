"""Read-only proof anchors, limiter selection and exact fixed-point arithmetic.

The arithmetic models cover local C166 instruction sequences, not a running ECU.
"""
from pathlib import Path
import hashlib
import json
import random

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'03_Analyzy/RE_2026-11-04'

def sha(b):return hashlib.sha256(b).hexdigest().upper()

def main():
    manifest=json.loads((OUT/'discrete_phase_trim.json').read_text(encoding='utf-8'))['image_manifest']
    images={n:(ROOT/v['path']).read_bytes() for n,v in manifest.items()}
    for n,b in images.items():assert sha(b)==manifest[n]['sha256']
    ref=images['OK4326']
    windows=((0xAEBA,0xB008),(0xB0AA,0xB240),(0x1C01E,0x1C042),(0x1C0DE,0x1C106))
    for n,b in images.items():
        for a,z in windows:assert b[a:z]==ref[a:z],(n,hex(a),hex(z))
    probes={
        0xAEBA:'9A131490 9A240530 F3F8DE00 F7F88EF6 0D1C',
        0xAECC:'E6FCE805 C2FD75E2 DA0164C2 E6FC280C DA01A8C3 F7F88EF6',
        0xAEE6:'9A240930 8A230240 9A230550 F3F8DD00 F7F88EF6 0D04 F3F8DB00 F7F88EF6',
        0xAF98:'F3F88EF6 43F8DF00 FD04 F3FADF00 F7FA8EF6',
        0xAFAA:'F3F84EE2 43F88EF6 8D12 FF0B 43F8E100 FD22',
        0xAFD8:'C2FC8EF6 C2FDE000 DA01E8BF 43F84EE2 FD0B FE0B',
        0x7B6A:'9A260440 8A090250 9A000240 0F34 DB00 9A0B02F0 0F34 DB00 0E34 DB00',
        0xB0CA:'E6F92AE1',
        0xB1E0:'F3F853E2 43F81601 8D0A D4491800 7C44 D4591C00 7C45 0045 C4491A00',
        0xB1FE:'D4C91800 06FC0080 F4893500 C08D 5C8D DA011EC0 06F40080 7C44 D4591C00 7C45 0045 C4491A00',
        0x1C01E:'48C0 DD09 F04C 8140 1B4D F2F40EFE F2F40CFE 8140 DB00 F04D 1B4C F2F40EFE F2F40CFE DB00',
        0x1C0DE:'F04C 1B4D F2F40EFE F2F40CFE 46F40080 9D08 F2F40CFE 5C14 F2F50EFE 7CF5 0045 DB00 E6F4FFFF DB00',
    }
    for n,b in images.items():
        for p,h in probes.items():
            expected=bytes.fromhex(h)
            assert b[p:p+len(expected)]==expected,(n,hex(p))
        assert b[0x100DB:0x100E2]==bytes.fromhex('BC 2F 4E 7D CD 01 C2')
        assert b[0x105E8:0x105EC]==bytes.fromhex('03 03 0B 40')
        assert b[0x10C28:0x10C2B]==bytes([156]*3)
        assert b[0x10116]==157
        assert int.from_bytes(b[0x10226:0x10228],'little')==288
    floor_raw=bytes.fromhex('F2F4E6E0 42F42602 9D06 F2F52602 F6F5E6E0')
    # Own has one of its pre-existing FF blocks here; do not assert its missing code.
    for n in ('OK4326','AC4329'):assert images[n][0x461A:0x461A+len(floor_raw)]==floor_raw
    # Models explicitly retain word halves and the sign/magnitude path.
    def q15_register(a,b):
        p=a*b; hi=p>>16;lo=p&65535
        return 65535 if hi>=32768 else (hi<<1)+(lo>>15)
    def signed_high(d,k):
        magnitude=(abs(d)*(k<<8))>>16
        return -magnitude if d<0 else magnitude
    rng=random.Random(0xC166)
    pairs=[(a,b) for a in (0,1,127,128,255,256,32767,32768,65534,65535)
           for b in (0,1,127,128,255,256,32767,32768,65534,65535)]
    pairs += [(rng.randrange(65536),rng.randrange(65536)) for _ in range(10000)]
    for a,b in pairs:assert q15_register(a,b)==min(65535,(a*b)//32768)
    # Every signed word and seven coefficient boundaries; exact truncation to zero.
    signed_cases=0
    for d in range(-32768,32768):
        for k in (0,1,63,128,192,254,255):
            expected=(abs(d)*k)//256
            if d<0:expected=-expected
            assert signed_high(d,k)==expected
            signed_cases+=1
    unity_cases=0
    for a in range(65536):
        assert q15_register(a,128<<8)==a
        unity_cases+=1
    # Tiny product is a concrete counterexample to the rejected rounding formula.
    assert q15_register(1,64<<8)==0
    assert ((1*64+64)//128)==1
    # All four selector flags. Later mode clamps can still alter the chosen byte.
    selected=[]
    for state in range(16):
        special=bool(state&1);s3=bool(state&2);s4=bool(state&4);s5=bool(state&8)
        if special:
            address=0x10C28 if s3 else 0x100DE
            value=156 if s3 else ref[address]
        else:
            address=0x100DD if s3 and (s4 or s5) else 0x100DB
            value=ref[address]
        selected.append({'FD26_9':int(special),'FD48_3':int(s3),'FD46_4':int(s4),'FD46_5':int(s5),
                         'initial_source':f'0x{address:05X}','raw':value,'RPM':value*32})
    # Instruction compare directions, including equality and the one-code hold band.
    hysteresis=[]
    for threshold in (78,125,156,188,205):
        release=max(0,threshold-ref[0x100E0])
        for rpm_byte in range(256):
            action='set' if rpm_byte>=threshold else 'clear' if release>rpm_byte else 'hold'
            if action=='clear':assert rpm_byte<=threshold-2
            if rpm_byte==threshold-1:assert action=='hold'
        hysteresis.append({'threshold_raw':threshold,'set_first_RPM':threshold*32,
                           'clear_last_RPM':(release-1)*32,'hold_RPM':release*32})
    table_images={n:{'raw_hex':b[0x10C28:0x10C2B].hex().upper(),
                     'axis_raw_hex':b[0x105E8:0x105EC].hex().upper(),'values_raw':[156]*3}
                  for n,b in images.items()}
    table={'table_offset':0x10C28,'table_offset_hex':'0x10C28','value_encoding':'u8',
           'dimensions':[3],'cell_count':3,'lookup_mode':'interpolating',
           'axis_offset':0x105E8,'axis_count':3,'axis_nodes_raw':[3,11,64],
           'axis_input':'E275, diagnosed throttle-angle byte','axis_display_deg':[1.5,5.5,32],
           'output_raw_scale_RPM':32,'values_RPM':[4992]*3,'per_image':table_images,
           'selection_condition':'FD26.9=1 and FD48.3=1; supplies initial F68E before later mode clamps and upper bound',
           'physical_mode_name':'UNASSIGNED; status flags have not been diagnosed as a physical operating mode'}
    tun=(ROOT/'02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/50.TUN').read_bytes()
    assert sha(tun)=='268FF44E09C289ED3A6F39BA6A553B568F96AEF7EBBEE24053702D86D609B762'
    scalar_rows=[]
    for p,role in ((0x100DB,'default initial threshold'),(0x100DD,'alternate initial threshold'),
                   (0x100DE,'special initial threshold'),(0x100DF,'upper bound on F68E'),
                   (0x100E0,'release margin'),(0x100E1,'E3F8.1 extra threshold, strict greater-than')):
        scalar_rows.append({'offset':f'0x{p:05X}','role':role,'reference_raw':ref[p],
                            'reference_RPM_or_delta':ref[p]*32,'TUN_raw':tun[p],'TUN_RPM_or_delta':tun[p]*32})
    for n,b in images.items():assert sha((ROOT/manifest[n]['path']).read_bytes())==manifest[n]['sha256']
    result={'date':'2026-11-04','image_manifest':manifest,'raw_anchor_checks':len(probes)*len(images),
            'common_code_windows':{f'{a:05X}-{z-1:05X}':sha(ref[a:z]) for a,z in windows},
            'scalar_parameters':scalar_rows,'initial_selector_truth_table':selected,'hysteresis':hysteresis,
            'tables':[table], 'arithmetic_checks':{'q15_cases':len(pairs),'signed_highword_cases':signed_cases,
                'F69C_128_exact_unity_cases':unity_cases,'rounding_counterexample':{'E0E6':1,'F69C':64,'actual':0,'rejected_rounding_result':1}},
            'formula_C0DE':'min(65535,floor(a*b/32768)); no round-to-nearest',
            'formula_C01E_for_byte_k':'sign(d)*floor(abs(d)*k/256)',
            'warm_E144_writer':'(u16(E142)>>4)+(u16(E146)>>4), when E253>=157 and R9=E12A',
            'E0E6_floor':{'logical_ROM_address':'0x0226','file_offset_if_DPP0_4':'0x10226',
                         'encoding':'u16le','raw_hex':'2001','value_raw':288,
                         'consumer_offset':'0x0461A','consumer_raw_hex':floor_raw.hex().upper(),
                         'consumer_checked_in':['OK4326','AC4329'],
                         'own_consumer_gap':'Original own 0x4600..0x463F is FF; parameter bytes at 0x10226 are preserved.',
                         'physical_time_unit':'Not electrically measured; not asserted here'},
            'limits':['Normal DPP0=4 required for logical-to-file ROM mapping.',
                      'Local instruction models are not full ECU/engine emulation.',
                      'Later state branches can lower the chosen F68E; the extra E3F8.1 threshold is conditional on entering the set branch.',
                      'The exact physical compare output load and live activation were not measured.'],
            'inputs_unchanged':True,'modified_bin_written':False,'hardware_access':False}
    (OUT/'limiter_unit_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'raw_anchor_checks':result['raw_anchor_checks'],'arithmetic_checks':result['arithmetic_checks'],
                      'selector_states':len(selected),'new_lookup_cells':3,'inputs_unchanged':True}))

if __name__=='__main__':main()
