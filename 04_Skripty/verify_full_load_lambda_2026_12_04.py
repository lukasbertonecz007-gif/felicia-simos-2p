"""Audit the full-load flag, lambda branches and their fuel paths offline."""

import hashlib
import json
from bisect import bisect_right
from itertools import product

from inventory_calibration_2026_12_03 import CATALOG, DISASSEMBLY, OUTPUT, load_inputs


OWN = "own_5WP4326"
REF = "OK4326"
OUT = OUTPUT.parent / "RE_2026-12-04" / "plne_zatizeni_lambda_raw.json"
CODE_SPANS = {
    "enrichment_ramp": (0x41EC, 0x42D2),
    "early_gain_and_pressure_terms": (0x4508, 0x456C),
    "gain_selection_lambda_and_transients": (0x456C, 0x4608),
    "lambda_configuration": (0x5DDE, 0x5E62),
    "lambda_temperature_threshold_setup": (0x73F8, 0x746A),
    "lambda_control": (0xB006, 0xC39E),
    "full_load_and_callbacks": (0xCAB8, 0xCC1E),
    "cold_lambda_scaling_tables": (0x158F4, 0x1593A),
    "oxygen_sample_enqueue": (0x17584, 0x1759C),
    "timer_dispatch": (0x17848, 0x17882),
    "sample_dispatch": (0x17A48, 0x17A5E),
    "group_007_dispatch": (0x198DE, 0x198E4),
    "group_007_payload": (0x19C20, 0x19C4C),
    "operating_state_diagnostic": (0x1A796, 0x1A7BE),
    "lambda_status_diagnostic": (0x1A7F0, 0x1A848),
    "transient_delta_store": (0x4DF4, 0x4E02),
}
BYTE_CONSTANTS = (
    0x1004E, 0x100D8, 0x100EE, 0x100FC, 0x10115, 0x10116, 0x10119, 0x1011C,
    0x1017E, 0x10196, 0x10197, 0x10198, 0x10199, 0x101C9, 0x101CA, 0x101CB,
    0x101CC, 0x101D1, 0x101DC,
)
WORD_CONSTANTS = (
    0x101FE, 0x10200, 0x10204, 0x1020C, 0x1020E, 0x10210, 0x10212,
    0x1021E, 0x10220, 0x10222, 0x10224, 0x10246, 0x10278, 0x10282,
    0x10284, 0x10286, 0x103A6, 0x103A8,
)
TABLE_SIZES = {
    0x10693: 6, 0x1091D: 7, 0x1099A: 34, 0x10A12: 12, 0x10A1E: 12,
    0x10C50: 16, 0x10CE0: 16, 0x10D87: 25, 0x10DA0: 25, 0x10DE1: 8,
    0x117F0: 64, 0x11830: 64, 0x11870: 64, 0x118B0: 64,
    0x11908: 6, 0x1190E: 6, 0x11EAC: 512, 0x121D8: 512,
}
ANCHORS = {
    0x4266: "9A0B0DA0", 0x4290: "F2FD7802", 0x42B4: "F2FD7802",
    0x45A6: "F2FDFEE0", 0x45BC: "D4D71A00", 0x45CA: "D4D71400",
    0x45E8: "DA0160C1", 0x4DFE: "F6F402E1", 0x5DF2: "F7F6BFE2",
    0x5E4A: "66F41C00", 0x5E50: "FF14", 0x73FC: "F7F884E2",
    0xB0CA: "E6F92AE1", 0xB138: "3D44", 0xB1D0: "C4491C00",
    0xB432: "8A0B20A0", 0xB5FE: "8A0B04A0", 0xB67C: "DA00ACB7",
    0xB68E: "C4480600", 0xB69E: "DA00D6BF", 0xB6AC: "F6F4E4F6",
    0xB6C2: "8A1E2640", 0xB6D6: "ED07", 0xB6E4: "FD16",
    0xB7B0: "64F40EFD", 0xB7B8: "E004", 0xB91A: "C4861800",
    0xBB98: "AF07", 0xBC64: "DA0154C3", 0xBE3C: "C4481400",
    0xBEDE: "DA0110C0", 0xBEF6: "C4490600", 0xBF02: "DA016ABF", 0xBF16: "D4490E00",
    0xBF50: "AF08", 0xBFEA: "DA0110C0", 0xC00E: "DA016ABF",
    0xC18E: "EA9000C3", 0xC19A: "EA9000C3", 0xC1A6: "EAF000C3",
    0xC286: "ED0F", 0xC290: "ED0A", 0xC29A: "9D2F", 0xC2A4: "9D2A",
    0xC2F2: "DA00A0B8", 0xC310: "DA0054B8", 0xC350: "C4481800",
    0xCAE0: "ED06", 0xCB50: "AE0B", 0xCB60: "AE0B",
    0xCC08: "AF0B", 0xCC10: "74F42EE1", 0x158FC: "9D4A", 0x1591C: "F7F860E1",
    0x15934: "F7F85FE1", 0x185D0: "EAB90000", 0x1864C: "0CCC0000", 0x18658: "FCCB0000",
    0x1869E: "9CB00000", 0x198E0: "EA20209C", 0x19C44: "DA0196A7",
    0x1A798: "9A0B02A0", 0x1A80E: "9A070300",
}


def fmt(value):
    return f"{value:05X}"


def raw_value(rom, address, width=1):
    return int.from_bytes(rom[address:address + width], "little")


def axis_words(rom, address):
    count = raw_value(rom, address, 2)
    return [raw_value(rom, address + 2 + 2 * index, 2) for index in range(count)]


def discrete(nodes, cells, value):
    return cells[max(0, bisect_right(nodes, value) - 1)]


def cab8_path(rom, rpm, angle, coolant, run_counter, blocked, special_state):
    if special_state:
        return "CB60"
    axis = axis_words(rom, 0x1099A)
    threshold = discrete(axis, rom[0x10CE0:0x10CF0], rpm)
    coarse_rpm = min(rpm >> 5, 255)
    if angle < threshold or coarse_rpm < rom[0x100EE] or coolant < rom[0x10115] or blocked:
        return "CB50"
    if (rom[0x101C9] < coarse_rpm < rom[0x101CA]
            and raw_value(rom, 0x103A8, 2) < run_counter < raw_value(rom, 0x103A6, 2)):
        return "CB2A"
    return "CB3C"


def c12a_path(rom, pressure, rpm, coolant, intake):
    """Numeric branches only, with the surrounding state gates already satisfied."""
    if (pressure >= rom[0x10198] or rpm >= raw_value(rom, 0x10282, 2)
            or coolant <= rom[0x10116] or intake >= rom[0x100FC]):
        return "C300"
    if pressure > rom[0x10197] or rpm > raw_value(rom, 0x10212, 2):
        return "B8A0"
    if pressure < rom[0x10196] and rpm < raw_value(rom, 0x10210, 2):
        return "B854"
    return "C2FA"


def verify_models(rom):
    comparisons = 0
    for rpm, angle, coolant, counter, blocked, mode in product(
        (991, 992, 2623, 2624, 3487, 3488, 5215, 5216),
        (143, 144, 148, 149, 255), (103, 104), (10692, 10693, 11792, 11793),
        (False, True), (False, True),
    ):
        expected = "CB3C"
        if 2624 <= rpm < 3488 and 10693 <= counter <= 11792:
            expected = "CB2A"
        if rpm < 992 or angle < (149 if rpm < 5216 else 144) or coolant < 104 or blocked:
            expected = "CB50"
        if mode:
            expected = "CB60"
        assert cab8_path(rom, rpm, angle, coolant, counter, blocked, mode) == expected
        comparisons += 1

    for pressure, rpm, coolant, intake in product(
        (109, 110, 139, 140, 141, 239, 240), (1399, 1400, 1599, 1600, 1601, 5999, 6000),
        (157, 158), (183, 184),
    ):
        expected = "C300"
        if coolant == 158 and intake == 183 and pressure < 240 and rpm < 6000:
            expected = "C2FA"
            if pressure >= 141 or rpm >= 1601:
                expected = "B8A0"
            if pressure <= 109 and rpm <= 1399:
                expected = "B854"
        assert c12a_path(rom, pressure, rpm, coolant, intake) == expected
        comparisons += 1

    axis = rom[0x1091E:0x10924]
    for start_temp in range(256):
        expected = 91 if 88 <= start_temp < 184 else 104
        for offset in (0x11908, 0x1190E):
            threshold = discrete(axis, rom[offset:offset + 6], start_temp)
            assert threshold == expected
            assert [temp > threshold for temp in (expected - 1, expected, expected + 1)] == [False, False, True]
            comparisons += 3

    step = raw_value(rom, 0x10278, 2)
    for raw in range(256):
        target = 16 * raw
        state = 0
        for _ in range((target + step - 1) // step):
            state = min(target, state + step)
        assert state == target and (state >> 1) == 8 * raw
        for _ in range((target + step - 1) // step):
            state = max(0, state - step)
        assert state == 0
        comparisons += 1

    for state in range(0x10000):
        signed = state - 0x8000
        magnitude = ((abs(signed) * (255 << 8)) >> 16)
        shifted_product = -magnitude if signed < 0 else magnitude
        assert shifted_product == (-1 if signed < 0 else 1) * (abs(signed) * 255 // 256)
        comparisons += 1

    # BEC8 is direction-sensitive. Its upper and lower stops are not applied
    # symmetrically to the same update. BFD6 handles the return to neutral.
    lower = raw_value(rom, 0x10200, 2)
    upper = raw_value(rom, 0x101FE, 2)
    for address, scale, direction in ((0x117F0, 8, -1), (0x11830, 8, 1),
                                      (0x11870, 2, -1), (0x118B0, 2, 1)):
        for raw, state in product(rom[address:address + 64], (0, lower, 0x8000, upper, 0xFFFF)):
            step = raw * scale
            if direction < 0:
                saturated = max(0, state - step)
                result = max(lower, saturated)
                assert result == max(lower, state - step)
            else:
                saturated = min(0xFFFF, state + step)
                result = min(upper, saturated)
                assert result == min(upper, state + step)
            neutralized = (max(0x8000, result - step) if result > 0x8000
                           else min(0x8000, result + step))
            assert abs(neutralized - 0x8000) == max(0, abs(result - 0x8000) - step)
            comparisons += 1
    return comparisons


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for label, (start, stop) in CODE_SPANS.items():
        raw = reference[start:stop]
        assert all(image[start:stop] == raw for name, image in images.items() if name != OWN), label
        own_missing = []
        for address, expected in enumerate(raw, start):
            if images[OWN][address] != expected:
                assert images[OWN][address] == 0xFF, fmt(address)
                own_missing.append(fmt(address))
        spans[label] = {"range_exclusive": [fmt(start), fmt(stop)], "own_missing_offsets": own_missing,
                        "reference_sha256": hashlib.sha256(raw).hexdigest()}

    for address, expected in ANCHORS.items():
        raw = bytes.fromhex(expected)
        assert raw and reference[address:address + len(raw)] == raw, fmt(address)
    assert images[OWN][0x4DFE:0x4E02] == bytes.fromhex("F6F4FFFF")

    tables = {}
    for address, length in TABLE_SIZES.items():
        raw_images = {name: image[address:address + length] for name, image in images.items()}
        assert raw_images[OWN] == raw_images[REF], fmt(address)
        tables[fmt(address)] = {name: raw.hex(" ") for name, raw in raw_images.items()}
    for address in (0x10D87, 0x10DA0):
        assert {tables[fmt(address)][name] for name in images} == {" ".join(["ff"] * 25)}
    for address in (0x117F0, 0x11830, 0x11870, 0x118B0, 0x11908, 0x1190E):
        assert len(set(tables[fmt(address)].values())) == 1, fmt(address)

    constants = {fmt(address): {name: raw_value(image, address, width) for name, image in images.items()}
                 for width, addresses in ((1, BYTE_CONSTANTS), (2, WORD_CONSTANTS)) for address in addresses}
    listing = DISASSEMBLY.read_text(encoding="utf-8")
    lines_by_address = {line[:8]: line for line in listing.splitlines() if line[:8].isalnum()}
    instructions = {}
    for address, raw in ANCHORS.items():
        line = lines_by_address.get(f"{address:08X}", "")
        instructions[fmt(address)] = {"raw": raw, "listing": line if line[10:].startswith(raw) else None}
    report = {"source_sha256": source_hashes, "code_ranges": spans, "anchors": instructions,
              "constants": constants, "table_bytes": tables, "model_cases": verify_models(reference)}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors, {len(tables)} table/axis ranges, "
          f"{len(constants)} constants, {report['model_cases']} offline cases.")


if __name__ == "__main__":
    main()
