"""Verify Simos 2P throttle-motion and phase-control calibration from four ROM images."""

import hashlib
import json
from itertools import product

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value


OUT = OUTPUT.parent / "RE_2026-12-04" / "prechod_klapky_raw.json"
REF = "OK4326"
NEW_TABLES = (
    "10D18", "10D1C", "10D20", "10E54", "110F2", "1113E", "11520",
    "1191C", "1194C", "11AC8", "11B02", "11B0A", "121CC",
)
RELATED_TABLES = ("10FA8", "11406", "11538")
RANGES = {
    "pressure_threshold_for_alternate_phase": (0x7604, 0x7662),
    "request_for_alternate_phase_branch": (0x76FC, 0x7774),
    "throttle_opens_from_other_operating_state": (0x7820, 0x7838),
    "biased_phase_times_weight": (0x8328, 0x833A),
    "fast_and_small_opening_phase_contributions": (0x84A8, 0x86B6),
    "alternate_phase_table_and_base_clamps": (0x86B6, 0x8756),
    "publish_phase_and_call_consumers": (0x87D6, 0x87E6),
    "pulse_helper_candidate": (0x87F2, 0x8836),
    "phase_command_priority_gates": (0x8836, 0x88E4),
    "phase_slew_and_output_limits": (0x88E4, 0x8CB6),
    "filtered_knock_coordinates_and_enable": (0xA352, 0xA426),
    "throttle_transient_knock_filter": (0xA656, 0xA6FC),
    "knock_threshold_comparison_and_decrement": (0xA768, 0xA7DA),
    "filtered_signal_use_in_knock_threshold": (0xA806, 0xA86E),
    "dynamic_knock_flag_consumer": (0xAAF0, 0xAB3E),
    "phase_applied_to_slots": (0xAC0E, 0xAD9E),
    "throttle_and_difference_history_shift": (0xC840, 0xC88E),
    "weighted_positive_throttle_change": (0xC950, 0xC9EE),
    "throttle_transient_flag_decision": (0xCAB8, 0xCBFC),
    "throttle_transient_flag_event_order": (0x15160, 0x151E2),
    "acceleration_signal_producer": (0x16F2A, 0x1700E),
    "timer_bank_decrement": (0x17848, 0x17882),
    "fast_opening_timer_far_pointer": (0x185E8, 0x185EC),
    "phase_callback_event_pointer": (0x186AA, 0x186B2),
    "throttle_sampling_event_pointer": (0x186CE, 0x186D2),
    "unsigned_fractional_filter": (0x1C214, 0x1C22E),
}
ANCHORS = {
    0x763E: "DA01A8C3", 0x7642: "43F819E0", 0x7652: "3F0D", 0x7764: "5F21",
    0x7830: "E6F40020", 0x7834: "F6F414FD",
    0x8326: "DB00", 0x832C: "1BCD", 0x84FE: "8A090230", 0x8562: "9A191D60",
    0x8590: "DA01A8C3", 0x859C: "F6F4F0F6", 0x85C0: "DA01DEC3", 0x85D6: "DA0132C5",
    0x85F8: "DA0132C5", 0x8610: "1E21", 0x8632: "F6F4F0F6", 0x8640: "DA002883",
    0x864E: "0067", 0x868A: "DA0132C5", 0x8698: "0064", 0x86AE: "0A215800",
    0x8718: "DA01A8C3", 0x87DA: "F6F4E4E1", 0x87DE: "DA003688", 0x87E2: "DA0052A3",
    0x882C: "DA014AC5", 0x89E2: "9A192470", 0x8A06: "DA014AC5", 0x8A20: "0A215810",
    0x8A6A: "DA013EC5", 0x8AA4: "DA01C4C3", 0x8ADC: "DA0110C0", 0x8B1A: "DA013EC5",
    0x8C36: "F6F5EAE1", 0x8C7C: "F6F9E8E1", 0xA688: "DA0132C5", 0xA6A8: "F7F8E3E2",
    0xA6CE: "DA0114C2", 0xA6D8: "C445F0E1", 0xA78C: "8A212510", 0xA846: "9A0E0790",
    0xAAF0: "8A0E2480",
    0xC95E: "F7F87AE2", 0xC9BC: "F7F87EE2", 0xC9D4: "5C29", 0xCABE: "0A19E100",
    0xCB72: "7F19", 0xCBA6: "DA0132C5", 0xCBB0: "6F19", 0xCBBE: "4F19",
    0xCBE0: "DA0132C5", 0xCBEA: "5F19", 0xCBF0: "DA0132C5", 0xCBF4: "F7F8E3E2",
    0x151B8: "DA00B8CA", 0x151DE: "4E11",
    0x1700A: "F7F84FE2", 0x17864: "D44AC485", 0x185E8: "26830000",
    0x186AA: "60510100", 0x186AE: "90830000", 0x186CE: "40C80000",
    0x1C218: "1BED", 0x1C226: "22FC0CFE",
}
CONSTANTS = {
    0x100B9: (1, 4), 0x100BA: (1, 255), 0x100C6: (1, 39), 0x100CA: (1, 115), 0x100CC: (1, 11),
    0x100CD: (1, 51), 0x100F0: (1, 2), 0x10112: (1, 117), 0x10142: (1, 117), 0x1018F: (1, 255),
    0x101DF: (1, 3), 0x103B6: (2, 15), 0x103B8: (2, 30),
}


def opening_signal(newest, previous, older, oldest):
    short = min(255, 2 * (newest + previous))
    long = min(255, newest + previous + older + oldest)
    if long > 1 and long >= short:
        return long
    if newest > 1 and previous > 1:
        return min(255, 4 * newest)
    return 0


def biased_weight(value, weight):
    return 128 + (value - 128) * weight // 256


def towards_target(previous, target, step):
    if previous < target:
        return min(target, previous + step)
    return max(target, previous - step)


def verify_models():
    for cell, weight in product(range(256), repeat=2):
        assert ((((cell - 128) * weight + 0x8000) & 0xFFFF) >> 8) == biased_weight(cell, weight)
    assert opening_signal(3, 0, 0, 0) == 0
    assert opening_signal(2, 2, 0, 0) == 8
    assert opening_signal(2, 2, 2, 2) == 8
    assert opening_signal(4, 2, 0, 0) == 16
    assert opening_signal(64, 64, 0, 0) == 255
    assert opening_signal(0, 0, 2, 2) == 4
    intake = biased_weight(28, 255)
    coolant = biased_weight(intake, 236)
    pressure = biased_weight(coolant, 128)
    assert [intake, coolant, pressure, pressure - 128] == [28, 35, 81, -47]
    assert towards_target(20480, 23040, 341) == 20821
    assert towards_target(22800, 23040, 341) == 23040
    assert towards_target(23600, 23040, 341) == 23259
    assert towards_target(23200, 23040, 341) == 23040
    assert (25600 * 51 >> 8) == 5100
    assert (25600 * 11 >> 8) == 1100
    assert min(255, 160 * 39 // 32) == 195
    assert min(255, 220 * 39 // 32) == 255
    return {"biased_weight_pairs": 65536, "opening_history_cases": 6, "phase_slew_cases": 4,
            "phase_sample_stages": [intake, coolant, pressure, pressure - 128],
            "knock_filter_word_steps_for_difference_25600": [1100, 5100]}


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for label, (start, stop) in RANGES.items():
        data = reference[start:stop]
        assert all(image[start:stop] == data for image in images.values()), label
        spans[label] = {"range_exclusive": [fmt(start), fmt(stop)], "sha256": hashlib.sha256(data).hexdigest()}
    for address, expected in ANCHORS.items():
        data = bytes.fromhex(expected)
        assert reference[address:address + len(data)] == data, fmt(address)
    for address, (width, expected) in CONSTANTS.items():
        assert all(raw_value(image, address, width) == expected for image in images.values()), fmt(address)

    inventory = {row["offset"]: row for row in json.loads(
        (OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    tables = {}
    for address in NEW_TABLES + RELATED_TABLES:
        row = inventory[address]
        if address in NEW_TABLES:
            assert row["status"] == "plně ověřeno", address
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        width = 2 if row["encoding"] == "u16le" else 1
        cells = [raw_value(reference, i, width) for i in range(start, stop, width)]
        assert all(image[start:stop] == reference[start:stop] for image in images.values()), address
        axes = {}
        for axis in row["axis_readback"]:
            offset = int(axis["offset"], 16)
            data = bytes.fromhex(axis["raw_by_image"][REF])
            assert all(image[offset:offset + len(data)] == data for image in images.values()), (address, offset)
            axes[axis["offset"]] = data.hex(" ")
        tables[address] = {"cells_identical_all_four": cells, "axis_bytes_identical_all_four": axes}
    for address, cells in (("10D18", [18, 19, 21, 255]), ("10D1C", [5, 7, 13, 21]),
                           ("10D20", [36, 30, 24, 12]), ("10E54", [9] * 10 + [13] * 6),
                           ("110F2", [255, 255, 255, 172]), ("1113E", [26, 77, 128, 236]),
                           ("1194C", [255, 128, 102, 92]), ("11AC8", [117] * 2 + [112] * 6),
                           ("11B02", [6827, 3413, 1366, 683]), ("11B0A", [341, 683, 683, 683]),
                           ("10FA8", [255] * 6)):
        assert tables[address]["cells_identical_all_four"] == cells, address

    report = {"source_sha256": source_hashes, "code_ranges_identical_all_four": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "rom_constants": {fmt(address): value for address, (_, value) in CONSTANTS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "model_cases": verify_models()}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps(report["model_cases"]))


if __name__ == "__main__":
    main()
