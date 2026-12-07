"""Audit the initial/effective fuel factor, two new lookups and neutral reference.

Reads original images only. Models local arithmetic, not live ECU execution.
"""
from pathlib import Path
import csv,hashlib,json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'03_Analyzy/RE_2026-11-04'
def sha(b):return hashlib.sha256(b).hexdigest().upper()
def sat(x):return min(65535,max(0,x))

def main():
    manifest=json.loads((OUT/'discrete_phase_trim.json').read_text(encoding='utf-8'))['image_manifest']
    images={n:(ROOT/v['path']).read_bytes() for n,v in manifest.items()}
    ref=images['OK4326']
    common={
        0x4876:'E6F40010 F6F4ECE0',
        0x454E:'F2FCECE0 7C1C F2FDF2E0 DA016ABF F0C4 C2FD8EE2 5C3D DA016ABF F6F4ECE0',
        0x45A2:'F2FCECE0 F2FDFEE0 7C1D DA016ABF F6F4ECE0',
        0x45DE:'F0C4 F2FDECE0 E6FE0008 DA0160C1 F6F4E6E0',
        0x1C080:'F04C C084 F05D C0A5 0B45 F2F40EFE F2F40EFE 7C84 DB00',
        0x151EA:'DA001041 DA002C48',
        0x186AA:'60510100 90830000 42440000',
    }
    producer={0x4508:'E6FCA808 C2FD5AE2 DA0164C2 E6FCB108 C2FD58E2 DA0154C3 E6FC4814 DA01DEC3 F7F88EE2',
              0x452C:'E6FC2E08 C2FD4EE2 DA0164C2 E6FCBA12 DA01A8C3 C08D C2FC8EE2 DA0180C0 F7F88EE2'}
    for n,b in images.items():
        assert sha(b)==manifest[n]['sha256']
        for p,h in common.items():
            raw=bytes.fromhex(h);assert b[p:p+len(raw)]==raw,(n,hex(p))
        assert b[0x15000:0x15160]==ref[0x15000:0x15160]
        assert b[0x10194]==0 and int.from_bytes(b[0x10226:0x10228],'little')==288
    for n in ('OK4326','AC4329'):
        for p,h in producer.items():
            raw=bytes.fromhex(h);assert images[n][p:p+len(raw)]==raw,(n,hex(p))
    assert images['own_5WP4326'][0x4500:0x4540]==bytes([255]*64)
    tables=[]
    definitions=[(0x11448,[8,8],[0x108A8,0x108B1],['E25A altitude correction signal, scale not assigned','E258 absolute MAP, raw*0.5 kPa']),
                 (0x112BA,[8],[0x1082E],['E24E intended RPM/32 byte'])]
    for p,dims,axis_offsets,inputs in definitions:
        count=1
        for n in dims:count*=n
        per_image={}
        for name,b in images.items():
            axes=[]
            for a,n,label in zip(axis_offsets,dims,inputs):
                raw=b[a:a+n+1];assert raw[0]==n
                assert all(x<y for x,y in zip(raw[1:],raw[2:]))
                axes.append({'offset':a,'encoding':'u8','count':n,'nodes_raw':list(raw[1:]),'raw_hex':raw.hex().upper(),'input':label})
            data=b[p:p+count]
            per_image[name]={'raw_hex':data.hex().upper(),'sha256':sha(data),'values_raw':list(data),'axes':axes}
        assert len({v['raw_hex'] for v in per_image.values()})==1
        tables.append({'table_offset':p,'table_offset_hex':f'0x{p:05X}','dimensions':dims,'cell_count':count,
                       'value_encoding':'u8','lookup_mode':'interpolating','per_image':per_image,
                       'producer_context':'Complete OK/AC program; own has FF at4500..453F, data and later arithmetic preserved'})
    assert max(tables[0]['per_image']['OK4326']['values_raw'])==17
    assert tables[1]['per_image']['OK4326']['values_raw']==[255,255,255,255,239,199,172,150]
    # C080 uses zero-extended bytes and MUL, then logical high-byte extraction.
    mul_cases=0
    for v in range(256):
        for r in range(256):
            mdl=(v*r)&65535
            assert (mdl>>8)==(v*r)//256
            mul_cases+=1
    # The initial4096 is halved BEFORE multiplication by effectiveG/2048.
    def effective(initial,addend,q,term):
        return sat(sat(sat(initial>>1)+addend)+(q<<3)+term)
    assert effective(4096,0,0,0)==2048
    neutral_cases=0
    for x in range(65536):
        f0=sat(x*128//128)
        e6=sat(f0*4096//4096)
        e6=sat(e6*effective(4096,0,0,0)//2048)
        e6=sat(e6*128//128)
        e8=max(288,e6) # zero offsets and ROM[10194]=0
        assert e8==max(288,x)
        neutral_cases+=1
    base=[int.from_bytes(ref[p:p+2],'little') for p in range(0x11EAC,0x120AC,2)]
    assert len(base)==256 and min(base)==334 and max(base)==2350
    assert all(x>=288 for x in base)
    # A steadyE0FE=16*v contributes8*v toG, i.e.v/256 toG/2048.
    for v in range(256):
        g=effective(4096,0,0,(16*v)>>1)
        assert g==2048+8*v
        assert (g-2048)*256==v*2048
    tun_path=ROOT/'02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/50.TUN'
    tun=tun_path.read_bytes()
    assert sha(tun)=='268FF44E09C289ED3A6F39BA6A553B568F96AEF7EBBEE24053702D86D609B762'
    stock_curve=list(ref[0x10C50:0x10C60]);tun_curve=list(tun[0x10C50:0x10C60])
    assert stock_curve==[23]*16 and tun_curve==[23,23,23,23,23,23,23,24,25,26,27,28,29,30,31,31]
    rows=[]
    catalog=json.loads((OUT/'combined_lookup_objects.json').read_text(encoding='utf-8'))
    old=next(o for o in catalog['objects'] if o['table_offset']=='0x11EAC')
    axes=old['per_image']['OK4326']['axes'];rpm=axes[0]['nodes_raw'];pressure=axes[1]['nodes_raw']
    for row,n in enumerate(rpm):
        for col,p in enumerate(pressure):
            x=base[row*16+col]
            rows.append({'row':row,'column':col,'RPM':n,'absolute_kPa':p*0.5,
                         'raw_lookup_at_knot':x,'neutral_E0E8_T1_counts':x,'nominal_base_ms_if_T1_4us':round(x*0.004,3)})
    with (OUT/'11EAC_neutral_reference.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';');w.writeheader();w.writerows(rows)
    curve_rows=[{'RPM':n,'stock_raw':a,'TUN_raw':b,'stock_contribution_percentage_points':a*100/256,
                 'TUN_contribution_percentage_points':b*100/256,
                 'relative_gain_change_if_other_terms_neutral_percent':(b-a)*100/(256+a)}
                for n,a,b in zip(rpm,stock_curve,tun_curve)]
    with (OUT/'10C50_steady_gain_reference.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(curve_rows[0]),delimiter=';');w.writeheader();w.writerows(curve_rows)
    result={'date':'2026-11-04','image_manifest':manifest,'common_raw_anchor_checks':len(common)*3,
            'reference_only_producer_checks':len(producer)*2,'tables':tables,
            'C080_formula':'floor(u8(a)*u8(b)/256)','C080_model_cases':mul_cases,
            'normal_path':'FD12.1=0; initialE0EC shiftedright1 at4552 before modifications and divisionby2048 at45E4',
            'effective_G':'sat_u16(sat_u16(floor(initialE0EC/2)+E0F2)+8*q), then signed8*(z-128) ifFD2E.1=1, otherwise satadd floor(E0FE/2)',
            'q':'floor(interp11448(E25A,E258)*interp112BA(E24E)/256)',
            'initial_4096_neutral_G':2048,'neutral_gain':1,
            'neutral_reference_assumptions':{'FD12_1':0,'initial_E0EC':4096,'E0F2':0,'q':0,'FD2E_1':0,'E0FE':0,
                                            'E291':128,'E144':4096,'E13E':0,'other_offsets':0,'F69C':128,
                                            'k_at_ROM10194':0,'minimum_at_ROM10226':288},
            'neutral_model_cases':neutral_cases,'actual_base_cells_exact_copy_in_neutral_reference':256,
            'base_raw_range':[min(base),max(base)],'neutral_reference_unit':'One lookup-result count equals one E0E8/T1 count under explicit neutral assumptions',
            'base_nominal_ms_if_T1_4us':[min(base)*0.004,max(base)*0.004],
            'steady_10C50_contribution':'v/256 added to multiplier; 0.390625 percentagepoint perraw v unit, when E0FE has reached16*v and FD2E.1=0',
            'stock_10C50_v23_contribution_percent':23*100/256,'TUN_10C50_max_contribution_percent':max(tun_curve)*100/256,
            'stock_10C50_values_raw':stock_curve,'TUN_10C50_values_raw':tun_curve,'TUN_sha256':sha(tun),
            'combined_11448_112BA_max_q':17*255//256,'combined_max_gain_increment_percent':(17*255//256)*100/256,
            'fifo_context':'15000 queues11,12,13 consecutively; table186AA maps11->15160,12->8390,13->4442. Event11 calls482C. No-overrun and completed dispatch required; not a live scheduler trace.',
            'limits':['A neutral reference is an explicit software state, not a measured running-engine state.',
                      'Actual duration also contains interpolation, dynamic modifiers, clamps and voltage correction.',
                      'Seconds remain nominal conditional on the active T1 clock; no ECU was operated.',
                      'OwnFF gaps remain; the missing producer code was decoded from complete references.'],
            'inputs_unchanged':True,'modified_bin_written':False,'hardware_access':False}
    for n,v in manifest.items():assert sha((ROOT/v['path']).read_bytes())==v['sha256']
    (OUT/'fuel_factor_paths.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('common_raw_anchor_checks','reference_only_producer_checks','C080_model_cases','neutral_model_cases','actual_base_cells_exact_copy_in_neutral_reference','inputs_unchanged')}))
if __name__=='__main__':main()
