"""Verify the Felicia spark command and compare domains against four ROMs."""

import hashlib
import json
from itertools import product

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value


OWN = "own_5WP4326"
REF = "OK4326"
OUT = OUTPUT.parent / "RE_2026-12-04" / "zazeh_od_mapy_k_compare_raw.json"
NEW_TABLES = ("10FCE", "1137A", "113BA", "11A40", "11A64", "11A88")
COMPARED_TABLES = NEW_TABLES + ("10D71", "10FB6", "10FBE", "111BA", "11570", "11D88", "11D98", "11E8C")
RANGES = {
    "startup_and_steady_capture": (0x0200, 0x0C5A),
    "CC25_slot_selection": (0x2622, 0x26CA),
    "CC5_phase_calculations": (0x26CA, 0x2E18),
    "CC4_phase_calculations": (0x2E76, 0x356C),
    "CC5_CC4_compare_and_startup": (0x356C, 0x382E),
    "map_producer_and_branch_selection": (0x4110, 0x42F8),
    "knock_configuration": (0x5DE4, 0x5E46),
    "base_and_repeat_voltage_lookup": (0x7C54, 0x7CBA),
    "biased_multiplication": (0x8328, 0x833A),
    "base_spark_corrections": (0x8390, 0x87F2),
    "state_tracking_and_phase_trim": (0x8836, 0x8CB2),
    "knock_and_slot_updates": (0xA352, 0xADAC),
    "phase_and_compensation_enqueue": (0x15038, 0x1515E),
    "phase_producer_call": (0x151EA, 0x151F2),
    "temperature_state_dispatch": (0x15584, 0x1559C),
    "pressure_rpm_correction": (0x1521A, 0x1529A),
    "alternate_phase_temperature_source": (0x15660, 0x15684),
    "temperature_weight_producer": (0x1593A, 0x15962),
    "temperature_dispatch_rotation": (0x15992, 0x159A6),
    "temperature_refresh_enqueue": (0x1766A, 0x176B0),
    "capture_configuration": (0x1705E, 0x17084),
    "pin_output_configuration": (0x17268, 0x172CE),
    "compare_state_tables": (0x180BC, 0x180C8),
    "temperature_dispatch_table": (0x18222, 0x1822C),
    "spark_and_temperature_scheduler_entries": (0x1866E, 0x186C2),
}
ANCHORS = {
    0x0050: "FA00BC36", 0x0054: "FA006C35", 0x007C: "FA000002", 0x00E4: "FA002226",
    0x06C8: "0AB9C0C0", 0x2628: "F2F4C4F7", 0x262C: "F6F47EF7",
    0x2662: "A982", 0x2664: "C086", 0x26A8: "A982", 0x26AA: "C087",
    0x2CD8: "F6F476F7", 0x2CE4: "2056", 0x2CF0: "E6F48000",
    0x2D0C: "F6F56EF7", 0x2D50: "E6F400E0", 0x2D80: "E6F4F601",
    0x2D9C: "F6F56EF7", 0x342A: "F6F47AF7", 0x3442: "E6F48000",
    0x345E: "F6F574F7", 0x34BC: "F6F47AF7", 0x34F0: "F6F574F7",
    0x3590: "F6F28AFE", 0x3594: "0AAAF0D0", 0x35E0: "F6F28AFE",
    0x362C: "024564F7", 0x377C: "024464F7", 0x3826: "E6F272F8",
    0x41EC: "F2F416FD", 0x4218: "DA01DEC3", 0x423C: "DA01DEC3",
    0x4244: "E6FCF60A", 0x425C: "E6FCBA11", 0x4260: "DA01DEC3", 0x42EA: "F7FCC4E2",
    0x5E44: "CF14", 0x832C: "1BCD", 0x839A: "C2F6C4E2",
    0x84A8: "C2F4CCE2", 0x8756: "9A093E20", 0x87AA: "8A211490",
    0x87CA: "DA014AC5", 0x87DA: "F6F4E4E1", 0x87DE: "DA003688", 0x87E2: "DA0052A3",
    0x8858: "9A210B50", 0x893A: "C2F9CDE2", 0x8C36: "F6F5EAE1", 0x8C7C: "F6F9E8E1",
    0x8C90: "DA0132C5", 0x8CAC: "F7F8C5E2", 0xA35E: "8A1402C0", 0xA3BE: "F7F8E2E2",
    0xA3DE: "DA01DEC3", 0xA3F0: "2F0E", 0xA424: "2E0E",
    0xAD18: "F7F872F8", 0xAD1C: "F7F8A6F6", 0xAD96: "F7F875F8", 0xAD9A: "F7F8A9F6",
    0x15038: "E7F81100", 0x15068: "E7F81200", 0x15136: "E4853FF8", 0x151EA: "DA001041",
    0x15240: "DA01DEC3", 0x1526A: "F7F8CCE2", 0x15274: "DA01DEC3", 0x15296: "F7F8CCE2",
    0x15594: "06F42282", 0x15680: "F7F8CDE2", 0x1595E: "F7F8CAE2", 0x15992: "258FCFE2",
    0x1707C: "1AACB0F0", 0x1726A: "0A93F050", 0x17688: "E4854FF8",
    0x180BC: "8035C4351636D03614376637", 0x1822A: "3A59", 0x1866E: "84550100",
    0x186AA: "60510100", 0x186AE: "90830000", 0x186BE: "1A520100",
}


def clamp(value, lower, upper):
    return max(lower, min(upper, value))


def signed_byte(byte):
    return ((byte + 128) & 255) - 128


def track_command(reference_byte, requested_word):
    base = reference_byte << 8
    bias_and_delta = (requested_word - base + 32768) & 0xFFFF
    if base >= requested_word and bias_and_delta > 32768:
        bias_and_delta = 0
    if base < requested_word and bias_and_delta < 32768:
        bias_and_delta = 65535
    return clamp(base + bias_and_delta - 32768, 0, 65535)


def weighted_temperature_byte(cell, state):
    argument = (256 - cell) & 255 if state < 128 else cell
    weight = 2 * abs(state - 128)
    return (((argument - 128) * weight + 32768) & 0xFFFF) >> 8


def phase_times(command, interval, half_only=True, coefficient=128):
    if coefficient == 128:
        base = (interval + 1) // 2 + (0 if half_only else interval)
    else:
        base = (interval * 7 + 4) // 8
    phase = (command * interval * coefficient + 32768) // 65536
    return (base - phase) & 0xFFFF


def verify_models():
    for base in (0, 104, 128, 180, 239, 255):
        word = base << 8
        for requested in range(65536):
            assert track_command(base, requested) == clamp(
                requested, max(0, word - 32768), min(65535, word + 32767))

    for state, cell in product(range(256), repeat=2):
        # 8328 uses the low word of the product. For the verified branch weights
        # the same result is obtained via signed floor division in this domain.
        bias_term = ((-cell) & 255) if state < 128 else cell
        expected = 128 + (bias_term - 128) * abs(state - 128) // 128
        assert weighted_temperature_byte(cell, state) == expected
        assert clamp(cell + signed_byte(128 ^ 128), 0, 255) == cell

    for command, interval in product(range(256), (1, 5, 512, 1912, 7500, 37500, 65535)):
        for factor in (128, 502):
            exact_product = command * interval * factor
            wrapped = ((exact_product >> 16) + ((exact_product & 0xFFFF) >> 15)) & 0xFFFF
            assert wrapped == ((exact_product + 32768) // 65536) & 0xFFFF
        assert phase_times(command, interval) <= (interval + 1) // 2
    first, second = phase_times(180, 7500), phase_times(181, 7500)
    assert (first, second) == (1113, 1099)
    return {"track_cases": 6 * 65536, "temperature_cases": 65536,
            "phase_products": 256 * 7 * 2, "relative_example": {"interval_T1": 7500,
            "slot_commands": [180, 181], "relative_T1": [first, second], "difference_T1": second - first}}


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for label, (start, stop) in RANGES.items():
        raw = reference[start:stop]
        assert all(image[start:stop] == raw for key, image in images.items() if key != OWN), label
        missing = [fmt(address) for address, expected in enumerate(raw, start) if images[OWN][address] != expected]
        assert all(images[OWN][int(address, 16)] == 0xFF for address in missing), label
        spans[label] = {"range_exclusive": [fmt(start), fmt(stop)], "own_missing_offsets": missing,
                        "reference_sha256": hashlib.sha256(raw).hexdigest()}
    for address, expected in ANCHORS.items():
        raw = bytes.fromhex(expected)
        assert reference[address:address + len(raw)] == raw, fmt(address)

    by_address = {row["offset"]: row for row in json.loads(
        (OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    tables = {}
    for address in COMPARED_TABLES:
        row = by_address[address]
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        data = {key: image[start:stop].hex(" ") for key, image in images.items()}
        axes = {}
        for axis in row["axis_readback"]:
            offset = int(axis["offset"], 16)
            size = len(bytes.fromhex(axis["raw_by_image"][REF]))
            axes[axis["offset"]] = {key: image[offset:offset + size].hex(" ") for key, image in images.items()}
            assert len(set(axes[axis["offset"]].values())) == 1, (address, offset)
        assert (len(set(data.values())) > 1) == (address == "11570"), address
        tables[address] = {"cells": data, "axes": axes}
    assert reference[0x113BA:0x113C2] == bytes([128] * 8)
    constants = {fmt(address): {key: raw_value(image, address) for key, image in images.items()}
                 for address in (0x1004D, 0x10097, 0x10098, 0x10099, 0x1009A, 0x100F0, 0x1019D, 0x101EF)}
    diff_11570 = {key: [[fmt(start), original, candidate] for start, (original, candidate) in enumerate(zip(
        reference[0x11570:0x11580], image[0x11570:0x11580]), 0x11570) if original != candidate]
        for key, image in images.items()}
    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "constants": constants,
              "model_cases": verify_models(), "different_11570_bytes": diff_11570}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps({"models": report["model_cases"], "different_11570_bytes": diff_11570}))


if __name__ == "__main__":
    main()
