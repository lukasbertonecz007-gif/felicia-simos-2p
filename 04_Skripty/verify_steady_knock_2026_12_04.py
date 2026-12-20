"""Verify the Simos 2P knock acquisition, threshold and phase-adaptation evidence."""

import hashlib
import json

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value


OUT = OUTPUT.parent / "RE_2026-12-04" / "klepani_ustalene_raw.json"
REF = "OK4326"
OWN = "own_5WP4326"
NEW_TABLES = (
    "10DB9", "10DC1", "10DD1", "1139A", "1140A", "115E8", "11628", "11668", "116A8",
    "116E8", "116EC", "116F0", "11730", "11770", "117B0", "11950", "11990", "11DA8", "12590",
)
VARIANT_TABLES = {"10DC1": 5, "10DD1": 4, "11950": 8, "11990": 8, "11DA8": 6}
RANGES = {
    "injected_adc_transfer_to_ram": (0x0C6C, 0x0CB8),
    "ssc_knock_command_transfer": (0x38B8, 0x393A),
    "cc12_window_adc_latch_and_command_slots": (0x3B64, 0x3F02),
    "cc15_to_cc12_read_window_math": (0x3F02, 0x3FA2),
    "option_and_knock_enable_flags": (0x5E3A, 0x5EAA),
    "phase_command_calls_knock": (0x87DA, 0x87E6),
    "knock_init": (0xA2CC, 0xA352),
    "held_coordinates_and_enable": (0xA352, 0xA426),
    "threshold_maps_and_hardware_settings": (0xA426, 0xA656),
    "background_filter": (0xA656, 0xA716),
    "decision_next_threshold_and_bin_transfer": (0xA716, 0xA98A),
    "slot_bounds_encoding_and_sync": (0xA98A, 0xAAD0),
    "learning_pressure_gate_and_counters": (0xAAD0, 0xAC0E),
    "phase_by_slot": (0xAC0E, 0xADAC),
    "mean_slot_state_and_global_bias": (0xADAC, 0xAE58),
    "thermal_weight_refresh_and_bias_gate": (0x15812, 0x158DC),
    "sample_phase_to_slot_ram": (0x16E88, 0x16EAA),
    "addat2_channel_15_and_destination": (0x18088, 0x1808C),
    "ssc_command_format_words": (0x180F8, 0x18102),
    "slot_selector_tables": (0x18127, 0x1812D),
    "thermal_lookup_dispatch_pointers": (0x18222, 0x1822C),
    "mean_slot_state_event_pointer": (0x186BA, 0x186BE),
    "background_filter_helper": (0x1C214, 0x1C22E),
}
REFERENCE_ONLY_ALLOWED = {"ssc_knock_command_transfer", "cc12_window_adc_latch_and_command_slots",
                          "cc15_to_cc12_read_window_math"}
ANCHORS = {
    0x0C74: "F2F1A0F0", 0x0C7C: "B810",
    0x38C2: "E6F061F8", 0x38F8: "6147", 0x38FA: "7146", 0x38FE: "C5F4B0F0",
    0x390C: "F3F5B2F0", 0x3920: "46F10281", 0x3C5C: "F2F1B8F6",
    0x3C62: "F7F21FF8", 0x3C76: "2164", 0x3C9E: "F7F265F8",
    0x3F2E: "7B11", 0x3F4E: "F6F198FE", 0x3F7A: "F2F10CFE", 0x3F88: "1B13",
    0x5E44: "CF14", 0x87E2: "DA0052A3", 0xA352: "8860", 0xA390: "F7F8E1E2", 0xA3BE: "F7F8E2E2",
    0xA3F0: "2F0E", 0xA40E: "DA0132C5", 0xA41A: "DA0132C5", 0xA426: "A40080F6",
    0xA458: "DA014AC5", 0xA464: "DA014AC5", 0xA49A: "F3F87EF6", 0xA4B2: "DA014AC5",
    0xA4BE: "DA014AC5", 0xA4DC: "DA014AC5", 0xA4E8: "DA014AC5", 0xA572: "DA014AC5",
    0xA57E: "DA014AC5", 0xA596: "DA0132C5", 0xA5AE: "DA014AC5", 0xA5BA: "DA014AC5",
    0xA5D2: "DA0132C5", 0xA6CE: "DA0114C2", 0xA758: "DA013EC5", 0xA78A: "8D27",
    0xA7A8: "5C88", 0xA7B2: "5C88", 0xA7E8: "0074", 0xA82A: "DA0132C5",
    0xA82E: "D08D", 0xA83C: "1B49", 0xA842: "7C54", 0xA868: "E485F0E2",
    0xA8BE: "FD08", 0xA956: "C2FDDFE2", 0xA9A4: "02F78C02", 0xAA28: "DA01DEC3",
    0xAA32: "DA002883", 0xAA64: "4078", 0xAA72: "E485E9E2", 0xAA94: "C474F8E1",
    0xAB20: "DA0132C5", 0xAB7E: "2981", 0xABD2: "0981", 0xAC0A: "E4850040",
    0xAC80: "DA01A8C3", 0xAD18: "F7F872F8", 0xADCE: "F7F8D2E2",
    0x158BE: "DA01A8C3", 0x158C2: "F7F8EDE2", 0x158D6: "9F22", 0x16E9E: "F7F680F6",
    0x18088: "00F0B8F6", 0x180F8: "E01F403F003F803FC01F", 0x18228: "1258",
    0x186BA: "ACAD0000",
}
CONSTANTS = {
    0x1004D: (1, 128), 0x1004F: (1, 8), 0x100C6: (1, 39), 0x100C9: (1, 0),
    0x100CA: (1, 115), 0x100CB: (1, 35), 0x100F0: (1, 2), 0x10105: (1, 224),
    0x10107: (1, 223), 0x1019D: (1, 6),
    0x101D2: (1, 11), 0x101D3: (1, 16), 0x1028C: (2, 7949),
    0x103B0: (2, 5), 0x103B2: (2, 10), 0x103D0: (2, 0x0555), 0x103D2: (2, 0x0555),
}


def blocks(offsets):
    ranges = []
    for offset in offsets:
        if ranges and ranges[-1][1] == offset:
            ranges[-1][1] += 1
        else:
            ranges.append([offset, offset + 1])
    return [[fmt(start), fmt(stop)] for start, stop in ranges]


def clamp_byte(value):
    return max(0, min(255, value))


def knock_threshold(background, signed_trim, load_factor):
    return clamp_byte(clamp_byte(max(35, background) + signed_trim) * load_factor // 32)


def accepted_slot_word(candidate, mean, lower_bound):
    lower_from_mean = max(0, (mean - 11) * 256)
    upper_from_mean = min(65535, (mean + 16) * 256)
    return max(min(candidate, upper_from_mean), lower_from_mean, lower_bound)


def learn_towards_slot(learned, active):
    return learned + (active > learned) - (active < learned)


def verify_models():
    assert knock_threshold(56, -3, 52) == 86
    assert knock_threshold(20, -3, 48) == 48
    assert accepted_slot_word(0, 100, 80 << 8) == 89 << 8
    assert accepted_slot_word(128 << 8, 100, 80 << 8) == 116 << 8
    assert accepted_slot_word(100 << 8, 100, 110 << 8) == 110 << 8
    assert (max(0, 0x8000 - 4 * 256) >> 8) == 124
    assert (124 * 256 + 60) >> 8 == 124
    assert (127 * 256 + 60) >> 8 == 127
    assert not any(223 < temperature < 224 for temperature in range(256))
    assert [learn_towards_slot(100, active) for active in (99, 100, 101)] == [99, 100, 101]
    tick = 3002 // 30
    assert (3 * tick, (7 - 3) * tick, 7 * tick) == (300, 400, 700)
    assert [((value & mask) | command)
            for value, (command, mask) in zip((3, 42, 42, 13, 8),
                                               ((0xE0, 31), (0x40, 63), (0, 63), (0x80, 63), (0xC0, 31)))] == [
                                                   0xE3, 0x6A, 0x2A, 0x8D, 0xC8]
    return {"steady_threshold_examples": [86, 48], "phase_word_example": [32768, 31744, 31804],
            "cc12_example_counts": [300, 400, 700], "hip9010_command_example": "E3 6A 2A 8D C8"}


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for label, (start, stop) in RANGES.items():
        data = reference[start:stop]
        assert all(image[start:stop] == data for key, image in images.items() if key != OWN), label
        missing = [address for address, expected in enumerate(data, start) if images[OWN][address] != expected]
        assert not missing or label in REFERENCE_ONLY_ALLOWED, label
        assert all(images[OWN][address] == 0xFF for address in missing), label
        spans[label] = {"range_exclusive": [fmt(start), fmt(stop)],
                        "reference_sha256": hashlib.sha256(data).hexdigest(),
                        "own_missing_ranges_exclusive": blocks(missing)}
    for address, expected in ANCHORS.items():
        data = bytes.fromhex(expected)
        assert reference[address:address + len(data)] == data, fmt(address)
    for address, (width, expected) in CONSTANTS.items():
        assert all(raw_value(image, address, width) == expected for image in images.values()), fmt(address)

    inventory = {row["offset"]: row for row in json.loads(
        (OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    tables = {}
    for address in NEW_TABLES + ("125A6",):
        row = inventory[address]
        assert row["status"] == "plně ověřeno", address
        if address == "125A6":
            # The later audit resolved the selector. Keep this report's historical
            # NEW_TABLES unchanged and check the new evidence in the live inventory.
            assert "../RE_2026-12-15/volba_125A6_a_adaptace.md" in row["evidence"]
            assert "1820C/184E8" in row["selection_and_corrections"]
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        width = 2 if row["encoding"] == "u16le" else 1
        cells = {key: [raw_value(image, i, width) for i in range(start, stop, width)]
                 for key, image in images.items()}
        changes = {key: [i for i, (a, b) in enumerate(zip(values, cells[REF])) if a != b]
                   for key, values in cells.items() if values != cells[REF]}
        expected = {"TUN_5WP4352": VARIANT_TABLES[address]} if address in VARIANT_TABLES else {}
        assert {key: len(indices) for key, indices in changes.items()} == expected, address
        axes = {}
        for axis in row["axis_readback"]:
            offset = int(axis["offset"], 16)
            data = bytes.fromhex(axis["raw_by_image"][REF])
            assert all(image[offset:offset + len(data)] == data for image in images.values()), (address, offset)
            axes[axis["offset"]] = data.hex(" ")
        tables[address] = {"cells_by_image": cells, "axis_bytes_identical_all_four": axes, "changed_cells": changes}
    for address, values in (("1139A", [85] * 32), ("116E8", [42, 52, 56, 56]),
                            ("116EC", [42, 52, 56, 56]), ("125A6", [247, 247, 242, 242])):
        assert tables[address]["cells_by_image"][REF] == values, address

    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "rom_constants": {fmt(address): value for address, (_, value) in CONSTANTS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "model_cases": verify_models()}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps(report["model_cases"]))


if __name__ == "__main__":
    main()
