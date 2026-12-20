"""Reproduce the 125A6 decision and the learned 16x4 grid using local engine data."""
import json
from hashlib import sha256
from itertools import product

from inventory_calibration_2026_12_03 import ROOT, fmt
from verify_lookup_coverage_2026_12_15 import Helper, OUT, OWN, REF, inputs, word

EEPROM = {
    "M93C56_x16": ROOT/"01_Originalni_dumpy/M93C56(x16).BIN",
    "AC4329": ROOT/"01_Originalni_dumpy/M93C56(x16)(5Wp4329 06)(1.3MPI+klimatizace).BIN",
    "po_startu": ROOT/"07_Testy_programatoru/W49F002_test_soubory/M93C56(x16)(po startu).BIN",
}
SPANS = (
    (0x17A9E,0x17AAA), (0x17BF4,0x17CF4), (0x17D7A,0x17D7E), (0x18730,0x18732),
    (0x8E10,0x8E60), (0x5D74,0x5F74), (0x6032,0x604E), (0x170E4,0x17112),
    (0xD528,0xD53C), (0xDF28,0xDF84), (0xD696,0xD798), (0x1820C,0x18222),
    (0x1930A,0x193C8), (0x184E8,0x184FE), (0xDC80,0xDC90), (0xD894,0xD96C),
    (0xDD00,0xDD78), (0x1BA52,0x1BA74), (0x1BB32,0x1BB54), (0x1BC02,0x1BC24),
    (0xDE90,0xDEF2), (0x87E2,0x87E6), (0xA2E0,0xA2F0), (0xA352,0xA444),
    (0xA6FE,0xAD9E), (0x1BEAE,0x1BEEC), (0x1BF26,0x1BF46), (0x1C264,0x1C564),
    (0x16E88,0x16EAC), (0x18128,0x1812C), (0x156FC,0x157F2), (0x151C6,0x151DC),
    (0x7238,0x7240), (0x7616,0x7664), (0x7712,0x771C), (0x7764,0x7766),
    (0x86B6,0x8724), (0x8932,0x8940), (0x48C8,0x48D4), (0x49CA,0x49D6),
    (0x16998,0x169DE), (0x1597A,0x15992), (0x96F4,0x9748), (0x425C,0x4264),
    (0x10948,0x1095E), (0x10995,0x1099A), (0x10859,0x10867), (0x1137A,0x1139A),
    (0x125A6,0x125AA), (0x1004D,0x10050), (0x10083,0x10087), (0x1012E,0x1012F),
    (0x10149,0x1014A), (0x1018F,0x10190), (0x101E8,0x101E9), (0x101EE,0x101F0),
    (0x100ED,0x100EE), (0x10112,0x10113),
)
PATTERNS = {
    0x17A9E: "E6000400 E6010500 E6020600", 0x17D7A: "DA00108E", 0x8E18: "DA0028D5",
    0x8E34: "DA00745D 9A033180 DA00D65D", 0x8E4C: "DA0096D6", 0x8E5C: "DA0094D8",
    0xD52C: "E6FC84E5 E00D E6FE6500 C0EF DA0028DF", 0xDF44: "840838F7 0891 0882",
    0x5E3A: "C2F4BEE2 66F48000 2D01 CF14", 0x5E7E: "F3F8C0E2 67F83700 EA20625F",
    0x5E24: "C2F4BEE2 6841 3D04 E00C DA003260 0D03 E01C DA003260",
    0xD696: "8860 E10C F2F496E5 42F498E5 2D05 F2F496E5 42F49AE5 3D08 "
            "F2F496E5 2D13 F2F496E5 F6F412E2 0D0E F2F498E5 42F49AE5 3D08 "
            "F2F498E5 2D06 F2F498E5 F6F412E2 0D01 E11C",
    0xD6DA: "E00C DA003260", 0x6040: "FE0C DB00", 0x604A: "FF0C",
    0xD700: "F2F412E2 46F40A00 ED46 5C14 06F40C82 A844 9C04",
    0x1932C: "F047 46F40A00 ED46 5C14 06F4E884 A844 9C04",
    0x193C0: "F6F712E2 DA0080DC", 0xDC80: "F2F412E2 F6F49AE5 F6F498E5 F6F496E5",
    0x87E2: "DA0052A3", 0xA35E: "8A1402C0", 0xA3DA: "E6FC7A13 DA01DEC3 43F8E2E2 ED1E",
    0xA3E8: "8A091C10 8A091A00 2F0E", 0xA424: "2E0E",
    0xAC0E: "9A0E6220 8A256030 9A141960", 0xAC6C: "9A144340 E6FC9509 C2FDE2E2 DA0164C2 E6FCA625 DA01A8C3",
    0xACF6: "F3F8C5E2 C08C F3FAE9E2 07FA8000 D0AD DA0126BF C08C F4800100 D08D DA0126BF B180 F7F872F8 F7F8A6F6",
    0xD89A: "E6FCAEE5 E6FD4200 DA006ADF 42F4F0E5 3D41 F3F84901 4981 2D3D",
    0xD8C4: "F049 5C64 E6F5F6E2 0054 C0C4 0054 B9E5",
    0xD902: "0891 4894 8DDB 09C1 47FC4000 8DD3",
    0xDD06: "9A1433C0", 0xDD2A: "7C29 9A1103A0 C2F42E01 0094 46F98000",
    0xDD60: "E6FCAEE5 E6FD4200 DA006ADF F6F4F0E5",
    0xDF6A: "E00E F0FD 0D05 A98C C084 00E4 08C1 28F1 48F0 EDF9 08E1 F04E DB00",
    0xA716: "E6FC4809 C2FDE1E2 DA01BAC4 E6FC5909 C2FDE2E2 DA01E0C4 C2F46FF6 5C24 03F86EF6 F7F8E4E2",
    0xA760: "F3F8DDE2 EA3022A9", 0xA770: "43F6E4E2 EA3070A8",
    0xA882: "5C64 E6F5F6E2 0054 C2F4E4E2 0054 A985 C087 5C87",
    0xA936: "5C64 E6F5F6E2 0054 C2F4E4E2 0054 A985 C087 5C87",
    0xAB7E: "2981 B985", 0xABD2: "0981 B985", 0x156FC: "9A0C47F0",
    0x151C6: "F3FAE801 43FA4FE2 BD04 9A1A0200 2F0D 0D01 2E0D",
    0x7238: "E6F41002 64F41AFD", 0x7616:"E6FC6207 C2FD4EE2 DA0164C2 9A191E80",
    0x86B6: "E6FC180B F2FD02E0 DA01B4C2",
    0x7630: "F3FA1DE0 43FA8F01 FD14 E6FCA80F DA01A8C3 43F819E0 9D0D",
    0x7712: "8A0D2730", 0x7764: "5F21", 0x86C2: "8A212750",
    0x8714: "E6FC0614 DA01A8C3 C084 26F48000 0064",
    0x8932: "9A0D0E20 9A0B0CB0 C2F9CDE2 5C89", 0x48C8: "9A0D1720 E6FCDA25 DA013EC5",
    0x49CA: "9A0D0D20 E6FCDA25 DA013EC5",
    0x425C: "E6FCBA11 DA01DEC3", 0x169C4: "E6FC4C06 C2FD51E2 DA01BAC4 E6FC240D DA0132C5 F7F890F6",
    0x1597A: "E6FC5706 C2FD54E2 DA01BAC4 E6FC290D DA0132C5 F7F8CEE2",
    0x9724: "E6FC5206 C2FD4EE2 DA0164C2 E6FC310D DA01A8C3 C084 5C24 F6F4E8F6",
}


def verify_spans(images):
    rom = images[OWN]
    for a, b in SPANS:
        assert all(image[a:b] == rom[a:b] for image in images.values()), fmt(a)
    for pc, pattern in PATTERNS.items():
        raw = bytes.fromhex(pattern)
        assert rom[pc:pc+len(raw)] == raw, fmt(pc)
        assert any(lo <= pc and pc+len(raw) <= hi for lo, hi in SPANS)
    for pc in (0x1BA52, 0x1BB32, 0x1BC02):
        assert rom[pc:pc+4] == bytes.fromhex("DA0000DD")
        assert rom[pc+20:pc+34] == bytes.fromhex("E6FC8AE5 E03D E6FE6200 DA0090DE")
    for pc in (0xAC90, 0xACA4, 0xACB8, 0xACCC):
        assert rom[pc:pc+4] == bytes.fromhex("DA01AEBE")
    for k in range(4):
        pc = 0xACF6+42*k
        assert rom[pc+8:pc+10] == (0xE2E9+k).to_bytes(2, "little")
        assert rom[pc+16:pc+34] == bytes.fromhex(f"DA0126BF C08C F4800{k+1}00 D08D DA0126BF B180")
        assert rom[pc+34:pc+42] == bytes.fromhex(f"F7F8{0x72+k:02x}F8 F7F8{0xA6+k:02x}F6")
    assert rom[0x39F0:0x3A00] == b"\xff"*16
    for name, image in images.items():
        if name != OWN:
            assert image[0x39F0:0x3A00] == images[REF][0x39F0:0x3A00]
            assert image[0x39F0:0x39F4] == bytes.fromhex("F65938F7")
        assert image[0x10008:0x1000E] == image[0x18034:0x1803A]
        assert word(image, 0x18730) == 0xE7FE
    return {f"{fmt(a)}-{fmt(b)}": sha256(rom[a:b]).hexdigest() for a,b in SPANS}


def dispatch(rom):
    assert word(rom, 0x10085) == 0 and word(rom, 0x10083) == 10
    assert rom[0x1004D] == 128 and rom[0x1004F] == 8 and not (rom[0x1004F] & 0x37)
    rows = []
    for i in range(11):
        masks, pcs = [], []
        for table, seg, start in ((0x1820C, 0, 0xD714), (0x184E8, 0x10000, 0x1933E)):
            pc = seg + word(rom, table+2*i)
            assert pc == start+12*i
            pcs.append(fmt(pc))
            seen = mask = 0
            for p in range(pc, pc+10, 2):
                op, short = rom[p:p+2]
                assert short == 0x14 and op & 15 in (14, 15)
                bit = 1 << (op >> 4)
                assert not seen & bit
                seen |= bit
                if op & 1:
                    mask |= bit
            assert seen == 0x5B
            if i != 10:
                assert rom[pc+10] == 0x0D and pc+12+2*rom[pc+11] == start+130
            masks.append(mask)
        assert masks[0] == masks[1]
        rows.append({"i": i, "targets": pcs, "FD28_and_005B": f"{masks[0]:02X}",
                     "bit4": bool(masks[0] & 16), "bit6": bool(masks[0] & 64)})
    assert [r["i"] for r in rows if r["bit4"]] == [2,5,6,7,9,10]
    return rows


def resolve(words, initial):
    # D69A..D6D8: a majority of zeros does not overwrite the previous E212.
    a,b,c = words
    value = a if a in (b,c) else b if b == c else None
    if value is None:
        return None
    selected = value or initial
    return selected if selected <= 10 else None


def curve(rom):
    signed = []
    for p in range(256):
        t = Helper(rom)
        t.run(0x1C264, 0x995, p)
        value = t.run(0x1C3A8, 0x25A6)
        assert value == 247 - (5 * max(0, min(p-136,24))) // 24
        signed.append(value-256)
    assert rom[0x101EF] == 242 and signed[148] == -11
    assert [signed[i] for i in (112,136,160,184)] == [-9,-9,-14,-14]
    return {str(k): [signed.index(k), 255-signed[::-1].index(k)] for k in sorted(set(signed), reverse=True)}


def index_grid(rom):
    axes = []
    for pc, addr, reg in ((0x1C4BA,0x948,0xF66F), (0x1C4E0,0x959,0xF66E)):
        values = []
        for raw in range(256):
            t = Helper(rom)
            t.run(pc, addr, raw)
            values.append(t.ram[reg])
        axes.append(values)
    x,y = axes
    offsets = {4*a+b for a,b in product(x,y)}
    assert set(x) == set(range(10)) | {15} and set(y) == set(range(4)) and len(offsets) == 44
    # 1137A has identical rows, so the first coordinate cannot change the pressure threshold.
    assert rom[0x1137A:0x1139A] == bytes([240,116,116,116])*8
    thresholds = []
    for temp in range(256):
        t = Helper(rom)
        t.run(0x1C264, 0x859, 94)
        t.run(0x1C354, 0x862, temp)
        q = t.run(0x1C3DE, 0x137A)
        assert q == 240 - (124 * max(0,min(temp-97,14))) // 14
        thresholds.append(q)
    def ranges(seq):
        return {str(v): [seq.index(v), 255-seq[::-1].index(v)] for v in sorted(set(seq))}
    return {"E2E1_ranges": ranges(x), "E2E2_ranges": ranges(y), "distinct_indices": len(offsets),
            "never_selected": sorted(set(range(64))-offsets), "gate_1137A_E253_97_to_111": thresholds[97:112]}


def check(b):
    return (1 + sum(b)) & 65535


def unpack(record, flag):
    good = check(record[:66]) == word(record, 66) and flag != 1
    cells = [min(128,x) if good else 128 for x in record[:64]]
    return [cells[:] for _ in range(4)], min(record[64],128) if good else 128


def pack(slots, extra, tail, bias):
    cells = bytes(min(128,(sum(four) >> 2) + bias) for four in zip(*slots))
    payload = cells + bytes([extra,tail])
    return payload + check(payload).to_bytes(2, "little")


def samples(rom, selections, grid):
    evidence, raw = {}, {}
    assert rom[0x10149] == 0 and rom[0x1012E] == 2
    for name, path in EEPROM.items():
        assert path.stat().st_size == 256
        # Restrict the input to the three engine selector words and the learned block.
        with path.open("rb") as f:
            f.seek(0xE596-0xE584)
            config = f.read(6)
            f.seek(0xE5AE-0xE584)
            record = f.read(68)
        words = [word(config,i) for i in (0,2,4)]
        assert words == [0]*3
        i = resolve(words, 0)
        assert i == 0 and not selections[i]["bit4"]
        assert check(record[:66]) == word(record,66) != int.from_bytes(record[66:],"big")
        slots, extra = unpack(record, rom[0x10149])
        assert pack(slots,extra,record[65],0) == record
        assert unpack(record,1) == ([[128]*64]*4,128)
        assert unpack(record[:67]+bytes([record[-1]^1]),0) == ([[128]*64]*4,128)
        assert pack(slots,extra,record[65],rom[0x1012E])[:64] == bytes(min(v+2,128) for v in slots[0])
        cells = slots[0]
        raw[name] = record
        minimum = min(cells)
        evidence[name] = {"engine_words": words, "cold_init_i": i,
            "sha256_2A_to_6D": sha256(record).hexdigest(),
            "checksum_le": f"{word(record,66):04X}", "computed": f"{check(record[:66]):04X}",
            "round_trip_zero_bias": True, "E2DE": extra, "cells_below_128": sum(v < 128 for v in cells),
            "min": minimum, "min_indices": [j for j,v in enumerate(cells) if v == minimum],
            "below_128_outside_selectable_indices": [j for j in grid["never_selected"] if cells[j]<128]}
    assert raw["M93C56_x16"] == raw["po_startu"]
    a,b = raw["M93C56_x16"], raw["AC4329"]
    return evidence, sum(x!=y for x,y in zip(a[:64],b[:64]))


def remaining(images):
    for rom in images.values():
        assert [p for p in range(0,len(rom)-3,2) if rom[p:p+4]==bytes.fromhex("DA003260")] == [0x5E2E,0x5E36,0xD6DC]
        assert all(rom[a:a+6] == bytes(6) for a in (0x10E76,0x11488,0x11514,0x118F0))
        assert rom[0x10FA8:0x10FAE] == bytes([255])*6 and rom[0x1018F] == 255
        assert rom[0x10D71:0x10D75] == bytes([63])*4
        assert rom[0x11406:0x1140A] == bytes([14,14,14,0])
        assert rom[0x101E8] == 128
    rom = images[OWN]
    passes = {"151CE_signed":0, "07638_unsigned":0, "07646_unsigned":0}
    for raw in range(256):
        passes["151CE_signed"] += (raw if raw < 128 else raw-256) < (rom[0x101E8]-256)
        passes["07638_unsigned"] += raw > rom[0x1018F]
        t = Helper(rom)
        t.run(0x1C264,0x762,raw)
        passes["07646_unsigned"] += int(255 > t.run(0x1C3A8,0xFA8))
    assert not any(passes.values())
    return passes


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    images, inv = inputs()
    rom = images[OWN]
    hashes = verify_spans(images)
    selection = dispatch(rom)
    for i in range(11):
        for triple in ((i,i,11), (i,11,i), (11,i,i)):
            assert resolve(triple,0) == i
    assert resolve((0,0,0),7) == 7 and resolve((0,1,2),0) is None and resolve((11,11,0),0) is None
    grid = index_grid(rom)
    evidence, differences = samples(rom, selection, grid)
    result = {"rom_sha256": inv["sha256"], "selector": selection, "125A6_signed_by_raw_E2E2": curve(rom),
              "grid":grid, "samples":evidence, "different_cells_unnamed_vs_AC":differences,
              "other_guard_passes":remaining(images), "reference_only_rx": "039F0-039FF",
              "equal_spans_end_exclusive_sha256":hashes}
    OUT.mkdir(exist_ok=True)
    (OUT/"volba_a_adaptace.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print("OK", len(hashes), len(selection), grid["distinct_indices"], differences, result["125A6_signed_by_raw_E2E2"])


if __name__ == "__main__":
    main()
