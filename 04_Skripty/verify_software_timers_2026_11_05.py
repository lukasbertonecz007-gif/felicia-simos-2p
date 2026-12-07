"""Audit indirect countdown consumers, their nominal cadence and the throttle gate."""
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
        0xE8:'FA00403A',0x3A40:'C6080CF6 063AFA00',
        0x3AA2:'F3F25FF8 4924 3D04 5F26 F78E5FF8 0D02 258F5FF8',
        0x17436:'D180 E6BA5B00',0x1743C:'1A930D0F',0x1746E:'1A90434F',
        0x179C4:'9A261750 5E26 DA01EA77',
        0x1784C:'D494DEF6 2D14 2891 3D0E C0C4 5C14 C494DEF6 C0C4 5C24 F0A4 D44AC485 D45AC685 DA01EC7F',
        0x178F4:'D49418F7 2D14 2891 3D0E C0C4 5C14 C49418F7 C0C4 5C24 F0A4 D44A3C86 D45A3E86 DA01EC7F',
        0x1783A:'E12A F7FA26F8',0x1788C:'E7FA1400 F7FA27F8',0x178E0:'E7FAC800 F7FA28F8',
        0x185D8:'F4960000',0x18658:'FCCB0000',0x96F4:'0F18 DB00',
        0x733E:'F68EE8F6',0x971E:'F2F4E8F6 3D12',
        0x1766A:'8A110230 EA009A77 F2F400E0 46F4FFFF 9D03 0841 F6F400E0',
        0x7AB8:'F68E00E0',
        0xCAC6:'E6FC9A09 F2FD02E0 DA010AC5 E6FCE00C DA0132C5 F1C8 43FC75E2',
        0xCBFC:'8A0B04A0 C2F41C01 F6F420F7 AF0B DB00',
    }
    for n,b in images.items():
        assert sha(b)==manifest[n]['sha256']
        for p,h in probes.items():
            x=bytes.fromhex(h);assert b[p:p+len(x)]==x,(n,hex(p))
        assert b[0x185F4]==12 and b[0x18664]==10
        assert b[0x10CE0:0x10CF0]==bytes([149]*14+[144]*2)
        assert b[0x100EE]==31 and b[0x10115]==104
        assert b[0x101CB]==110 and b[0x101CC]==1 and b[0x1011C]==255
    assert 0xF6DE+2*5==0xF6E8 and 0xF718+2*7==0xF726
    # Count source interrupts, flag generation and steady dividers for 400 base calls.
    irq_div=0;base_calls=0;remaining={2:2,20:20,200:200};fires={2:0,20:0,200:0}
    for _ in range(2000):
        if irq_div==4:
            irq_div=0;base_calls+=1
            for divider in remaining:
                remaining[divider]-=1
                if remaining[divider]==0:remaining[divider]=divider;fires[divider]+=1
        else:irq_div+=1
    assert base_calls==400 and fires=={2:200,20:20,200:2}
    # Gate is discrete greatest-knot <= input, not interpolating.
    axis=ref[0x1099A:0x109BC]
    nodes=[int.from_bytes(axis[i:i+2],'little') for i in range(2,len(axis),2)]
    assert int.from_bytes(axis[:2],'little')==16 and nodes[14]==5216
    thresholds=list(ref[0x10CE0:0x10CF0])
    def threshold(rpm):
        i=0
        for j,k in enumerate(nodes):
            if rpm>=k:i=j
        return thresholds[i]
    assert threshold(0)==149 and threshold(5215)==149 and threshold(5216)==144 and threshold(65535)==144
    table_images={}
    for n,b in images.items():
        raw=b[0x10CE0:0x10CF0];araw=b[0x1099A:0x109BC]
        assert araw==axis
        table_images[n]={'raw_hex':raw.hex().upper(),'values_raw':list(raw),
                         'axes':[{'offset':0x1099A,'encoding':'u16le','count':16,'nodes_raw':nodes,'raw_hex':araw.hex().upper()}]}
    table={'table_offset':0x10CE0,'table_offset_hex':'0x10CE0','dimensions':[16],'cell_count':16,
           'value_encoding':'u8','lookup_mode':'discrete','per_image':table_images,
           'output_unit':'Throttle-angle threshold: raw*0.5 degrees by diagnosed E275 convention',
           'selection_condition':'Basic retention gate for FD16.10; equality passes, timer callback is also required for setting the bit',
           'meaning':'RPM-dependent large-throttle qualification for the additive fuel correction mode'}
    timer_curve={}
    for n,b in images.items():
        values=list(b[0x10D31:0x10D35])
        timer_curve[n]={'raw_nodes':values,'counter_nodes':[4*v for v in values],
                        'T8_counts_per_raw_unit':10000,'nominal_ms_if_T8_4us_per_raw_unit':40,
                        'nominal_seconds_at_knots_if_T8_4us':[v*0.04 for v in values]}
    result={'date':'2026-11-05','image_manifest':manifest,'raw_anchor_checks':len(probes)*3,
            'source_period_T8_counts':250,'base_scheduler_flag_every_source_irqs':5,
            'CC26_interrupt_enable':'17436 D180 is EXTR#1; following17438 E6BA5B00 writes ESFRF174/CC26IC=005B withIEbit6=1',
            'base_flag_period_T8_counts':1250,'divider_model_source_irqs':2000,'divider_model_fires':fires,
            'F6E8_bank':{'base':'F6DE','index':5,'count_descriptor_file':'185F4','count':12,'divider':2,
                         'counter_tick_T8_counts':2500,'nominal_counter_tick_ms_if_T8_4us':10,
                         'callback_pointer_file':'185D8','callback':'0096F4','effect':'BSET FD30.0'},
            '10D31_timer_curve':timer_curve,
            'F726_bank':{'base':'F718','index':7,'count_descriptor_file':'18664','count':10,'divider':200,
                         'counter_tick_T8_counts':250000,'nominal_counter_tick_seconds_if_T8_4us':1,
                         'callback_pointer_file':'18658','callback':'00CBFC','effect':'conditional F720 preload, then BSET FD16.10'},
            'F726_delay_parameters':{'ROM101CB':110,'ROM101CC':1,'nominal_seconds_if_T8_4us':[110,1]},
            'E000_counter':{'increment':'17672..1767E when FD22.3=1','divider':20,'tick_T8_counts':25000,
                            'nominal_tick_seconds_if_T8_4us':0.1,'reset':'7AB8','saturates_at':65535,
                            'meaning':'Qualified software elapsed-interval counter; no physical reset event assigned'},
            'gate_basic_requirements':{'FD34_0':0,'E275':'at least selected threshold','E24E_min':31,
                                       'E002_RPM_lower_bin_start':992,'E253_min':104,'coolant_min_degC':30,'FD36_15':0},
            'gate_long_delay_window':{'E24E_strictly_above':81,'E24E_strictly_below':109,
                                      'E000_strictly_above':10692,'E000_strictly_below':11793,
                                      'FD08_B_C':'latch/control delay reload; no simple instantaneous equivalence claimed'},
            'tables':[table],
            'limits':['Nominal cadence assumes timely flag consumption and valid divider state; flag coalescing and scheduler latency can delay expiration.',
                      'Seconds depend on active T8 clock; exact timer-count conversion does not measure crystal/CPUclock.',
                      'CC26 ISR has own FF holes after the preserved flag-setting anchors; complete ISR reasoning uses references.',
                      'The exact vehicle function of FD30.0 remains open even though its countdown source and software-time unit are now identified.'],
            'inputs_unchanged':True,'modified_bin_written':False,'hardware_access':False}
    for n,v in manifest.items():assert sha((ROOT/v['path']).read_bytes())==v['sha256']
    (OUT/'software_timers.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'raw_anchor_checks':result['raw_anchor_checks'],'base_calls':base_calls,'divider_fires':fires,
                      'new_discrete_table_cells':16,'inputs_unchanged':True}))
if __name__=='__main__':main()
