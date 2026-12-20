"""Reconcile the two supplied lists with verified lookup calls and group descriptors.

The private forum HTML is not executed, redistributed or needed for a replay.
The address transcription and source digests below refer to the two original files.
"""
import csv
import json
from hashlib import sha256

from verify_lookup_coverage_2026_12_15 import Helper, OUT, OWN, REF, fmt, inputs, word

SOURCES = {"screenshot": "a8f5a0a1f46cf358520d4c62cf9dc61d0e61ce6ed0220a784428f9464df88cea",
           "ecuconnections_95112_html": "3761b10ca80029c6d55557dbae52a95f36bc1655f3aa563eead202d3e4e108a1"}
TIPS = [(0x1060C,8),(0x10792,16),(0x10FCE,8),(0x11072,8),(0x111BA,8),
        (0x11312,16),(0x1134A,8),(0x11448,16),(0x114D4,16),(0x117F2,16),
        (0x11880,8),(0x118C0,8),(0x11A88,16),(0x11EAC,16),(0x120AC,16),(0x121D8,16)]
AXIS_TIPS = [0x1833F,0x18359,0x1838A,0x183A4,0x183D0,0x184C6]
GROUPS = {8:(0x18332,0x1972E,0x19BF2), 9:(0x18352,0x1971A,0x19BC8),
          10:(0x18383,0x19706,0x19B9E), 12:(0x183C3,0x196E0,0x19B2C),
          15:(0x18401,0x196AA,0x19AC0), 16:(0x18410,0x19698,0x19A9C),
          18:(0x1842E,0x19674,0x19A2C), 99:(0x184A8,0x19616,0x1990C)}
SIGNALS = {(8,3):"E0A8", (9,1):"E0A8", (10,1):"E2AE", (10,4):"E2AD",
           (12,3):"E2AE", (99,3):"E2AE"}
UNITS = {0x11EAC:"Základ vstřiku",0x11448:"Tlakový člen násobitele dávky"}


def expect(rom, p, text):
    b = bytes.fromhex(text)
    assert rom[p:p+len(b)] == b, fmt(p)


def reader_proof(images, row):
    addr = int(row["offset"],16)
    seen = []
    for call in row["calls"].split(", "):
        pc = int(call,16)
        raw = images[REF][pc-4:pc+4]
        assert raw[:2] == b"\xe6\xfc" and word(raw,2)+0x10000 == addr
        assert raw[4:6] == b"\xda\x01"
        helper = word(raw,6)
        assert helper in (0xC3A8,0xC3C4,0xC3DE,0xC42C,0xC532,0xC53E,0xC54A)
        assert (helper in (0xC3C4,0xC42C,0xC53E)) == (row["encoding"]=="u16le")
        match = [k for k,img in images.items() if img[pc-4:pc+4] == raw]
        assert set(images)-set(match) <= {OWN}
        seen.append({"pc":call,"raw":raw.hex(),"present_in":match})
    return seen


def crosswalk(images, inventory):
    starts = {int(r["offset"],16):r for r in inventory}
    out = []
    for tip, width in TIPS:
        rows = [r for base,r in starts.items() if base <= tip < int(r["byte_span_exclusive"],16)]
        if rows:
            row, = rows
            start = int(row["offset"],16)
            kind = "začátek dat" if tip==start else "uvnitř dat"
        else:
            owners = [(r,a) for r in inventory for a in r["axis_readback"] if int(a["offset"],16) <= tip <
                      int(a["offset"],16)+len(bytes.fromhex(a["raw_by_image"][REF]))]
            (row,axis), = owners
            start = int(axis["offset"],16)
            kind = "hlavička osy" if tip==start else "uzel osy"
        out.append({"tip":fmt(tip),"statistical_bits":width,"classification":kind,"start":fmt(start),
                    "delta_bytes":tip-start,"table":row["offset"],"dimensions":row["dimensions"],
                    "encoding":row["encoding"],"axes":row["axes"],"calls":row["calls"],
                    "subject":UNITS.get(int(row["offset"],16),row["role"]),
                    "evidence":reader_proof(images,row)})
    assert [r["delta_bytes"] for r in out]==[0,2,0,0,0,8,8,0,0,2,16,16,0,0,0,0]
    assert sum(r["classification"]=="začátek dat" for r in out)==9
    for image in images.values():
        assert image[0x11870:0x118B0]==image[0x118B0:0x118F0]
        assert sum(a!=b for a,b in zip(image[0x11880:0x118C0],image[0x118C0:0x11900]))==16
        expect(image,0x17A9E,"E6000400 E6010500 E6020600")
        assert word(image,0x1099A)==word(image,0x10AF6)==16
        diff = [i for i in range(16) if word(image,0x1099C+2*i)!=word(image,0x10AF8+2*i)]
        assert diff==[10] and word(image,0x1099C+20)==3168 and word(image,0x10AF8+20)==3000
        expect(image,0x16F20,"F2F402E0 7C54 F7F84EE2")
        expect(image,0xAEC2,"F3F8DE00")
        expect(image,0xAF9C,"43F8DF00 FD04 F3FADF00 F7FA8EF6 F3F84EE2 43F88EF6")
        assert image[0x100DE:0x100E0] == bytes((125,205))
        expect(image,0x41D0,"E6FCAC1E DA012CC4 F6F4EEE0")
        expect(image,0x4DC6,"E6FC9A09 F2FD02E0 DA01B4C2 E6FCF207 C2FD6BE0 DA0154C3")
        expect(image,0x4DDE,"F2F906E1 E6FCD821 DA012CC4 F6F406E1")
    extra = {}
    for addr in [0x10E64,0x111A2,0x111AA,0x111B2]:
        r = starts[addr]
        if addr != 0x10E64:
            assert r["axes"]=="10814" and r["dimensions"]=="8"
        extra[fmt(addr)] = reader_proof(images,r)
    return out, extra


def target(rom, begin, end, value, reg):
    """Find CMPB reg,#n and the following relative or absolute equality branch."""
    for pc in range(begin,end,2):
        if rom[pc:pc+4] == bytes([0x47,0xF0+reg,value,0]):
            j=pc+4
        elif value < 8 and rom[pc:pc+2] == bytes([0x49,reg*16+value]):
            j=pc+2
        else:
            continue
        if rom[j] == 0x2D:
            return j+2+2*int.from_bytes(rom[j+1:j+2],"little",signed=True)
        if rom[j:j+2]==b"\xea\x20":
            return 0x10000+word(rom,j+2)
    raise ValueError((begin,value))


def headers(rom):
    expect(rom,0x19540,"F3F852E6 E4800400 F3FA0BE4 47FA9000 EA301A98")
    expect(rom,0x19848,"E178 F7F877E6 E7FAF400 F7FA79E6 F4600400")
    expect(rom,0x1A6F2,"0D07 998C F05D 08D1 B985 F04E 2981 F0E4 F04E 4980 3DF6 DB00")
    groups, matches = {}, {}
    for group,(base,header,data) in GROUPS.items():
        assert target(rom,0x19554,0x19600,group,8)==header
        assert target(rom,0x1985A,0x1990C,group,6)==data
        assert rom[header:header+2]==b"\xe6\xfc" and word(rom,header+2)+0x10000==base
        expect(rom,header+4,"E6FD77E6")
        n = rom[base]
        if n == 15:
            expect(rom,header+8,"E0FE DA01F2A6")
        else:
            expect(rom,header+8,f"E6FE{n:02X}00 DA01F2A6")
        expect(rom,base+1,"00 02")
        cursor=base+3
        fields=[]
        for field in range(1,5):
            code,scale,count = rom[cursor:cursor+3]
            raw = rom[cursor+3:cursor+3+count]
            fields.append({"type":f"{code:02X}","parameter":scale,"count":count,
                           "data":list(raw),"descriptor":fmt(cursor)})
            if code==0x93:
                assert scale==50 and count==17 and raw==bytes.fromhex("00 06 0D 13 19 1F 26 2C 32 38 3F 45 4B 51 58 5E 64")
                signal=SIGNALS[group,field]
                src=bytes.fromhex(signal)[::-1]
                # The selected field is filled from a specific RAM source in the F4 path.
                hit = next(p for p in range(data,data+48,2) if rom[p:p+1] in (b"\xf2",b"\xf3") and rom[p+2:p+4]==src)
                store=next(p for p in range(hit+4,hit+16,2) if rom[p]==0xF7 and word(rom,p+2)==0xE679+field)
                matches[cursor+4]={"group":group,"field":field,"first_knot":fmt(cursor+3),
                                  "source":signal,"load":fmt(hit),"store":fmt(store)}
            cursor+=3+count
        assert cursor==base+n
        groups[f"{group:03d}"]={"base":fmt(base),"length":n,"header_path":fmt(header),
                               "value_path":fmt(data),"fields":fields}
    assert sorted(matches)==AXIS_TIPS
    assert rom[0x1843A:0x1843D]==bytes.fromhex("8f2600")
    for a in (0x1840A,0x1840D,0x18419,0x1841C,0x18437):
        expect(rom,a,"972600")
    expect(rom,0x19AAC,"F3F6A3F6 F7F67CE6 F3F4A4F6 F7F47DE6")
    expect(rom,0x19AD0,"F3F6A2F6 F7F67CE6 F3F4A5F6 F7F47DE6")
    expect(rom,0x19A3C,"F3F6A2F6 F7F67CE6")
    return {"headers":groups,"forum_load_tips":{fmt(a):m for a,m in matches.items()}}


def angle(rom):
    expect(rom,0x4244,"E6FCF60A F2FD02E0 DA01B4C2 E6FC1D08 C2FD58E2 DA0154C3 E6FCBA11 DA01DEC3")
    expect(rom,0x19A44,"F3F4C5E2 F7F47DE6 C044 46F4EF00 DD08 C044 06F41100 BC24 F7F87DE6 "
                        "EA00009E E7F84000 F7F87DE6 EA00009E")
    assert rom[0x10FB6:0x10FBE]==bytes([124,118])*4
    coded = [min(64,(a+17)//4) for a in range(256)]
    assert len(set(coded))==61 and coded[118]==33 and coded[124]==35
    # Two independent decoder definitions. Arithmetic stays in hundredths of degrees.
    assert not any(-3750 in (q*38,(q-128)*38) for q in coded)
    assert {q*38 - (q-128)*38 for q in coded}=={4864}
    examples = []
    for coolant in [144,157,171]:
        t = Helper(rom)
        t.run(0x1C2B4,0xA98,850)
        t.run(0x1C354,0x772,coolant)
        a=t.run(0x1C3DE,0xFB6)
        q=coded[a]
        examples.append({"rpm":850,"E253":coolant,"idle_base":a,"if_E2C5_equals_base":q,
                         "AndrOBD_deg_x100":q*38,"KLineKWP1281Lib_deg_x100":(q-128)*38})
    return {"E2C5_to_018_field4":coded,"conditional_examples":examples,
            "minus37_5_exact_decoder_hits":0,"physical_TDC_verified":False}


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    images,inv=inputs()
    sums = {k:f"{sum(v)&65535:04X}" for k,v in images.items()}
    assert sums=={OWN:"EEF6",REF:"83F2","AC4329":"3C55","TUN_5WP4352":"4275"}
    spans = [(0x19540,0x19E12),(0x18285,0x184E8),(0x1A6F2,0x1A70A),(0x4244,0x4264),
             (0x10FB6,0x10FBE),(0x10AF6,0x10B18),(0x1081D,0x1082E),(0x111BA,0x112BA)]
    blocks={}
    for a,b in spans:
        raw=images[OWN][a:b]
        assert all(r[a:b]==raw for r in images.values())
        blocks[f"{fmt(a)}-{fmt(b)}"]=sha256(raw).hexdigest()
    tips,extra=crosswalk(images,inv["inventory"])
    meta=headers(images[OWN])
    model=angle(images[OWN])
    for rom in images.values():
        assert headers(rom)==meta and angle(rom)==model
    result={"source_digests":SOURCES,"rom_sha256":inv["sha256"],"byte_sums_mod_65536":sums,
            "screenshot":tips,"other_forum_readers":extra,**meta,"angle":model,
            "identical_spans_end_exclusive_sha256":blocks}
    OUT.mkdir(exist_ok=True)
    (OUT/"forum_a_diagnostika.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    with (OUT/"winols_16.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,[k for k in tips[0] if k!="evidence"],delimiter=";",lineterminator="\n",
                              extrasaction="ignore")
        writer.writeheader()
        writer.writerows(tips)
    print(sums, len(tips), len(meta["forum_load_tips"]), model["conditional_examples"])


if __name__=="__main__":
    main()
