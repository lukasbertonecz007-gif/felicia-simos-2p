"""Verify the speed hypothesis, selector, closed throttle and measuring groups offline."""
from hashlib import sha1, sha256
import json
import struct

from verify_lookup_coverage_2026_12_15 import OWN, REF, inputs, word, fmt, DISASSEMBLY, parse_disassembly
from verify_open_paths_4326_2026_12_15 import decode_target, curve, REVIEWED
from verify_knock_storage_2026_12_15 import check, EEPROM
from verify_forum_4326_2026_12_15 import expect
from verify_vag4091_simos_2026_12_16 import verify_signals, groups_from_rom
from simos_4091_decode import PROFILE, decode


KAT_BLOB="6a2df349150e6f62c75ca7a7089e69ce8de81fe9"
KAT_COMMIT="ebed2970f58753216d0f520904b390892c2fd820"
SPANS=(
    (0x466E,0x4684),(0x4A5C,0x4AC4),(0x51AC,0x51CE),(0x75CA,0x7662),
    (0x8DD0,0x8DE4),(0x8F5C,0x8F9C),(0x92A6,0x92BA),(0x9382,0x93D6),
    (0x9438,0x946E),(0x9640,0x965C),(0x98BC,0x996E),(0x9D80,0x9DE2),
    (0x9ED8,0x9F2C),(0xA064,0xA0A8),(0xA176,0xA1A0),(0xA1E4,0xA1EA),
    (0xC782,0xC7B6),(0xCAB8,0xCAC6),(0xCAE6,0xCAEA),(0xCB60,0xCB8A),
    (0xDBEC,0xDC2C),(0xDE68,0xDE90),(0x151B4,0x151E2),(0x1529A,0x152C2),
    (0x156FC,0x157F2),(0x16996,0x16A50),(0x16CE8,0x16D08),(0x16FFE,0x1700E),
    (0x17848,0x17882),(0x178D6,0x1792A),(0x185C4,0x185F5),(0x18660,0x18665),
    (0x19A2C,0x19B2C),(0x19C20,0x19C50),(0x1C010,0x1C01E),(0x1C0CA,0x1C0DE),
    (0x1C214,0x1C22E),(0x05F0,0x0688),(0x0746,0x074E),(0x08E4,0x08EC),
)


def far(rom, p):
    return int.from_bytes(rom[p:p+4],"little")


def speed_and_consumption(rom, rows, profile):
    # Keep only verified instruction boundaries in the motor code regions.
    code = {p:b for p,b in rows.items() if b==rom[p:p+len(b)]}
    uses={}
    for addr in [0xE251,0xF674,0xF690,0xE28C,0xE2CE]:
        uses[f"{addr:04X}"]=[fmt(p) for p,b in code.items() if b[2:]==addr.to_bytes(2,"little")]
    assert uses["F674"]==["08DE0","16998"] and uses["F690"]==["08DC6","169D8"]
    assert uses["E28C"]==["04A8E","04AB6","19B20"] and uses["E2CE"]==["1598E"]
    assert uses["E251"]==["051AC","09438","09D80","0A176","169BA","169C0","169C8","169E4","169FE","19B18","19CF8"]
    assert not [(p,d) for p,b in code.items() if (d:=decode_target(p,b)) is not None
                and 0x16998<=d<0x169DE and not 0x16998<=p<0x169DE]
    assert rom.find(bytes.fromhex("9869"))==-1 and far(rom,0x18626)==far(rom,0x186FA)==0x169E2
    expect(rom,0x16996,"DB00 F2F474F6")
    expect(rom,0x8DE0,"F68E74F6")
    expect(rom,0xCAE6,"DA00AC51")
    expect(rom,0x51AC,"F3F851E2 43F81701 9D0B")
    expect(rom,0x9438,"F3F851E2 4980 FD0F F2FC86E0 C2FD4F01 5C8D")
    expect(rom,0x9D94,"F2F42A02 F6F4E2F6")
    expect(rom,0xA1E4,"6E17 5F17 DB00")
    expect(rom,0xA176,"F3F851E2 4980 FD11 F3FA4EE2 2D0E F2F4D0E0 42F46602 9D09 8A0C07F0")
    assert rom[0x10117]==15 and not rom[0x1014F] and word(rom,0x10266)==800
    assert word(rom,0x1022A)==300 and far(rom,0x185C4+4*((0xF6E2-0xF6DE)//2))==0xA1E4
    assert rom[0x10D24:0x10D29]==b"\x12"*5 and rom[0x10E45:0x10E4C]==bytes(7)
    for base in (0x10F14,0x10F38):
        assert all(len(set(rom[p:p+6]))==1 for p in range(base,base+36,6))
    lists={}
    for a in (0x102B0,0x10328,0x10404,0x1047C,0x104F4,0x1056C):
        n=word(rom,a)
        assert n<=59
        src=struct.unpack_from(f"<{n}H",rom,a+2)
        assert not {0xF674,0xF690,0xE2CE}.intersection(src)
        lists[fmt(a)]={"size":n,"E251_source":0xE251 in src}
    expect(rom,0x16D28,"98DC 0D07 98EC F02E F0F2 66FFFF3F C9FE")
    # F72A is indexed as timer number 9, unlike the fourth field of group 013.
    expect(rom,0x466E,"8A090950 8A0B07F0 F2F4E6E0 E005 04F418E1 14F51AE1")
    expect(rom,0x4A80,"F2FC18E1 F2FD6C02 DA01CAC0 7C84 F7F88CE2 F68E18E1 F68E1AE1 E6F41E00 F6F42AF7")
    expect(rom,0x4AB6,"F78E8CE2")
    expect(rom,0x1C0CA,"1BCD E6FD0010 7BDD 5D02 F2071EFF F2F40EFE DB00")
    expect(rom,0x178E0,"E7FAC800")
    expect(rom,0x1790C,"D44A3C86 D45A3E86 DA01EC7F")
    idx=(0xF72A-0xF718)//2
    assert idx==9 and idx<rom[0x18664] and far(rom,0x1863C+4*idx)==0x4A5C
    gain=word(rom,0x1026C)
    domain={min(65535,(v*gain)//4096)>>8 for v in range(65536)}
    assert gain==0 and domain=={0}
    assert decode(profile,13,bytes(4))["fields"][3]["display_model"]=="0.0"
    return {"direct_uses":uses,"copy_lists":lists,"013_4_timer_index":idx,
            "013_4_possible_bytes":sorted(domain),"013_4_1026C":gain}


def throttle(rom):
    expect(rom,0x16FFE,"E6FD80FF E6FE7F00 DA01D0C1 F7F84FE2")
    expect(rom,0x1C1D0,"40CE BD02 F04E DB00 40CD DD02 F04D DB00 F04C DB00")
    # Follow the taken jump to CB60 and the three straight-line instructions to CB68.
    assert decode_target(0xCAC2,rom[0xCAC2:0xCAC6])==0xCB60
    expect(rom,0xCAC2,"8A1A4D00")
    expect(rom,0xCB60,"AE0B F68E20F7 1E19 F3F875E2 43F879E2 9D0C 7F19 F3FA79E2 23FA75E2 F7FA7FE2 43FAB900 FD39")
    assert decode_target(0xCB84,rom[0xCB84:0xCB86])==0xCBF8
    expect(rom,0xCB86,"8F19")
    expect(rom,0x75CA,"8A1A0200 EA00FA7A F2F402E0 42F4D4E0 9D14")
    expect(rom,0x7604,"F2FC18E0 C2FD58E2 5C8D DA0110C0 F6F41CE0")
    expect(rom,0xC782,"F3F858E2 43F85CE2 8D05 C084 5C84 F6F418E0 0D0C")
    expect(rom,0xC796,"F2FC18E0 C2FD58E2 5C8D C2FE8E01 5C8E DA0114C2 F6F418E0 F3F858E2 F7F85CE2")
    expect(rom,0x1C214,"20DC 8D05 1BED 02FC0CFE F04C 0D05 81D0 1BED 22FC0CFE F04C DB00")
    expect(rom,0x7630,"F3FA1DE0 43FA8F01 FD14 E6FCA80F DA01A8C3 43F819E0 9D0D")
    expect(rom,0x152A6,"E6FC9C07 C2FD19E0 DA0154C3 E6FC6C1E DA012CC4")
    assert rom[0x100B9]==4 and rom[0x1018E]==32 and rom[0x1018F]==255
    assert rom[0x10112]==117 and rom[0x100E2]==1
    flags=sum(old-new>rom[0x100B9] for old in range(256) for new in range(256))
    assert flags==31626
    # On a falling sample the helper takes a truncated 1/8 step, in Q8.
    gain=rom[0x1018E]<<8
    for magnitude in range(65536):
        assert magnitude*gain>>16 == magnitude//8
    table=[curve(rom,0x10762,0x10FA8,x) for x in range(256)]
    assert set(table)=={255}
    limit=min(table)
    for v in range(65536):
        assert v>>8<=rom[0x1018F] and v>>8<=limit
    state=180<<8
    samples=[]
    prev=180
    for now in [100,100,100]:
        goal=now<<8
        state=goal if now>=prev else state+(-1 if state>goal else 1)*(abs(goal-state)*gain>>16)
        samples.append([now,state>>8,max(0,state-goal)>>8])
        prev=now
    assert samples==[[100,170,70],[100,100,0],[100,100,0]]
    return {"declining_pairs_above_threshold":flags,"pressure_example_E258_E019_E01D":samples,
            "10FA8_gate_passes":0,"table_min":min(table)}


def idle(rom):
    expect(rom,0x8E6C,"DA00ECDB")
    expect(rom,0xDBEC,"E6FC44E6 E08D DA006ADF 42F44CE6 3D11 F3F84901 4981 2D0D")
    expect(rom,0xDC04,"F2F446E6 F6F4ACE0 F2F548E6 F6F5AEE0 F2F24AE6 F6F2B0E0")
    expect(rom,0xDE68,"F2F4ACE0 F6F446E6 F2F5AEE0 F6F548E6 F2F2B0E0 F6F24AE6")
    expect(rom,0x19C28,"F2F4ACE0 56F40080 7C84 F7F87BE6 F2F4AEE0 56F40080 7C84 F7F87CE6")
    expect(rom,0x9382,"9A0C0CF0 8A0C0560 F2F4ACE0 F6F4A6E0 0D09 F2F4AEE0 F6F4A6E0 0D04 F2F4ACE0 F6F4A6E0")
    expect(rom,0x92A6,"F2FC80E0 F2FDB0E0 DA0146BF")
    expect(rom,0x9ED8,"8A0C1CB0 8A0C0D60")
    expect(rom,0x9EE0,"F2FCACE0 F2FDDC03 F2FEFC03")
    expect(rom,0x9EFA,"F2FCAEE0 F2FDDC03 F2FEFC03")
    expect(rom,0x9F14,"F2FCB0E0 F2FDDE03 F2FEFA03")
    expect(rom,0x9930,"4098 DD02 F098 0D03 4097 BD01 F097")
    assert not rom[0x10149] and not rom[0x1004D]&1
    assert word(rom,0x103FC)==5243 and word(rom,0x103FA)==2621
    outcomes=[]
    for selector,ac in [(0,0),(0,1),(1,0),(1,1)]:
        mask=(selector<<6)|(ac<<4)
        pc={0:0x8F7A,16:0x8F86,64:0x8F80,80:0x8F8C}[mask]
        rp={0:0xA082,16:0xA096,64:0xA08C,80:0xA0A0}[mask]
        req=word(rom,pc+2)
        rpm=word(rom,rp+2)
        i=[word(rom,0x1571A+n*16) for n in range(4)].index(req)
        j=[word(rom,0x15766+n*12) for n in range(4)].index(rpm)
        command=0x10000+word(rom,0x1570E+16*i)
        speed=0x10000+word(rom,0x1575E+12*j)
        outcomes.append([selector,ac,fmt(command),fmt(speed),word(rom,speed+10)])
    assert [r[2] for r in outcomes]==["11514","118F6","11488","118F0"]
    assert [r[3] for r in outcomes]==["11E24","11E30","11B36","11B2A"]
    return outcomes


def records(profile):
    result={}
    for name,p in EEPROM.items():
        with p.open("rb") as f:
            f.seek(0xE644-0xE584)
            data=f.read(10)
        assert len(data)==10 and check(data[:8])==word(data,8)
        a,b,c=struct.unpack_from("<3h",data,2)
        x,y=((v^0x8000)>>8 & 255 for v in (a,b))
        pair=[f["display_model"] for f in decode(profile,7,bytes([0,x,y,0]))["fields"][1:3]]
        assert pair==["1.08","1.00"] and (a,b,c)==(5243,0,2621 if name=="AC4329" else 0)
        result[name]={"sha256_C0_C9":sha256(data).hexdigest(),"sum":f"{check(data[:8]):04X}",
                      "E0AC_E0AE_E0B0":[a,b,c],"007_2_3_model":pair}
    return result


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    images,inv=inputs()
    ref=images[REF]
    assert sha1(b"blob 131072\0"+ref).hexdigest()==KAT_BLOB
    profile=json.loads(PROFILE.read_text(encoding="utf-8"))
    rows={r["offset"]:r["raw"] for r in parse_disassembly(DISASSEMBLY)
          if r["offset"]<0x10000 or 0x15000<=r["offset"]<0x18000 or r["offset"]>=0x18800}
    result={"images":inv["sha256"],"KAT_commit":KAT_COMMIT,"OK4326_git_blob":KAT_BLOB,
            "common_ranges_end_exclusive":{},"tests":{},"idle_records":records(profile)}
    for a,b in SPANS:
        assert all(rom[a:b]==ref[a:b] for rom in images.values()),fmt(a)
        result["common_ranges_end_exclusive"][f"{fmt(a)}-{fmt(b)}"]=sha256(ref[a:b]).hexdigest()
    for label,rom in images.items():
        assert groups_from_rom(rom)==profile["groups"]
        verify_signals(rom)
        result["tests"][label]={"speed":speed_and_consumption(rom,rows,profile),
                               "throttle":throttle(rom),"idle_alt":idle(rom)}
    result["remaining"]=[r["offset"] for r in inv["inventory"] if r["status"]!="plně ověřeno"]
    assert set(result["remaining"])==set(REVIEWED)
    out=PROFILE.parent/"rychlost_a_volnobeh.json"
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(len(SPANS),"blocks",len(images),"ROMs",inv["counts"],result["tests"][OWN]["idle_alt"])


if __name__=="__main__":
    main()
