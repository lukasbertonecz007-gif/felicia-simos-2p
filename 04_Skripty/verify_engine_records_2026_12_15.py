"""Engine-only offline checks of indirect accesses and two adjacent adaptation records."""
import json
from hashlib import sha256

from verify_full_load_exit_fuel_2026_12_04 import normal_fuel, signed_scale, steady_full_load_example
from verify_knock_storage_2026_12_15 import EEPROM, check
from verify_lookup_coverage_2026_12_15 import (
    CODE_WINDOWS, DISASSEMBLY, FIRST_MAP, DATA_END, OUT, OWN, REF, fmt, inputs,
    parse_disassembly, runs, word,
)

SPANS = (
    (0x06C0,0x06C6), (0x792,0x7A2), (0x930,0x940), (0x2E8A,0x2E8E),
    (0x6276,0x627A), (0xD140,0xD148), (0x16E44,0x16E60), (0x16E88,0x16F7E),
    (0x18127,0x1812D), (0xB0CA,0xB246), (0xB246,0xB4B6), (0x8DC4,0x8DCA),
    (0x1597A,0x15992), (0x169C4,0x169DC), (0x7EB4,0x7ECA), (0x5FCE,0x6032),
    (0x16D28,0x16D40), (0x17A60,0x17A96), (0x17040,0x17046), (0x71B4,0x71C2),
    (0x8F0C,0x8F16), (0x16A5A,0x16CA8), (0x18044,0x18060), (0x18168,0x1817C),
    (0x8E60,0x8E68), (0xD96C,0xDAF4), (0xDD78,0xDDDA), (0x5E46,0x5E62),
    (0x53DE,0x57FA), (0x5934,0x5948), (0x59D8,0x59F0), (0x5B18,0x5D3C),
    (0x1C000,0x1C01E), (0x1C160,0x1C172), (0x158F4,0x15938), (0xB006,0xB09C),
    (0xB9F2,0xBA26), (0xC39E,0xC3F4), (0x45B4,0x45D2), (0x10210,0x10212),
    (0x1021E,0x10226), (0x102AC,0x102AE), (0x10116,0x10117), (0x10189,0x1018A),
    (0x1004E,0x1004F), (0x10149,0x1014A), (0x10D87,0x10DB9),
)


def verify(rom, pc, pattern):
    b = bytes.fromhex(pattern)
    assert rom[pc:pc+len(b)] == b, fmt(pc)
    assert any(lo <= pc and pc+len(b) <= hi for lo,hi in SPANS), fmt(pc)


def indirect(images, inv):
    rom = images[REF]
    rows = {r["offset"]: r for r in parse_disassembly(DISASSEMBLY)
            if any(lo <= r["offset"] < hi for lo,hi in CODE_WINDOWS)}
    for pc in (0x792,0x930):
        verify(rom, pc, "F3F77CF8 0971 4974 8D01 E107 F7F77CF8")
    verify(rom, 0x6C0, "E137 F7F77CF8")
    verify(rom, 0x16E88, "F3F87CF8 F7F87EF6 C089 F4A92781 F7FA7FF6 F4692881 F7F680F6 F4492981 F7F481F6")
    indices = set()
    for source in range(256):
        idx = (source+1) & 255
        indices.add(idx if idx < 4 else 0)
    assert indices == {0,1,2,3}
    domain = {0xF67E:indices, 0xF680:{rom[0x18128+i] for i in indices},
              0xF681:{rom[0x18129+i] for i in indices}}
    read = set()
    for pc in (0x16F2A,0x16F38,0x16F60,0x16F6E):
        source = word(rom,pc+2)
        assert rom[pc:pc+2] == bytes.fromhex("C2F4") and source in domain
        verify(rom,pc+4,"5C14 D45452F6")
        read.update(0xF652+2*i+extra for i in domain[source] for extra in (0,1))
    assert read == set(range(0xF652,0xF65A))
    verify(rom,0xB0CA,"E6F92AE1 E6F892E2")
    verify(rom,0xB262,"E6F992E2")
    verify(rom,0xB270,"F4890200")
    local = {}
    for start, end, register in ((0xB0CE,0xB240,"R8"), (0xB262,0xB4A4,"R9")):
        uses = [p for p,r in rows.items() if start <= p <= end and register in r["decoded"]]
        assert uses == ([start,end] if register == "R8" else [start,0xB270,end])
        local[fmt(start)] = [fmt(pc) for pc in uses]
    assert not [p for p,r in rows.items() if r["raw"][0] in (0xD4,0xF4,0x06)
                and len(r["raw"]) == 4 and word(rom,p+2) in (0x3B,0x3C)]
    # Separate direct byte stores from code words that only overlap an odd byte alignment.
    literals = {}
    for target in (0xE2CE,0xF690):
        hits = [p for p in range(len(rom)-1) if word(rom,p) & 0x3FFF == target & 0x3FFF]
        literals[f"{target:04X}"] = [fmt(p) for p in hits]
    assert literals == {"E2CE":["15990"],"F690":["02E8B","06277","08DC8","0D143","169DA"]}
    verify(rom,0x2E8A,"EA90762F")
    verify(rom,0x6276,"EA90F663")
    verify(rom,0xD140,"8A010A90 F68E4AE0")
    for p in (0x8DC6,0x169D8):
        verify(rom,p,"F7F890F6")
    verify(rom,0x1598E,"F7F8CEE2")
    # Keep register-supplied pages separate from fixed page numbers.
    ext = {}
    for pc,r in rows.items():
        b = r["raw"]
        if b[0] not in (0xD7,0xDC):
            continue
        cursor = pc+len(b)
        after = []
        for _ in range(((b[1] >> 4) & 3)+1):
            q = rows[cursor]["raw"]
            if b[0] == 0xD7:
                assert word(b,2) == 3 and word(q,2) & 0x3FFF not in (0x22CE,0x3690)
            after.append(q.hex())
            cursor += len(q)
        ext[fmt(pc)] = {"prefix":b.hex(),"following":after,
                        "same_in": [k for k,v in images.items() if v[pc:cursor]==rom[pc:cursor]]}
    assert len(ext) == 23
    assert all(len(entry["same_in"]) == len(images) for entry in ext.values())
    verify(rom,0x7EB6,"E6F80010 E079 DC49 9848")
    # Six source lists, checked as byte transfers. Repeated addresses are allowed.
    verify(rom,0x16D28,"98DC 0D07 98EC F02E F0F2 66FFFF3F C9FE")
    sizes = {}
    for k,data in images.items():
        sizes[k] = {}
        for base in (0x102B0,0x10328,0x10404,0x1047C,0x104F4,0x1056C):
            n = word(data,base)
            assert 2+n*2 <= 120
            src = [word(data,base+2+2*i) for i in range(n)]
            assert set(src).isdisjoint({0xE2CE,0xF690})
            sizes[k][fmt(base)] = n
    verify(rom,0x17A90,"DA014070")
    verify(rom,0x17040,"DA00B471")
    verify(rom,0x71B4,"F2F434E2 66F4C600 2D35 DA015A6A")
    verify(rom,0x8F0C,"E6F58400 74F534E2")
    verify(rom,0x16BD6,"F2F46C81 F2F56E81 F6F420E4 F6F522E4")
    verify(rom,0x16C14,"F2F46881 F2F56A81 F2FA20E4 F2FB22E4 20A4 30B5 ED0D "
                      "F2FC20E4 F2FD22E4 E6FE38E2 DA01766C 248F20E4 348F22E4 DB00")
    verify(rom,0x16C78,"DC0D A98C C089 E00F A84E 5049")
    u32 = lambda p: int.from_bytes(rom[p:p+4],"little")
    bounds = [(u32(0x18048+8*i),u32(0x1804C+8*i)) for i in range(word(rom,0x18046))]
    assert bounds == [(0,0xDFFF),(0x15000,0x17FFF),(0x19000,0x1C563)]
    lo, hi = u32(0x1816C), u32(0x18168)
    assert (lo,hi) == (0x10000,0x125E9)
    traced = set(range(lo,hi+1))
    inv_area = {p for r in inv["inventory"] for p in range(int(r["offset"],16),int(r["byte_span_exclusive"],16))}
    outside = set(range(FIRST_MAP,DATA_END)) - inv_area
    assert len(outside & traced) == 974 and len(runs(outside)) == 12
    assert all(not (a <= target <= b) for a,b in bounds+[(lo,hi)] for target in (0xF690,0xE2CE))
    return {"F652_reads_min_max":[fmt(min(read)),fmt(max(read))], "E292_local_uses":local,
            "literal_low14_occurrences_reference":literals,"page_prefixes":ext,"copy_list_counts":sizes,
            "sequential_reads_inclusive":[[fmt(a),fmt(b)] for a,b in bounds+[(lo,hi)]],
            "covered_by_block_read_only_within_gaps":len(outside & traced)}


def throttle(rom, b):
    assert len(b)==18 and check(b[:16]) == word(b,16)
    verify(rom,0x8E60,"DA006CD9 DA0080DA")
    verify(rom,0xD96E,"E6FCF2E5 E6FD1000 DA006ADF 42F402E6 3D59")
    verify(rom,0xD986,"D454F2E5 F049 5C14 C45450E0 0891 4896 8DF5")
    verify(rom,0xD9B8,"F2F2FEE5 F6F22CE0 F2F200E6 F6F22EE0")
    verify(rom,0xDD7A,"8A0D1C90")
    verify(rom,0xDDA6,"E6FCF2E5 E6FD1000 DA006ADF F6F402E6")
    for k,pc in enumerate((0x5414,0x548A,0x561A,0x5768,0x57E2)):
        verify(rom,pc,"74F454E0")
        assert (word(rom,pc-2) if k == 4 else rom[pc-1] >> 4) == 1 << k
    verify(rom,0x5C58,"F2FC7CE0 F2FD7EE0 DA0110C0 F2F5AC02 1B45 F2F40EFE "
                      "F6F460E0 F6F430E0 F2FC7AE0 DA00A65B F6F45EE0 F6F42AE0")
    verify(rom,0x59D8,"F2FC3AE0 DA00185B F6F42CE0 F2FC3CE0 DA00A65B F6F42EE0")
    verify(rom,0x593E,"DA00A65B 7C84 F7F875E2")
    verify(rom,0x5D04,"C2F58901 5C65 8850 F0C8 F2FD2CE0 DA0100C0 9850 4045 9D0C")
    verify(rom,0x5D26,"F2FD2EE0 DA0100C0 9850 4045 8D04 E1D8 F7F86CE2")
    words = [word(b,2*i) for i in range(8)]
    x0,y0,flags,yhi,x1,ylo,first,second = words
    assert x0 > x1 > 0 and yhi > y0 > ylo > 0 and flags == 0
    gain = word(rom,0x102AC)
    assert gain == 60
    span = ((yhi-ylo)*gain) & 65535
    midpoint = min(65535,span * (yhi-y0) // (yhi-ylo))
    assert midpoint == first == second and rom[0x10189] << 6 == 1024
    return {"offset":"6E", "checksum":f"{check(b[:16]):04X}", "E050_to_E05A":words[:6],
            "E02C":first,"E02E":second,"model_E060":span,"model_E05E":midpoint,
            "threshold_5D0E":rom[0x10189]<<6}


def fuel(rom, b):
    assert len(b)==6 and check(b[:4]) == word(b,4) and rom[0x10149] != 1
    verify(rom,0xDA80,"E6FC04E6 E04D DA006ADF 42F408E6 3D2B F3F84901 4981 2D27")
    verify(rom,0xDDBA,"F2F43AE1 F6F404E6 F2F442E1 F6F406E6 E6FC04E6 E04D DA006ADF F6F408E6")
    verify(rom,0xB07E,"8A1404F0 E6F20080 F6F242E1")
    verify(rom,0x5E46,"C2F4BFE2 66F41C00 3D06 FF14")
    verify(rom,0xB1E0,"F3F853E2 43F81601 8D0A D4491800 7C44 D4591C00 7C45 0045 C4491A00")
    assert rom[0x1004E] & 0x1C == 0 and rom[0x10D87:0x10DB9]==bytes([255])*50
    e13a,e142 = word(b,0),word(b,2)
    assert word(rom,0x10220) <= e13a <= word(rom,0x1021E)
    assert word(rom,0x10224) <= e142 <= word(rom,0x10222)
    assert rom[0x10116]==157 and word(rom,0x10210)==1400
    # Reuse the stock example's operating point. Discard its illustrative adaptation words.
    point = steady_full_load_example(rom)
    def example(a,m):
        extra = signed_scale(a-32768,word(rom,0x10210),point["inputs"]["rpm"])
        q = normal_fuel(point["E0EE"],point["E291"],m,32768,32768,extra,4096,0,0,
                        point["E0FE_ramp"][-1],None,0,0,point["inputs"]["F69C"],point["F746"],
                        word(rom,0x10226),smoothing=rom[0x10194])
        assert point["inputs"]["E253"]>=157 and point["F746"]==144
        assert point["v11448"]*point["v112BA"]//256 == 0
        assert q["E144"] == (m>>4)+2048
        return {"E13E":extra,"E144_over_4096":q["E144"]/4096,**q}
    assert example(0x805E,0x8800)["F742_before_E124"] == point["F742_final_model"]
    return {"offset":"80","checksum":f"{check(b[:4]):04X}", "E13A":f"{e13a:04X}","E142":f"{e142:04X}",
            "warm_model_saved":example(e13a,e142),"warm_model_neutral":example(32768,32768)}


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    images,inv = inputs()
    spans = {}
    for a,b in SPANS:
        block = images[OWN][a:b]
        assert all(r[a:b] == block for r in images.values()), fmt(a)
        spans[f"{fmt(a)}-{fmt(b)}"] = sha256(block).hexdigest()
    records = {}
    for name,p in EEPROM.items():
        assert p.stat().st_size == 256
        with p.open("rb") as f:
            f.seek(0xE5F2-0xE584)
            b = f.read(24)
        # ROM pairing is for conditional arithmetic only. File names do not prove provenance.
        rom_id = "AC4329" if name=="AC4329" else OWN
        rom = images[rom_id]
        records[name] = {"model_rom":rom_id,"sha256_6E_to_85":sha256(b).hexdigest(),
                         "throttle":throttle(rom,b[:18]),"fuel":fuel(rom,b[18:])}
    assert records["M93C56_x16"] == records["po_startu"]
    for k, expected in (("M93C56_x16",(5,4597,2126,2270)),("AC4329",(-3,4601,2118,2262))):
        state = records[k]["fuel"]
        assert state["warm_model_neutral"]["F742_before_E124"] == 2033
        assert tuple(state["warm_model_saved"][p] for p in ("E13E","E144","E0E6","F742_before_E124")) == expected
    result = {"sha256":inv["sha256"],"records":records,"address_checks":indirect(images,inv),
              "equal_spans_end_exclusive_sha256":spans}
    OUT.mkdir(exist_ok=True)
    (OUT/"neprima_cteni_a_korekce.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print("Verified",len(spans),"spans and",len(records),"record pairs")
    for name,r in records.items():
        print(name,r["throttle"]["model_E05E"],r["fuel"]["warm_model_saved"]["F742_before_E124"])


if __name__=="__main__":
    main()
