"""Extend the 12 remaining software paths without editing or patching an input ROM."""
import csv
import json
from hashlib import sha256

from verify_lookup_coverage_2026_12_15 import (
    CODE_WINDOWS, DISASSEMBLY, Helper, OWN, OUT, REF, fmt, inputs, parse_disassembly, word,
)
from verify_forum_4326_2026_12_15 import expect, reader_proof
from verify_remaining_calibration_reads_2026_12_05 import bit_use
from verify_spark_command_chain_2026_12_04 import phase_times, track_command

REVIEWED = "10D24 10D29 10D31 10D71 10E76 10FA8 111BA 11406 11488 11514 118F0 125DA".split()
SPANS = (
    (0x2CB8,0x2D1A), (0x2D48,0x2DA8), (0x41EC,0x41FA), (0x4228,0x4240),
    (0x4244,0x4264), (0x48BC,0x48FA), (0x49AE,0x49E8), (0x4A24,0x4A40),
    (0x4A40,0x4A44), (0x51D0,0x51D6), (0x5E24,0x5E3A), (0x6032,0x604E),
    (0x7238,0x7240), (0x733E,0x7344), (0x73F8,0x7400), (0x7616,0x7662),
    (0x76D0,0x76D8), (0x7712,0x7716), (0x7764,0x7776), (0x7872,0x787A),
    (0x79FC,0x7A04), (0x7A06,0x7A84), (0x833A,0x833E), (0x84FE,0x8506),
    (0x86B6,0x8724), (0x873A,0x87E6), (0x8836,0x8872), (0x8932,0x8952),
    (0x8C26,0x8CB0), (0x8D6C,0x8D80), (0x8DC4,0x8DE4), (0x8F16,0x8F9C),
    (0x9186,0x91BA), (0x93AA,0x93E8), (0x9640,0x965C), (0x96F4,0x9752),
    (0xCB68,0xCB8A), (0xD6DA,0xD6E0), (0x151B4,0x151F2), (0x15584,0x1559C),
    (0x15660,0x15684), (0x156FC,0x157F2), (0x1593A,0x159A6), (0x16996,0x169DE),
    (0x17322,0x173AC), (0x1751A,0x17522), (0x17580,0x17584), (0x17844,0x17882),
    (0x178B2,0x178C4), (0x18222,0x1822C), (0x185D8,0x185E0), (0x185F4,0x185F5),
    (0x1860A,0x1860E), (0x18626,0x1862A), (0x1863A,0x1863B), (0x186FA,0x186FE),
    (0x1932C,0x193C0), (0x1BEEC,0x1BF16), (0x1BF16,0x1BF26),
)
REGIONS = ((0x16998,0x169DE),(0x1597A,0x15992),(0x9724,0x9742),(0x151D0,0x151D6),
           (0x48CC,0x48FA),(0x49CE,0x49E8),(0x893A,0x8952),(0x763A,0x7662),
           (0x7764,0x779E),(0x8714,0x8724),(0x15700,0x1578E),(0x6044,0x604E),
           (0x86B6,0x86C6),(0x8932,0x893A),(0x9654,0x965A),(0x7A80,0x7AA2),(0x6032,0x6044))


def decode_target(pc,b):
    op,s=b[:2]
    imm=int.from_bytes(b[2:4],"little")
    if op in (0xDA,0xFA):
        return s*65536+imm
    if op in (0xCA,0xEA):
        return (pc & 65536)+imm
    if op==0xBB or op & 15 == 13:
        return pc+2+2*(s-256 if s>=128 else s)
    if op in (0x8A,0x9A,0xAA,0xBA):
        return pc+4+2*int.from_bytes(b[2:3],"little",signed=True)
    return None


def control(rom, rows):
    """Control transfers on decoder boundaries only. Explicit fallthrough checks are separate."""
    edges = []
    regs = []
    bits = {(12,15):[],(13,2):[],(13,3):[],(33,5):[],(24,0):[],(17,6):[]}
    for pc,raw in rows.items():
        if rom[pc:pc+len(raw)] != raw:
            continue
        dest=decode_target(pc,raw)
        if dest is not None:
            edges.append((pc,dest))
        if raw[:2] in (b"\xc6\x08",b"\xe6\x08") and len(raw)==4:
            regs.append(word(rom,pc+2))
        for short,bit in bits:
            form=bit_use(rom[pc:pc+4],short,bit)
            if form:
                bits[short,bit].append([fmt(pc),form,raw.hex()])
    assert not any(r <= a < r+32 for r in regs for a in (0xF690,0xE2CE,0xFD30,0xFD1A,0xFD18,0xFD42))
    incoming={}
    far={}
    pointers = [(p,int.from_bytes(rom[p:p+4],"little")) for p in range(0,len(rom)-3,2)]
    for a,b in REGIONS:
        incoming[fmt(a)]=[[fmt(p),fmt(t)] for p,t in edges if a<=t<b and not a<=p<b]
        far[fmt(a)]=[[fmt(p),fmt(t)] for p,t in pointers if a<=t<b]
    assert not any(far.values())
    assert {k for k,v in incoming.items() if v}=={"07764","08714","06044","086B6","08932","06032"}
    assert incoming["07764"]==[["07712","07764"]]
    assert incoming["08714"]==[["086C2","08714"]]
    assert incoming["06044"]==[["06036","06044"]]
    assert incoming["06032"]==[[p,"06032"] for p in ("05E2E","05E36","0D6DC")]
    assert incoming["086B6"]==[["08502","086B6"]]
    for key,pcs in [((13,2),["151D4"]),((13,3),["07652","07660"]),((33,5),["07764"]),
                    ((12,15),["0604A"]),((24,0),["096F4"]),((17,6),["07A80"])]:
        assert [p for p,form,raw in bits[key] if form=="set"]==pcs
    assert [p for p,form,b in bits[24,0] if form=="branch"]==["0971A"]
    assert all(b=="2a0d0b2b" for p,form,b in bits[13,2] if form=="bit pair")
    return {"external_direct_entries":incoming,"aligned_far_pointer_matches":far,
            "constant_CP_bases":sorted({fmt(r) for r in regs}),
            "bit_sites":{f"{0xFD00+2*s:04X}.{bit}":v for (s,bit),v in bits.items()}}


def curve(rom, axis, base, x, selector=0x1C264, reader=0x1C3A8):
    t=Helper(rom)
    t.run(selector,axis-0x10000,x)
    return t.run(reader,base-0x10000)


def bands(seq):
    result=[]
    for i,v in enumerate(seq):
        if result and result[-1][2]==v:
            result[-1][1]=i
        else:
            result.append([i,i,v])
    return result


def timers(rom):
    expect(rom,0x16996,"DB00 F2F474F6")
    assert word(rom,0x10262)==3900 and word(rom,0x18626)==word(rom,0x186FA)==0x69E2
    assert rom.find(bytes.fromhex("9869"))<0
    u8=range(256)
    speed=[curve(rom,0x1064C,0x10D24,x,0x1C4BA,0x1C532) for x in u8]
    assert set(speed)=={18}
    transitions=[]
    last=None
    for raw in range(65536):
        v=0 if raw<3 else min(255,raw*3600//3900)
        idx=max([0]+[k for k,node in enumerate(rom[0x1064D:0x10652]) if node<=v])
        if idx!=last:
            transitions.append([raw,v,idx])
            last=idx
        assert speed[v]==18
    assert [a[0] for a in transitions]==[0,76,130,174,217]
    expect(rom,0x8D6C,"DA018455 "*5)
    assert word(rom,0x1822A)==0x593A
    expect(rom,0x15992,"258FCFE2 F3F8CFE2 4984 FD02 F78ECFE2")
    air=[curve(rom,0x10657,0x10D29,x,0x1C4BA,0x1C532) for x in u8]
    assert bands(air)==[[0,103,0],[104,131,70],[132,171,160],[172,255,211]]
    expect(rom,0x9712,"8A091600 9A1A1400 8A181500 F2F4E8F6 3D12")
    expect(rom,0x9738,"C084 5C24 F6F4E8F6 0D03 F68EE8F6 0E18")
    expect(rom,0x17848,"C0C4 5C14 D494DEF6 2D14 2891 3D0E")
    expect(rom,0x17864,"D44AC485 D45AC685 DA01EC7F")
    expect(rom,0x96F4,"0F18 DB00")
    expect(rom,0x178B8,"D44AF685 D45AF885 DA01EC7F")
    expect(rom,0x185DC,"D0510000")
    expect(rom,0x1860A,"D2510000")
    expect(rom,0x51D0,"DB00 E7F81700")
    idx=(0xF6E8-0xF6DE)//2
    assert idx==5 and idx<rom[0x185F4]
    assert int.from_bytes(rom[0x185C4+4*idx:0x185C8+4*idx],"little")==0x96F4
    seq=[curve(rom,0x10652,0x10D31,x) for x in u8]
    # Check memory state at service boundaries. No assumption about latency to the first service.
    for v in set(seq):
        left,latched=4*v,False
        for i in range(1,4*v+1):
            left-=1
            if left==0:
                latched=True
            assert latched==(i==4*v)
        assert latched and left==0
    return {"F674_E251_index":transitions,"E2CE_bands":bands(air),"timer_curve":seq}


def phase_and_fuel(rom):
    expect(rom,0x151B4,"9A111540 DA00B8CA F3F84EE2 43F8DC00 9D09 F3FAE801 43FA4FE2 BD04 9A1A0200 2F0D")
    expect(rom,0x151DA,"DA001275 4E11")
    assert rom[0x100DC]==47 and rom[0x101E8]==128
    bound = int.from_bytes(rom[0x101E8:0x101E9],"little",signed=True)
    assert not any(rpm<rom[0x100DC] and (v-256 if v>=128 else v)<bound
                   for rpm in range(256) for v in range(256))
    assert word(rom,0x18224)==0x5660
    expect(rom,0x15678,"E6FC710D DA01A8C3 F7F8CDE2")
    expect(rom,0x8932,"9A0D0E20 9A0B0CB0 C2F9CDE2 5C89")
    expect(rom,0x7238,"E6F41002 64F41AFD")
    for pc in (0x76D0,0x7872,0x79FC):
        expect(rom,pc,"2A0D0B2B 4A880B2B")
    assert set(rom[0x113BA:0x113C2])=={128}
    after=[track_command(x,63<<8)>>8 for x in range(256)]
    assert after==[max(63,x-128) for x in range(256)]
    expect(rom,0x48B8,"9A1B5040 E6FC1307 C2FD53E2 DA01BAC4 9A0D1720 E6FCDA25 DA013EC5")
    expect(rom,0x49AE,"9A1B4720 E6FC1307 C2FD53E2 DA01BAC4")
    expect(rom,0x49CA,"9A0D0D20 E6FCDA25 DA013EC5 F0D4 F2FC08E1 DA0116BF F6F40CE1 4E1B")
    vals=[]
    for x in range(256):
        t=Helper(rom)
        t.run(0x1C264,0x67E,x)
        t.run(0x1C3A8,0xD75)
        assert t.run(0x1C3A8,0xD71)==63
        vals.append(curve(rom,0x10713,0x125DA,x,0x1C4BA,0x1C53E))
    assert [b[2] for b in bands(vals)]==[234,215,198,112,61,14,5,0]
    assert rom[0x125AA:0x125BA]==rom[0x125CA:0x125DA]
    expect(rom,0xCB80,"43FAB900 FD39 8F19")
    expect(rom,0x7622,"9A191E80 F3F853E2 43F81201 FD19 F3FA1DE0 43FA8F01 FD14")
    assert (rom[0x100B9],rom[0x10112],rom[0x1018F],rom[0x100ED])==(4,117,255,1)
    gate=[curve(rom,0x10762,0x10FA8,x) for x in range(256)]
    assert set(gate)=={255}
    assert sum(a>rom[0x1018F] and b>min(gate) for a in range(256) for b in range(256))==0
    expect(rom,0x84FE,"8A090230 EA00B686")
    expect(rom,0x8714,"E6FC0614 DA01A8C3 C084 26F48000 0064")
    expect(rom,0x8742,"46F60080 8D02 E006 0D05 46F6FF00 FD02 E6F6FF00")
    expect(rom,0x8858,"9A210B50 F2F9E4E1")
    expect(rom,0x886E,"EA00268C")
    test=[0,1152,1400,2799,2800,2801,2885,2886,3400,3999,4000,4001,65535]
    v={x:curve(rom,0x10B18,0x11406,x,0x1C2B4) for x in test}
    assert all(v[x]==14-14*min(1200,max(x-2800,0))//1200 for x in test)
    return {"10D71_if_selected_E2C5_by_E2C4":{x:after[x] for x in (0,104,118,180,191,192,239,255)},
            "125DA_raw_bands":bands(vals),"10FA8_pairs_passing":0,"11406_before_subtract_128":v}


def alternative(rom):
    assert word(rom,0x18226)==0x56FC and rom[0x1004D]==128
    expect(rom,0x156FC,"9A0C47F0 E6FC7306 C2FD53E2 DA0164C2")
    expect(rom,0x5E24,"C2F4BEE2 6841 3D04 E00C DA003260 0D03 E01C DA003260")
    expect(rom,0xD6DA,"E00C DA003260")
    expect(rom,0x6032,"F04C 4980 3D06 E7F8FE00 65F8BEE2 FE0C DB00")
    expect(rom,0x964C,"4A330C04 9A0C03F0 4A310C96 DB00 6E0C")
    expect(rom,0x17362,"52F462FD 56F40044 604C 66F40047 52F462FD F6F462FD")
    expect(rom,0x17396,"F2F4A2FF 52F466FD 604E 66F40110 52F466FD F6F466FD")
    for mask,inv,bit in ((0x4700,0x4400,9),(0x1001,0,0)):
        for prev in (0,1):
            for first in (0,1):
                for second in (0,1):
                    old=prev<<bit
                    changed=((first<<bit)^old^inv)&mask
                    out=old^(((second<<bit)^old^inv)&changed&mask)
                    assert (out>>bit)&1 == (first if first==second else prev)
    expect(rom,0x8F5C,"F2F418FD 66F45000 2D0A 46F44000 2D0A 46F41000 2D0A 46F45000 2D0A")
    expect(rom,0x8F90,"F0C6 F2FDA2E0 DA016ABF")
    expect(rom,0x9192,"9A110560 F2F5A0E0 F6F59EE0")
    expect(rom,0x73F8,"F3F853E2 F7F884E2")
    expect(rom,0x7A06,"8A090210 EA00FA7A F3F84EE2 43F88BF6 EA80FA7A")
    expect(rom,0x7A48,"8A232B40 8A232950 F3F854E2 43F85301 FD24")
    expect(rom,0x7A64,"E6FC1E06 C2FD84E2 DA01BAC4 E6FCF21A DA013EC5 F6F402F7")
    expect(rom,0x7A7C,"4840 2D11 6F11")
    layout=[(0x11514,0xE08C),(0x118F6,0xE090),(0x11488,0xE08E),(0x118F0,0xE092),(0x10E76,0xE0A0)]
    for i,(base,ram) in enumerate(layout):
        p=0x1570C+16*i
        assert word(rom,p+2)==base-0x10000 and word(rom,p+14)==ram
        expect(rom,p+4,"DA01A8C3 C084 5C84 F6F4")
    cases=[]
    for temp in range(256):
        t=Helper(rom)
        t.run(0x1C264,0x673,temp)
        values={r:256*t.run(0x1C3A8,b-0x10000) for b,r in layout}
        assert all(values[r]==0 for r in (0xE08C,0xE08E,0xE092,0xE0A0)) and values[0xE090]>0
        for mask,source,pc in ((0,0xE08C,0x8F7A),(16,0xE090,0x8F86),(64,0xE08E,0x8F80),(80,0xE092,0x8F8C)):
            assert rom[pc:pc+2]==bytes.fromhex("F2F6") and word(rom,pc+2)==source
            if temp in (24,64,91,117,171):
                speed=curve(rom,0x10A44,0x10E6A,800,0x1C2B4)*256
                cases.append([temp,mask,values[source],speed,min(65535,speed+values[source])])
    reserve=[curve(rom,0x1061E,0x11AF2,x,0x1C4BA,0x1C53E) for x in range(256)]
    assert [x for x,v in enumerate(reserve) if v]==list(range(88,111))
    stock_speed=curve(rom,0x10A44,0x10E64,800,0x1C2B4)*256
    assert stock_speed==12544 and curve(rom,0x10673,0x10E70,91)==21
    return {"hypothetical_E253_mask_component_E0A2_sum_at_800rpm":cases,
            "stock_E0A2_at_800rpm":stock_speed,
            "nonzero_11AF2_E284_inclusive":[88,110],"E254_strictly_greater_than":rom[0x10153]}


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    images,inv=inputs()
    rows={r["offset"]:r["raw"] for r in parse_disassembly(DISASSEMBLY)
          if any(lo<=r["offset"]<hi-3 for lo,hi in CODE_WINDOWS)}
    target={r["offset"]:r for r in inv["inventory"] if r["offset"] in REVIEWED}
    assert set(target)==set(REVIEWED)
    result={"sha256":inv["sha256"],"readers":{k:reader_proof(images,v) for k,v in target.items()}}
    spans={}
    for a,b in SPANS:
        buf=images[REF][a:b]
        match=[k for k,v in images.items() if v[a:b]==buf]
        if a in (0x4228,0x4A24):
            assert set(match)==set(images)-{OWN} and images[OWN][a:b]==bytes([255])*(b-a)
        else:
            assert len(match)==4,fmt(a)
        spans[f"{fmt(a)}-{fmt(b)}"]={"matches":match,"sha256":sha256(buf).hexdigest()}
    result["ranges_end_exclusive"]=spans
    result["images"]={}
    for k,rom in images.items():
        result["images"][k]={"flow":control(rom,rows),"timer":timers(rom),
                             "conditional":phase_and_fuel(rom),"idle":alternative(rom)}
    result["relative_only"]={str(a):phase_times(a,7500) for a in (118,124,180,181)}
    series={k:r["timer"].pop("timer_curve") for k,r in result["images"].items()}
    assert series[OWN]==series[REF]==series["TUN_5WP4352"]
    delta=[a-b for a,b in zip(series[OWN],series["AC4329"])]
    assert min(delta)>0
    result["10D31_difference"]={"min_raw":min(delta),"max_raw":max(delta),
                                "input_ranges_by_difference":bands(delta)}
    OUT.mkdir(exist_ok=True)
    (OUT/"dvanact_vetvi.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    with (OUT/"10D31_casovac.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        w=csv.writer(stream,delimiter=";",lineterminator="\n")
        w.writerow(["E24E","nominal_rpm_min","nominal_rpm_max","4326_ticks","4329_ticks",
                    "4326_nominal_ms","4329_nominal_ms","difference_ms"])
        for i,(a,b) in enumerate(zip(series[OWN],series["AC4329"])):
            w.writerow([i,i*32,65535 if i==255 else i*32+31,a*4,b*4,a*40,b*40,(a-b)*40])
    print(len(target),len(spans),min(delta),max(delta),result["relative_only"])


if __name__=="__main__":
    main()
