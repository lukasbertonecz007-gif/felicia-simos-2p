"""Audit throttle target, PI curves, signed voltage gain and PWM2 register path.

Only reads firmware. Local arithmetic checks do not simulate the engine or motor.
"""
from pathlib import Path
import csv,hashlib,json,random

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'03_Analyzy/RE_2026-11-05'
OLD=ROOT/'03_Analyzy/RE_2026-11-04'
def sha(b):return hashlib.sha256(b).hexdigest().upper()
def s16(v):return v-65536 if v>=32768 else v
def clip(v):return max(-32768,min(32767,v))

def main():
    manifest=json.loads((OLD/'discrete_phase_trim.json').read_text(encoding='utf-8'))['image_manifest']
    images={n:(ROOT/v['path']).read_bytes() for n,v in manifest.items()}
    ref=images['OK4326']
    probes={
        0x593A:'F2FC76E0 DA00A65B 7C84 F7F875E2',
        0x5C60:'DA0110C0 F2F5AC02 1B45 F2F40EFE F6F460E0 F6F430E0 F2FC7AE0 DA00A65B F6F45EE0',
        0x9514:'E6FC860A F2FD94E0 DA01B4C2 E6FC5C1E DA01C4C3 F6F428E0',
        0x9540:'C2F575E2 5C85 42F528E0',
        0x95A6:'F2F428E0 F6F424E0',
        0xD126:'F2FC24E0 7C1C F0D4 7C1D DA01AABF F6F44CE0',
        0xD158:'E6FC340B F2FD4CE0 06FD0080 DA01B4C2 E6FC8824 DA01C4C3 26F40080 F6F44AE0',
        0xD178:'E6FC220B F2FD4CE0 06FD0080 DA01B4C2 E6FC7824 DA01C4C3 F0D4 26FD0080 F2FC48E0 DA01ECBE F6F448E0',
        0xD1C6:'F2FC4AE0 F2FD48E0 DA01ECBE F6F446E0',
        0xD228:'E6FCEC05 C2FD52E2 DA0164C2 E6FC2B0C DA01A8C3 C08D 5C8D F2FC44E0 DA0142C0 F6F444E0',
        0xD310:'F0C4 81C0 E6FDFFFF DA01DEC0 E6F2007D 1B42 F2F50CFE F2F40EFE F21A0CFE 1FEA',
        0xD332:'F2FC44E0 E6FDFFFF DA01DEC0 E6F2007D 1B42 F2F50CFE F2F40EFE F21A0CFE 1EEA',
        0x17E30:'2FE8 D180 2EE9 2FE9 D190 E61A0000 E61EFF7C 76980400 76990400',
        0x1C042:'E6FE0080 F04C 4840 DD0B 8140 1B4D 7BEE 4D10 F2F40EFE 46F40080 9D0B 8140 0D0E',
        0x1C062:'1B4D 7BEE 4D09 F2F40EFE 46F4FF7F 9D04 0D05 E6F40080 0D02 E6F4FF7F DB00',
        0x1C1B4:'48D0 CD06 40CD BD02 F04D DB00 F04C DB00 40CD DD02 F04D DB00 F04C DB00',
    }
    for n,b in images.items():
        assert sha(b)==manifest[n]['sha256']
        for p,h in probes.items():
            raw=bytes.fromhex(h);assert b[p:p+len(raw)]==raw,(n,hex(p))
        for p,z in ((0xD102,0xD356),(0x937A,0x9530),(0x17DFA,0x17E66)):
            assert b[p:z]==ref[p:z],(n,hex(p))
        assert b[0x10C2B:0x10C33]==bytes([128]*8)
        assert int.from_bytes(b[0x105E4:0x105E6],'little',signed=True)==22938
        assert int.from_bytes(b[0x105E6:0x105E8],'little',signed=True)==-22938
    records=[]
    definitions=[(0x10C2B,0x105EC,'u8','u8','Signed actuator-command voltage multiplier, gain raw/128'),
                 (0x12478,0x10B22,'u16le','u16le','Integrator increment per controller update, decoded as raw-32768'),
                 (0x12488,0x10B34,'u16le','u16le','Proportional actuator command, decoded as raw-32768')]
    for p,a,encoding,aencoding,role in definitions:
        w=1 if encoding=='u8' else 2;aw=1 if aencoding=='u8' else 2
        per={}
        for n,b in images.items():
            ar=b[a:a+9*aw];decoded=[int.from_bytes(ar[i:i+aw],'little') for i in range(0,len(ar),aw)]
            assert decoded[0]==8 and all(x<y for x,y in zip(decoded[1:],decoded[2:]))
            raw=b[p:p+8*w];values=[int.from_bytes(raw[i:i+w],'little') for i in range(0,len(raw),w)]
            per[n]={'raw_hex':raw.hex().upper(),'values_raw':values,'sha256':sha(raw),
                    'axes':[{'offset':a,'encoding':aencoding,'count':8,'nodes_raw':decoded[1:],'raw_hex':ar.hex().upper()}]}
        assert len({x['raw_hex'] for x in per.values()})==1
        records.append({'table_offset':p,'table_offset_hex':f'0x{p:05X}','dimensions':[8],'cell_count':8,
                        'value_encoding':encoding,'lookup_mode':'interpolating','role':role,'per_image':per})
    # C042 is signed magnitude division by32768 with signed saturation.
    def register_gain(d,v):
        magnitude=abs(d);product=magnitude*(v<<8)
        quotient=product//32768
        if d<0:return -32768 if quotient>=32768 else -quotient
        return 32767 if quotient>=32767 else quotient
    for code in range(65536):
        d=s16(code);assert register_gain(d,128)==d
    rng=random.Random(0xC042);pairs=[(rng.randrange(-32768,32768),rng.randrange(256)) for _ in range(10000)]
    pairs +=[(d,v)for d in(-32768,-32767,-1,0,1,32767)for v in(0,1,127,128,129,255)]
    for d,v in pairs:
        q=abs(d)*v//128;assert register_gain(d,v)==clip(-q if d<0 else q)
    # All signed words are mapped through C0DE(abs,FFFF) and unsigned highword.
    pwm_examples=[];widths=[]
    for code in range(65536):
        d=s16(code);m=abs(d);product=m*65535;hi=product>>16;lo=product&65535
        q=65535 if hi>=32768 else (hi<<1)+(lo>>15)
        width=(q*32000)>>16
        assert q==min(65535,m*65535//32768) and 0<=width<=31999
        widths.append(width)
        if d in(-32768,-16384,-1,0,1,16384,32767):
            pwm_examples.append({'E044_signed':d,'normalized_command_percent':d*100/32768,
                                 'PW2':width,'P8_1_latch':int(d<0),'P7_2_high_percent_if_configured_as_init':width*100/32000})
    # Center interpolation is exact at the equal-distance +/-33 error knots.
    for table in records[1:]:
        v=table['per_image']['OK4326']['values_raw'];a=table['per_image']['OK4326']['axes'][0]['nodes_raw']
        assert a[3]==32735 and a[4]==32801 and (v[3]+v[4])//2==32768
    with (OUT/'throttle_PI_knots.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=['table','role','axis_encoded','error_signed_counts','programmed_error_deg','value_encoded','signed_command_counts','normalized_command_or_increment_percent']
        writer=csv.DictWriter(f,fieldnames=fields,delimiter=';');writer.writeheader()
        for table in records[1:]:
            per=table['per_image']['OK4326']
            for a,v in zip(per['axes'][0]['nodes_raw'],per['values_raw']):
                writer.writerow(dict(zip(fields,[table['table_offset_hex'],table['role'],a,a-32768,(a-32768)/256,v,v-32768,(v-32768)*100/32768])))
    target_axis=ref[0x10A86:0x10A98];target_raw=ref[0x11E5C:0x11E6C]
    assert int.from_bytes(target_axis[:2],'little')==8
    target_nodes=[int.from_bytes(target_axis[i:i+2],'little')for i in range(2,18,2)]
    target_values=[int.from_bytes(target_raw[i:i+2],'little')for i in range(0,16,2)]
    for b in images.values():
        assert b[0x10A86:0x10A98]==target_axis and b[0x11E5C:0x11E6C]==target_raw
    with (OUT/'11E5C_programmed_target_knots.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['internal_request_axis_raw','target_word_raw','programmed_target_deg'])
        for a,v in zip(target_nodes,target_values):w.writerow([a,v,v/512])
    listing=(OUT/'throttle_probe/targeted_listing.tsv').read_text(encoding='utf-8')
    line=next(x for x in listing.splitlines() if x.startswith('017E3E\t'))
    result={'date':'2026-11-05','image_manifest':manifest,'raw_anchor_checks':len(probes)*3,'tables':records,
            'target_11E5C':{'axis_offset':'0x10A86','axis_raw_hex':target_axis.hex().upper(),'axis_nodes_raw':target_nodes,
                            'table_offset':'0x11E5C','raw_hex':target_raw.hex().upper(),'values_raw':target_values,
                            'programmed_target_deg':[v/512 for v in target_values],'all_three_images_equal':True},
            'angle_domain':{'E275':'floor(5BA6(E076)/256), diagnosed0.5degree perbytecount',
                            'word_scale_deg_per_count':1/512,'shared_calibration':'E060/E030 scale5BA6; E05E samehelper;5B18 interpolates between E030/E05E angularanchors',
                            'E028':'lookup11E5C result, conditionally copied toE024 target',
                            'E04C':'floor(u16(E024)/2)-floor(u16(E022)/2), signedBFAA result',
                            'error_scale_deg_per_count':1/256,'limit':'Programmed/diagnostic angular convention, not a mechanical angle measurement'},
            'controller':{'P':'E04A=interp12488(E04C+32768)-32768',
                          'I':'E048=clamp(sat_s16(previousE048+interp12478(E04C+32768)-32768),-22938,22938)',
                          'sum':'E046=sat_s16(E04A+E048)',
                          'position_dependent_offsets':{'ROM1019C_byte':2,'programmed_deadband_deg':1,
                                                        'ROM103FE_signed':-1638,'ROM10400_signed':1638,
                                                        'normalized_offset_percent':1638*100/32768},
                          'voltage_stage':'E044=clip_s16(sign(x)*floor(abs(x)*interp10C2B(E252)/128))',
                          'fault_gates':'DecodedFD02.11 branch can clearE044 before the PWMwrite; other branches can bypassPI or chooseother targets'},
            'C042_unity_model_cases':65536,'C042_boundary_random_model_cases':len(pairs),'PWM_word_model_cases':65536,
            'PWM2':{'PW2_register':'FE34','PT2_register':'F034','PP2_register':'F03C','PP2_initial':31999,'period_CPU_counts_if_PTI2_0_PM2_0':32000,
                    'nominal_frequency_Hz_if_fCPU_16MHz':500,'formula':'PW2=floor(min(65535,floor(abs(s16(E044))*65535/32768))*32000/65536)',
                    'pin':'P7.2; initializedlatch1 invertsmodulePWM; P8.1latch selectsbranch sign',
                    'examples':pwm_examples,'limits':'Configurationandoutputenableconditional; neither vehicleconnector nor motor wire was traced/measured'},
            'EXTR2_register_correction':{'source':'17E38 D190;17E3A E61A0000;17E3E E61EFF7C',
                                         'correct_destinations':['F034/PT2','F03C/PP2'],
                                         'observed_Ghidra_second_instruction':line,
                                         'primary_basis':'C166ISM p39/77: twoinstructions evenifmulti-cycle;C167UM Table16-2 period/counteraddresses'},
            'limits':['These are local instruction/data proofs, not live closed-loop motor tests.',
                      'Nominal angular units follow the proven diagnostic convention and shared arithmetic domains.',
                      'PWMperiodinseconds still depends on activefCPU; other modes/disablebranches can overrideoutput.',
                      'Inputdomain E094 has not been physically identified as an airmass/percentage; it remains an internal request.'],
            'inputs_unchanged':True,'modified_bin_written':False,'hardware_access':False}
    for n,v in manifest.items():assert sha((ROOT/v['path']).read_bytes())==v['sha256']
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'throttle_controller.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k]for k in('raw_anchor_checks','C042_unity_model_cases','C042_boundary_random_model_cases','PWM_word_model_cases','inputs_unchanged')}))
if __name__=='__main__':main()
