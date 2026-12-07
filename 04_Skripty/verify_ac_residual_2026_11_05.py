"""Classify differences between the complete standard and A/C ROM images."""
from pathlib import Path
import csv
import hashlib
import json

from verify_ac_copy_lists_2026_11_04 import STARTS as CYCLING_COPY_LISTS
from verify_ac_copy_lists_2026_11_04 import BLOCK_SIZE as CYCLING_COPY_LIST_SIZE

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-05"
CATALOG = ROOT / "03_Analyzy/RE_2026-11-04/combined_lookup_objects.json"
TUN_PATH = ROOT / "02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/50.TUN"
TUN_SHA256 = "268ff44e09c289ed3a6f39ba6a553b568f96aef7ebbee24053702d86d609b762"
ZERO_COUNT_LIST = 0x102B0
ZERO_COUNT_END = 0x102C4
AC_INACTIVE_SLOTS = (0xF606, 0xF607, 0xFDF0, 0xFDF1, 0xF604, 0xF605, 0xF691, 0xFD26, 0xFD27)
COPY_ANCHORS = {
    0x5FE6: "E6FCB002DA01A86CE7F81000F7F8F03FDB00",
    0x16D28: "98DC0D0798ECF02EF0F266FFFF3FC9FE28D148D0EDF7DB00",
    0x17A9E: "E6000400",
}

ANCHORS = {
    0x99B0: "42F416029D024F18",  # cmp with ROM word, conditional FD30.4
    0x99BC: "C2F4E7008840F2FC04E0DA00F2DF98504045DD023F18",
    0x99DE: "048FE2E0",
    0x99F0: "C2F23101F6F2E2E0",
    0x99FA: "C2F43101F6F4E2E0",
    0x9A26: "F2FDDC03F2FEFC03C2FF0801DA00BC98F6F4ACE0",
    0x9A48: "F2FDDE03F2FEFA03C2FF0901DA00BC98F6F4B0E0",
    0x9A82: "F2FDDC03F2FEFC03C2FF0801DA00BC98F6F4AEE0",
    0x9930: "4098DD02F0980D034097BD01F097",
    0x98C4: "F07EF08DF09C",
    0x9DAC: "F2FDEA03F2FEE403DA0070A2",
    0x9DEE: "F2FDE603F2FEE003DA0070A2",
    0x9E00: "F2FDE803F2FEE203DA0070A2",
    0xA270: "40CDDD02F0CD0D0340CEBD01F0CE42FCBCE0",
    0xA1A0: "9A140D10F2F4CC0304F4D0E0F2F5D0E046F5E01F",
    0x3A8A: "F2F1ACF766F1FF03C410CCF6F2F1A4F766F1FF03C410C2F6",
    0x3B30: "E6F094F7F6F0E2FC",
    0xDFA2: "E6F494F7F6F4E2FCE6F5A0FEF6F5E0FCE660FF02E6CC7800E6CD6B00E6D0AF02DB00",
    0x53B4: "E6FCC2F6E6FDCAF6DA00D25BF6F436E042F4A8028D0342F4A602FD022F010D2B",
    0x542A: "E6FCCCF6E6FDD4F6DA00D25BF6F438E042F49C028D0342F49A02FD024F010D2B",
    0x5524: "E6FCC2F6E6FDCAF6DA00D25BF074F2F8A402F2F9A20240789D114079FD0F",
    0x55C4: "F2F43EE042F49E028D0342F4A002FD035F014F0D0D2B",
    0x56F8: "E6FCC2F6E6FDCAF6DA00D25BF6F440E0",
    0x5716: "42F4A2028D0342F4A402FD031F014F0D0D2B",
    0x577E: "E6FCCCF6E6FDD4F6DA00D25BF6F442E042F496028D0342F49802FD033F014F0D0D64",
    0x5806: "E6FCC2F6E6FDCAF6DA00D25BF6F43AE042F4A8028D0342F4A602FD022F010D04",
    0x582E: "E6FCCCF6E6FDD4F6DA00D25BF6F43CE042F49C028D0342F49A02FD024F010D04",
    0x5BD2: "E00EE00F0D03984C00E408F140CDFDFBF04EF6F40EFE5BFFF2F40EFEDB00",
    0x9AE0: "6F18F2F402E0F6F4D6E00D13F2F4D6E002F40E0242F402E09D051F17F68EDEF66E180D07F2F402E042F4D6E09D02F6F4D6E0",
}

# Start, width, signed, expected stock/AC, verified use.
SCALARS = (
    (0x100E7, 1, False, 60, 100, "abs16(E004) threshold for FD30.3 at 99BC"),
    (0x10131, 1, False, 80, 60, "E0E2 countdown reload at 99F0 and 99FA"),
    (0x10216, 2, False, 3277, 6554, "absolute-value result threshold for FD30.4 at 99B0"),
    (0x103CC, 2, False, 50, 120, "conditional E0D0 idle target increment at A1A4"),
    (0x103DC, 2, True, -5898, -6666, "signed lower bound for E0AC/E0AE update at 9A26/9A82"),
    (0x103DE, 2, True, -2621, -3389, "signed lower bound for E0B0 update at 9A48"),
    (0x103E6, 2, True, -2621, -6018, "signed lower bound for E0B2 target at 9DEE"),
    (0x103E8, 2, True, -2621, -5243, "signed lower bound for E0B2 target at 9E00"),
    (0x103EA, 2, True, -2621, -6018, "signed lower bound for E0BC target at 9DAC"),
    (0x1020E, 2, False, 20, 40, "RPM increment above tracked E0D6 minimum at 9AF0"),
    (0x10296, 2, False, 532, 512, "E042 lower ADC range limit at 578E"),
    (0x10298, 2, False, 818, 839, "E042 upper ADC range limit at 5794"),
    (0x1029A, 2, False, 955, 976, "E038/E03C upper ADC range limit at 5440/5844"),
    (0x1029C, 2, False, 716, 696, "E038/E03C lower ADC range limit at 543A/583E"),
    (0x1029E, 2, False, 890, 870, "E03E lower ADC range limit at 55C8"),
    (0x102A0, 2, False, 1003, 1023, "E03E upper ADC range limit at 55CE"),
    (0x102A2, 2, False, 557, 536, "E040 lower ADC range limit at 5716, also compared at 553E"),
    (0x102A4, 2, False, 763, 784, "E040 upper ADC range limit at 571C, also compared at 553A"),
    (0x102A6, 2, False, 906, 931, "E036/E03A upper ADC range limit at 53CA/581C"),
    (0x102A8, 2, False, 647, 626, "E036/E03A lower ADC range limit at 53C4/5816"),
)


def verify_inactive_copy_slots(images):
    tun = TUN_PATH.read_bytes()
    assert hashlib.sha256(tun).hexdigest() == TUN_SHA256
    raw_slots = {}
    for name, data in {**images, "TUN_5WP4352": tun}.items():
        for address, hex_bytes in COPY_ANCHORS.items():
            expected = bytes.fromhex(hex_bytes)
            assert data[address:address + len(expected)] == expected, (name, hex(address))
        block = data[ZERO_COUNT_LIST:ZERO_COUNT_END]
        assert int.from_bytes(block[:2], "little") == 0
        slots = tuple(int.from_bytes(block[i:i + 2], "little") for i in range(2, len(block), 2))
        expected_slots = AC_INACTIVE_SLOTS if name in ("AC4329", "TUN_5WP4352") else (0,) * 9
        assert slots == expected_slots, name
        raw_slots[name] = block.hex().upper()

    ac = images["AC4329"]
    positions = {}
    for start in CYCLING_COPY_LISTS:
        count = int.from_bytes(ac[start:start + 2], "little")
        assert 0 < count <= 59
        active = [int.from_bytes(ac[i:i + 2], "little") for i in range(start + 2, start + 2 + 2 * count, 2)]
        assert all(active.count(addr) == 1 for addr in AC_INACTIVE_SLOTS)
        positions[f"{start:05X}"] = [active.index(addr) + 1 for addr in AC_INACTIVE_SLOTS]
    return {
        "file_offset": f"{ZERO_COUNT_LIST:05X}",
        "entry_count_in_all_four_images": 0,
        "AC_inactive_source_address_slots": [f"{x:04X}" for x in AC_INACTIVE_SLOTS],
        "AC_active_list_positions_1_based": positions,
        "raw_header_and_slots": raw_slots,
        "raw_code_anchors_in_all_four_images": {f"{a:05X}": raw for a, raw in COPY_ANCHORS.items()},
        "TUN_sha256": TUN_SHA256,
    }


def write_diff_csv(path, left, right, classifications):
    with path.open("w", encoding="utf-8", newline="") as dest:
        rows = csv.writer(dest, delimiter=";")
        rows.writerow(("file_offset_hex", "4326_hex", "4329_hex", "classification", "object_offset_hex", "verified_use"))
        for addr in sorted(classifications):
            rows.writerow((f"{addr:05X}", f"{left[addr]:02X}", f"{right[addr]:02X}", *classifications[addr]))


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    manifest = catalog["source_manifest"]
    images = {name: (ROOT / entry["path"]).read_bytes() for name, entry in manifest.items()}
    for name, data in images.items():
        assert len(data) == 131072
        assert hashlib.sha256(data).hexdigest().upper() == manifest[name]["sha256"]
        for addr, raw in ANCHORS.items():
            expected = bytes.fromhex(raw)
            assert data[addr:addr + len(expected)] == expected, (name, hex(addr))
    own, ok, ac = (images[k] for k in ("own_5WP4326", "OK4326", "AC4329"))
    assert own[0x10000:] == ok[0x10000:]
    diffs = {i for i, (left, right) in enumerate(zip(ok, ac)) if left != right}
    copy = {i for i in diffs if 0x10404 <= i < 0x105E4}
    cal = {i for i in diffs - copy if 0x10000 <= i < 0x125EA}
    assert (len(diffs), len(copy), len(cal)) == (383, 298, 82)
    assert diffs - copy - cal == {0x125EA, 0x125EB, 0x18006}

    known = {}
    for obj in catalog["objects"]:
        start, stop = (int(obj[k], 16) for k in ("table_offset", "end_exclusive"))
        for addr in cal.intersection(range(start, stop)):
            assert addr not in known
            known[addr] = ("lookup_cell", f"{start:05X}", "")
    table_bytes = len(known)
    assert table_bytes == 36
    axis_offsets = set()
    for obj in catalog["objects"]:
        for axis in obj["per_image"]["OK4326"]["axes"]:
            start = axis["offset"]
            stop = start + len(bytes.fromhex(axis["raw_hex"]))
            for addr in cal.intersection(range(start, stop)):
                assert addr not in known
                known[addr] = ("lookup_axis", f"{start:05X}", "E0F4 counter axis of 12498")
                axis_offsets.add(addr)
    assert axis_offsets == {0x10B90}
    scalar_rows = []
    for start, width, signed, std, option, use in SCALARS:
        stop = start + width
        assert [int.from_bytes(b[start:stop], "little", signed=signed) for b in (own, ok, ac)] == [std, std, option], hex(start)
        changed = sorted(cal.intersection(range(start, stop)))
        assert changed
        for addr in changed:
            assert addr not in known
            known[addr] = ("scalar", f"{start:05X}", use)
        scalar_rows.append({"offset": f"{start:05X}", "width_bytes": width, "signed": signed,
                            "standard": std, "AC": option, "changed_bytes": len(changed), "use": use})
    scalar_bytes = len(known) - table_bytes - len(axis_offsets)
    assert scalar_bytes == 25
    inactive_copy = verify_inactive_copy_slots(images)
    inactive_bytes = cal.intersection(range(ZERO_COUNT_LIST + 2, ZERO_COUNT_END))
    assert len(inactive_bytes) == 18
    for addr in inactive_bytes:
        assert addr not in known
        known[addr] = ("inactive_copy_slot", f"{ZERO_COUNT_LIST:05X}", "Count zero; helper 16D28..16D3E skips these slots")
    text_fields = (
        (0x10000, b"2p0s9056018033", b"2p0s905b018033", "Firmware filename text"),
        (0x1006C, b"SIMOS 2P           7014\n", b"SIMOS 2P           7016\n", "SIMOS software identity text"),
    )
    for start, standard, option, use in text_fields:
        stop = start + len(standard)
        assert own[start:stop] == ok[start:stop] == standard and ac[start:stop] == option
        changed = cal.intersection(range(start, stop))
        assert len(changed) == 1
        for addr in changed:
            assert addr not in known
            known[addr] = ("identity_text", f"{start:05X}", use)
    assert cal == known.keys()
    write_diff_csv(OUT / "4326_4329_calibration_diff.csv", ok, ac, known)
    full_diff = dict(known)
    for start in CYCLING_COPY_LISTS:
        for addr in copy.intersection(range(start, start + CYCLING_COPY_LIST_SIZE)):
            full_diff[addr] = ("counted_copy_list", f"{start:05X}", "Count and source addresses for helper 16D28..16D3E")
    for addr in (0x125EA, 0x125EB):
        full_diff[addr] = ("crc16", "125EA", "Stored calibration CRC")
    full_diff[0x18006] = ("identity_text", "18000", "5WP4326 to 5WP4329 identifier")
    assert full_diff.keys() == diffs
    write_diff_csv(OUT / "4326_4329_full_diff.csv", ok, ac, full_diff)
    result = {"total_different_bytes": len(diffs), "copy_list_bytes": len(copy),
              "crc_and_id_bytes": len(diffs - copy - cal), "other_calibration_bytes": len(cal),
              "lookup_cell_bytes": table_bytes, "lookup_axis_bytes": len(axis_offsets), "scalar_bytes": scalar_bytes,
              "inactive_copy_slot_bytes": len(inactive_bytes), "copy_metadata_bytes_total": len(copy) + len(inactive_bytes),
              "identity_text_bytes_in_crc_region": len(text_fields),
              "unassigned_bytes": len(cal - known.keys()), "source_manifest": manifest,
              "verified_raw_anchors_per_image": {f"{a:05X}": raw for a, raw in ANCHORS.items()},
              "scalars": scalar_rows, "inactive_copy_list": inactive_copy}
    (OUT / "4326_4329_calibration_diff.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print({k: v for k, v in result.items() if isinstance(v, int)})


if __name__ == "__main__":
    main()
