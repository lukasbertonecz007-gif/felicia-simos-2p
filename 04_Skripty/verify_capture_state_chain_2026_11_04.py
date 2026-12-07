"""Audit capture initialization, six-state period source, and adjacent CC tables.

Only reads source images; models workspace timestamp subtraction, not live ECU.
"""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'03_Analyzy/RE_2026-11-04'
def sha(b):return hashlib.sha256(b).hexdigest().upper()

def main():
    manifest=json.loads((OUT/'discrete_phase_trim.json').read_text(encoding='utf-8'))['image_manifest']
    images={n:(ROOT/info['path']).read_bytes() for n,info in manifest.items()}
    ref=images['OK4326']
    common={
        0x7C:'FA000002',0x180:'FA004A0C',0x184:'FA00023F',
        0x17D7E:'DA015E70',0x1705E:'9BC0',
        0xC4A:'C6087EF8 CC00 E6F00802 E105 FC08 FB88',
        0x200:'C6087EF8 CC00 9C00',
        0x1707C:'1AACB0F0 E6CB7300',
        0x5D4:'9A376420',0x5D8:'F6FAD8F7 F6FBDAF7 F6FCD4F7 F6FDD6F7 F6FED0F7 F6FFD2F7',
        0x61C:'E6F52D00 1BC5',0x672:'E6F52100 1BC5',
        0x688:'E6F0D606',0x6BA:'8A370120 0D06 E137 F7F77CF8 D180 0AB9C0C0',
        0x74E:'F2F5C4F7 F2F6C6F7 F035 F046 22F5F4F7 32F6F6F7 F6F5ECF7 F6F6EEF7 F6F3F4F7 F6F4F6F7 F2F3F4F7 F2F4F6F7 22F3F8F7 32F4FAF7 F6F3E4F7 F6F4E6F7 F6F3C0F7 F6F4C2F7',
        0x8EC:'F2F5C4F7 F2F6C6F7 F035 F046 22F5F8F7 32F6FAF7 F6F5F0F7 F6F6F2F7 F6F3F8F7 F6F4FAF7 F2F3F8F7 F2F4FAF7 22F3F4F7 32F4F6F7 F6F3E0F7 F6F4E2F7 F6F3C0F7 F6F4C2F7',
        0x50:'FA00BC36 FA006C35',
        0x180BC:'8035 C435 1636 D036 1437 6637',
    }
    ring=[(0x6D6,0x7D4,0x7E2),(0x7E2,0x866,0x874),(0x874,0x972,0x980),
          (0x980,0x9F4,0x9FC),(0x9FC,0xA70,0xA78),(0xA78,0xBFC,0x6D6)]
    for entry,pc,target in ring:common[pc]=('E6F0'+target.to_bytes(2,'little').hex())
    for name,b in images.items():
        assert sha(b)==manifest[name]['sha256']
        for pc,h in common.items():
            raw=bytes.fromhex(h);assert b[pc:pc+len(raw)]==raw,(name,hex(pc))
        assert b[0x200:0xC5A]==ref[0x200:0xC5A]
    # Dispatcher bodies intersect own FF holes: compare complete reference code only.
    reference_only={0x356C:'C608ECF8 0AAAF000 C2F076F8 06F0BC80 A800 9C00',
                    0x36BC:'C608ECF8 0AAA0F00 C2F177F8 06F1C280 A811 9C01'}
    for name in ('OK4326','AC4329'):
        for pc,h in reference_only.items():
            raw=bytes.fromhex(h);assert images[name][pc:pc+len(raw)]==raw,(name,hex(pc))
    # The short indices are bytes. No multiplication is performed by either dispatcher.
    tables=[]
    for ch,pc,p,selector in ((5,0x356C,0x180BC,'F876'),(4,0x36BC,0x180C2,'F877')):
        targets=[int.from_bytes(ref[p+i:p+i+2],'little') for i in (0,2,4)]
        tables.append({'channel':ch,'vector':f'0x{0x40+4*ch:04X}','dispatcher':f'0x{pc:05X}',
                       'logical_table':f'0x{p-0x10000:04X}','file_offset_if_DPP2_6':f'0x{p:05X}',
                       'defined_selector_values':[0,2,4],'selector':selector,
                       'targets':[f'0x{x:04X}' for x in targets],
                       'limits':'Normal decoded state values, not a claim that corrupted or indirect writes can never alter selector.'})
    assert tables[0]['targets']==['0x3580','0x35C4','0x3616']
    assert tables[1]['targets']==['0x36D0','0x3714','0x3766']
    # T_s0 and T_s2 are alternating major timestamps. Verify word SUB/SUBC including rollover.
    tests=0
    for period in (100,1250,9375,65535,65536,750000):
        for origin in (0,0xFFF0,0xFFFF0000,0xFFFFFFF0):
            prev2=(origin-period)&0xFFFFFFFF
            current0=origin&0xFFFFFFFF
            current2=(origin+period)&0xFFFFFFFF
            for now,old in ((current0,prev2),(current2,current0)):
                lo=(now&65535)-(old&65535);borrow=lo<0
                hi=((now>>16)-(old>>16)-borrow)&65535
                combined=(hi<<16)|(lo&65535)
                assert combined==period
                tests+=1
    clocks=[]
    for mhz in (4,8,12,16,20,24):
        tick=64/mhz
        clocks.append({'CPU_MHz_hypothesis':mhz,'T1_tick_us':tick,
                       'E0E8_highbyte_ms_if_raw_counts_are_T1':256*tick/1000,
                       'effective_intervals_per_crank_rev_if_D_is_unscaled_T1':mhz/8})
    result={'date':'2026-11-04','image_manifest':manifest,'common_raw_anchor_checks':len(common)*3,
            'reference_only_dispatcher_checks':len(reference_only)*2,
            'capture_window':{'range':'0x00200..0x00C59','sha256_all_three':sha(ref[0x200:0xC5A])},
            'startup_chain':['17D7E CALLS01:705E','1705E TRAP#0x60, vector0180','0180 JMPS00:0C4A',
                             '0C4A SCXT CP,F87E; R0=0208; RETI','return17060; configureCC15 capture both edges, timerT1, enableIE'],
            'conditional_CC25_enable':'Capture acquisition at0440..06D2 can setFD6E.2; 06BA testsit and06C6EXTR#1/06C8BFLDL ESFRF172 maskC0,dataC0 setsCC25IE/IR.',
            'capture_ring':[{'state':f'0x{a:04X}','next_state_write':f'0x{p:04X}','next_state':f'0x{b:04X}'} for a,p,b in ring],
            'ring_limits':'Advancement is conditional on valid capture/sync state. Error and reacquisition branches remain present.',
            'period_sources':{'state06D6':'F7F4=currenttimestamp; D=F7F4-F7F8(previousstate0874)',
                              'state0874':'F7F8=currenttimestamp; D=F7F8-F7F4(previousstate06D6)',
                              'startup':'D=45*(preexistingR12+R10) afteracquisition, distinct fromsteady directtimestampdifference'},
            'timestamp_subtraction_cases':tests,'compare_tables':tables,'clock_hypotheses':clocks,
            'nominal_interpretation':'16MHz/4us agrees with the approximate1.02ms perhighbyte diagnosticconvention; not an electrical clockmeasurement.',
            'angle_limits':['Six capture states are not proof of six equal-angle teeth.',
                            'Under nominal4us and the intendedRPM reciprocal, D is an intended180deg interval; absoluteedge-to-TDC offset is still absent.',
                            'The1/512 fraction applies to the2CB8 branch; other phase branches use different sourceperiods/factors.',
                            'Two adjacent3word compare dispatch tables replace the erroneous fourwordCC5 grouping.'],
            'inputs_unchanged':True,'modified_bin_written':False,'hardware_access':False}
    for name,info in manifest.items():assert sha((ROOT/info['path']).read_bytes())==info['sha256']
    (OUT/'capture_state_chain.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('common_raw_anchor_checks','reference_only_dispatcher_checks','timestamp_subtraction_cases','inputs_unchanged')}))
if __name__=='__main__':main()
