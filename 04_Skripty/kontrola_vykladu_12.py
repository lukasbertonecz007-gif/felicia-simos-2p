"""Recheck the twelve open items. Run --check to read the saved artifacts only."""
from argparse import ArgumentParser
from itertools import product
import json

from overit_adaptace_7016 import OUT, LABELS, sources, export, inv, word, hashof
from virtual_4326 import C167, Helper
from verify_g28_pairs_136m import advance_pointer

if not __debug__:
    raise RuntimeError("Run without -O")

OPEN = set("111BA 10D24 10D29 10D31 10D71 125DA 10FA8 11406 11514 11488 118F0 10E76".split())
SPANS = ((0x3826,0x382A),(0x2656,0x2666),(0x2CC0,0x2D1A),(0x2D50,0x2DAA),
         (0xACF6,0xAD20),(0xAD20,0xAD4A),(0x19A44,0x19A70),(0x16998,0x16A50),(0x1C11A,0x1C132),
         (0xA176,0xA1A0),(0x1593A,0x15992),(0x96F4,0x9748),(0x185D8,0x185DC),
         (0x151B4,0x151E2),(0x15660,0x15684),(0x8932,0x8952),(0x8C26,0x8CB0),
         (0x48B8,0x48FA),(0x49CA,0x4A40),(0x45F0,0x4608),(0x1BF16,0x1BF26),
         (0x7622,0x7662),(0x7712,0x7716),(0x7764,0x7766),(0x86B6,0x8724),
         (0x156FC,0x157D2),(0x8F1E,0x8F9C),(0x5E24,0x5E3A),(0x6032,0x6052),
         (0xD6DA,0xD6E0),(0x1C264,0x1C564))


def verify_inventory(own,roms):
    rows = json.loads((inv.OUTPUT/"inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]
    assert len(rows)==184 and {r["offset"] for r in rows if r["status"]=="částečně podloženo"}==OPEN
    phrase="16A18 při E002>0, E251>0 a FD18.15=0."
    for path in (inv.REVIEW, inv.OUTPUT/"inventar_kalibraci.json",
                 inv.OUTPUT/"inventar_kalibraci.csv", inv.ROOT/"docs/prehled-map.html"):
        assert path.read_text(encoding="utf-8-sig").count(phrase)==1
    ref=roms[0]
    audit={}
    for a,b in SPANS:
        assert all(r[a:b]==ref[a:b] for r in roms)
        gaps=[i for i in range(a,b) if ref[i]!=own[i]]
        assert all(own[i]==255 for i in gaps)
        audit[f"{a:05X}-{b-1:05X}"]=[f"{i:05X}" for i in gaps]
    data={}
    for r in rows:
        tag=r["offset"]
        if tag not in OPEN|set("10E45 10F14 10F38 113BA 125AA 125BA 125CA 11568 1156C 11570 118F6 1151A 1148E 10E70".split()):
            continue
        a,b = int(tag,16),int(r["byte_span_exclusive"],16)
        assert own[a:b]==ref[a:b]
        for axis in r["axis_readback"]:
            p=int(axis["offset"],16)
            raw=bytes.fromhex(axis["raw_by_image"]["OK4326"])
            assert all(blob[p:p+len(raw)]==raw for blob in (own,*roms))
        def values(blob):
            return list(blob[a:b]) if r["encoding"]=="u8" else [word(blob,i) for i in range(a,b,2)]
        data[tag]=dict(axes=[x["reference_nodes"] for x in r["axis_readback"]],
                       reference=values(ref),different={k:values(blob) for k,blob in zip(LABELS,roms)
                                                        if blob[a:b]!=ref[a:b]})
    assert {t for t in OPEN if data[t]["different"]}=={"10D31"}
    return dict(sha256={k:hashof(b) for k,b in zip(("own",*LABELS),(own,*roms))},
                different_bytes_in_own=audit,tables=data)


def timer_trace(rom, check):
    # Do NOT use compare(a,D) to supply R6. Read the actual byte written by
    # CPLB at AD16. Verify both logical stages of the inversion separately.
    assert rom[0xAD40:0xAD4A].hex()=="b180f7f873f8f7f8a7f6"
    assert rom[0x3826:0x382A].hex()=="e6f272f8"
    assert rom[0x2656:0x2666].hex()=="082146f276f83d02e6f272f8a982c086"
    for p in (0x2CE0,0x2D70):
        assert rom[p:p+8].hex()=="e6f5ff0020561b54"
    assert rom[0x111BA+15]==min(rom[0x111BA:0x112BA])==104
    assert rom[0x111BA+240]==max(rom[0x111BA:0x112BA])==239
    rows=[["povel_před_CPLB","F873_R6","255_minus_R6","D_nebo_P","větev","rozdíl_před_u16",
           "F76E_u16","alternativa_255_minus_povel_u16","shoda_alternativy"]]
    mismatches={}
    for mode,d,entry,end,addr,coeff,base in [
            ("D",7500,0x2CC0,0x2D1A,0xF7C0,128,32768),
            ("D",1875,0x2CC0,0x2D1A,0xF7C0,128,32768),
            ("P",480,0x2D50,0x2DAA,0xF7E8,502,57344),
            ("P",2000,0x2D50,0x2DAA,0xF7E8,502,57344)]:
        def expression(v):
            return (d*base+32768)//65536-(v*d*coeff+32768)//65536
        different=0
        for a in range(256):
            c=C167(rom)
            c.r[0]=0xED00
            c.memory.update({0xE2C5:a,0xE2EA:128,c.r[0]+2:0})
            c.block(0xAD20,0xAD4A)
            # First R6 load after initialization increments R2 to F873.
            c.block(0x3826,0x382A)
            assert advance_pointer(c,0x2656)==1
            assert c.r[2]==0xF873 and c.r[6]==255-a==c.memory[0xF6A7]
            c.put(addr,d)
            c.r[8]=0
            c.block(entry,end)
            real=c.get(0xF76E)
            assert real==expression(a)&65535
            alt=expression(255-a)&65535
            different+=int(alt!=real)
            rows.append([a,c.r[6],255-c.r[6],d,mode,expression(a),real,alt,int(alt==real)])
        mismatches[mode+str(d)]=different
    export(OUT/"kontrola_F76E.csv",rows,check)
    return dict(cases=len(rows)-1,different_if_subtracting_complement=mismatches)


def ratio(rom):
    # JNB bytecode 9A QQ rr q0, bit words 0xFD00+2*QQ.
    p=0x169F0
    op,reg,rel,bit=rom[p:p+4]
    assert (op,0xFD00+reg*2,bit>>4,p+4+2*rel)==(0x9A,0xFD18,15,0x169FA)
    assert rom[0x16A08:0x16A0A]==bytes.fromhex("F1C8")
    assert rom[0x16998:0x169A0]==bytes.fromhex("F2F474F648438D10")
    assert word(rom,0x10262)==3900 and word(rom,0x10266)==800
    assert rom[0x10D24:0x10D29]==bytes([18])*5
    assert rom[0x106E3:0x106EB]==bytes([7])+bytes(7) and rom[0x10E45:0x10E4C]==bytes(7)
    for start in [0x10F14,0x10F38]:
        assert all(len(set(rom[j:j+6]))==1 for j in range(start,start+36,6))
    cases=[]
    for n,v,bit15 in product([0,3000],[0,60],[0,1]):
        c=C167(rom)
        c.put(0xFD18,bit15<<15)
        c.put(0xE002,n)
        c.memory[0xE251]=v
        c.memory[0xE3F7]=255
        take=bool(n and v and not bit15)
        if take:
            c.block(0x169E4,0x16A08)
            c.put_byte(12,c.byte(8))  # F1 C8 MOVB RL6,RL4
            assert c.byte(12)==min(255,n//v)
            c.block(0x16A0A,0x16A20)
            assert c.calls[-1]["bytes"]==["10E4B"]
        else:
            c.block(0x169E4,0x16A20)
        assert (0x16A18 in c.trace)==take and (0x169F4 in c.trace)!=take
        assert c.memory[0xE3F7]==0
        cases.append(dict(rpm=n,E251=v,FD18_15=bit15,lookup=take,E3F7=0))
    return cases


def remaining(rom):
    assert rom[0x151BC:0x151DA].hex()=="f3f84ee243f8dc009d09f3fae80143fa4fe2bd049a1a02002f0d0d012e0d"
    assert rom[0x100DC]==47 and rom[0x101E8]==128
    assert rom[0x1018F]==255 and rom[0x10112]==117 and rom[0x10FA8:0x10FAE]==bytes([255])*6
    assert rom[0x7712:0x7716].hex()=="8a0d2730" and rom[0x7764:0x7766].hex()=="5f21"
    assert rom[0x113BA:0x113C2]==bytes([128])*8
    assert rom[0x185D8:0x185DC].hex()=="f4960000" and rom[0x96F4:0x96F8].hex()=="0f18db00"
    assert rom[0x1004D]==128 and rom[0xD6DA:0xD6E0].hex()=="e00cda003260"
    assert rom[0x6040:0x6044].hex()=="fe0cdb00"
    assert rom[0x48C8:0x48D4].hex()=="9a0d1720e6fcda25da013ec5"
    assert rom[0x49CA:0x49E4].hex()=="9a0d0d20e6fcda25da013ec5f0d4f2fc08e1da0116bff6f40ce1"
    assert [word(rom,p) for p in range(0x125DA,0x125EA,2)]==[234,215,198,112,61,14,5,0]
    cross=[]
    for temp in range(256):
        helper=Helper(rom)
        helper.run(0x1C4BA,0x713,temp)
        siblings=[helper.run(0x1C53E,addr) for addr in [0x25AA,0x25BA,0x25CA]]
        v=helper.run(0x1C53E,0x25DA)
        if temp<91:
            assert v<min(siblings)
        elif temp<211:
            assert v>max(siblings)
            cross.append(temp)
        else:
            assert siblings==[0]*3 and v==0
    assert cross==list(range(91,211))
    for v in range(256):
        # Test both sides of the RPM cutoff. With FD22.4 clear, the code
        # completely skips the assignment and a previous state can survive.
        for rpm in (0,46,47,255):
            c=C167(rom)
            c.memory.update({0xE24E:rpm,0xE24F:v})
            c.put(0xFD34,1)
            c.put(0xFD1A,4)
            c.block(0x151BC,0x151DA)
            assert 0x151D4 not in c.trace and c.get(0xFD1A)==0
        c=C167(rom)
        c.memory.update({0xE253:180,0xE01D:v,0xE019:255})
        c.put(0xFD32,256)
        c.block(0x7622,0x7662)
        assert 0x7638 in c.trace and 0x763A not in c.trace
        c.memory.update({0xE253:v,0xE254:v,0xE24E:v,0xE2C4:v})
        c.block(0x1597A,0x15992)
        assert c.memory[0xE2CE] == (0 if v<104 else 70 if v<132 else 160 if v<172 else 211)
        c.block(0x15660,0x15684)
        assert c.memory[0xE2CD]==63
        c.block(0x893A,0x8940)
        c.block(0x8C26,0x8CB0)
        assert c.memory[0xE2C5]==max(63,v-128)
        c.put(0xFD34,1)
        c.block(0x9712,0x9748)
        assert c.get(0xF6E8)==4*c.calls[-1]["value"] and c.calls[-1]["table"]=="10D31"
        c.put(0xFD30,1)
        c.put(0xF6E8,0)
        c.block(0x9712,0x9748)
        assert c.get(0xF6E8)==0
        for alt in (0,1):
            c.put(0xFD18,alt<<15)
            c.calls.clear()
            c.block(0x156FC,0x1575C if alt else 0x157D2)
            allowed = {"11514","11488","118F0","10E76"} if alt else set()
            assert {x["table"] for x in c.calls}&OPEN == allowed
            if alt:
                assert all(c.get(p)==0 for p in [0xE08C,0xE08E,0xE092,0xE0A0])
    assert not any(x>rom[0x1018F] and y>255 for x,y in product(range(256),repeat=2))
    entries={}
    for rpm in (2800,2885,2886,3400,4000,5856):
        c=C167(rom)
        c.put(0xE002,rpm)
        c.put(0xFD42,32)
        c.r[6]=180
        c.block(0x86B6,0x8724)
        assert c.calls[-1]["table"]=="11406"
        entries[rpm]=c.r[6]-180+128
    assert list(entries.values())==[14,14,13,7,0,0]
    return dict(values_11406=entries, higher_125DA_E253_inclusive=[min(cross),max(cross)],
                E2C5_when_E2C4_239=111,passing_151D4=0,
                reachable_763A_from_7622=0,alt_loader_temperatures=256)


def main():
    parser=ArgumentParser()
    parser.add_argument("--check",action="store_true")
    check=parser.parse_args().check
    own,roms=sources()
    result=verify_inventory(own,roms)
    result["timer"]=timer_trace(roms[0],check)
    result["ratio"]=ratio(roms[0])
    result["branches"]={name:remaining(r) for name,r in zip(LABELS,roms)}
    export(OUT/"kontrola_12.json",result,check)
    assert sources()==(own,roms)
    print("OK",result["timer"])


if __name__=="__main__":
    main()
