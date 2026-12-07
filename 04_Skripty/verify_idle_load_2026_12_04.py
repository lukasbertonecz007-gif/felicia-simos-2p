"""Verify Simos 2P idle-load calibration and trace anchors against four ROMs."""

import hashlib
import json
from itertools import product

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value


OUT = OUTPUT.parent / "RE_2026-12-04" / "volnobeh_zatez_raw.json"
REF = "OK4326"
NEW_TABLES = (
    "10C60", "10D61", "10D75", "10E64", "10E6A", "113C2", "1148E", "11494",
    "1151A", "11580", "11598", "118F6", "118FC", "11902", "11AD4", "11B42",
)
RELATED_TABLES = ("10C2B", "11E18", "11E5C", "11488", "11514", "118F0")
RANGES = {
    "ac_flag_sampling_and_timer_state": (0x50DC, 0x51CE),
    "ac_timer_empty_callback": (0x51D0, 0x51D2),
    "configuration_and_e272": (0x5DD6, 0x5E3A),
    "closes_fd18_variant": (0x6032, 0x604E),
    "return_to_idle_spark_state": (0x788C, 0x78B0),
    "ac_callback_callsite": (0x7D14, 0x7D18),
    "weighted_spark_helper": (0x8328, 0x833A),
    "idle_spark_curve_and_ac_limit": (0x838E, 0x84A8),
    "idle_spark_clamps_and_request": (0x8742, 0x87E2),
    "idle_throttle_load_selector_and_ramp": (0x8F16, 0x9192),
    "ac_throttle_components_and_target": (0x91BA, 0x95DA),
    "load_inputs_and_saved_state": (0x9640, 0x965E),
    "scheduled_throttle_exponent_and_events": (0x9748, 0x98BC),
    "idle_speed_error_for_phase_correction": (0x9F64, 0xA060),
    "voltage_floor_gate": (0xA128, 0xA176),
    "battery_gain_to_controller": (0xD228, 0xD24A),
    "state_dispatch_coolant_timed_spark_weights_and_throttle_tables": (0x15584, 0x15812),
    "rotate_dispatch_index": (0x15992, 0x159A4),
    "debounced_ac_and_other_inputs": (0x17322, 0x173AE),
    "e000_counter": (0x1766A, 0x17682),
    "ac_timer_bank_decrement": (0x17830, 0x17882),
    "event_dispatch": (0x17A30, 0x17A60),
    "e2cf_dispatch_in_rom": (0x18222, 0x1822C),
    "ac_timer_bank_far_pointer": (0x185DC, 0x185E0),
    "event_map_throttle_and_spark": (0x18666, 0x186B2),
    "diagnostic_ac_and_compressor_bits": (0x19A06, 0x19A2A),
    "q16_and_division_helpers": (0x1C0BC, 0x1C0DE),
}
ANCHORS = {
    0x50F0: "4A0C0C5E", 0x50F4: "4A310C85", 0x5108: "9A0C3640",
    0x5128: "DA01C4C3", 0x512C: "F6F4EAF6", 0x5134: "0FEA", 0x513A: "F7F8DCE2",
    0x5158: "F7F8DBE2", 0x5166: "F2F4EAF6", 0x516C: "CF0C", 0x516E: "0EEA",
    0x51B0: "43F81701", 0x51BA: "F68EEAF6",
    0x51D0: "DB00", 0x5E0E: "5F0F", 0x6040: "FE0C",
    0x78AC: "0A0B0702", 0x7D14: "DA00DC50", 0x832C: "1BCD", 0x83B2: "9A172810", 0x83EC: "DA01DEC3",
    0x83F2: "C2FDC7E2", 0x8428: "DA01A8C3", 0x8438: "C2FDC9E2",
    0x8484: "C2F4DBE2", 0x8494: "0064", 0x84A2: "0064", 0x878A: "DA01A8C3",
    0x8798: "0064", 0x87DA: "F6F4E4E1",
    0x8F32: "DA01A8C3", 0x8F50: "DA01A8C3", 0x8F60: "66F45000",
    0x8F96: "DA016ABF", 0x9036: "F6F4B6E0", 0x913A: "4C75", 0x9164: "4C54",
    0x918E: "F6F484E0", 0x91BA: "8A0C02B0", 0x91DE: "DA01DEC3", 0x91F4: "F6F4CEE0",
    0x926A: "F6F4CEE0", 0x929C: "DA01DEC3", 0x92B6: "DA01CAC0",
    0x92C4: "F6F486E0", 0x92D8: "DA01A8C3", 0x92E4: "F6F4BEE0",
    0x933E: "F6F486E0", 0x93B4: "F2FC84E0", 0x9462: "F2FD86E0",
    0x9524: "DA01C4C3", 0x9528: "F6F428E0", 0x95AA: "F6F424E0",
    0x9640: "4A0C0C68", 0x9644: "4A0C0C49", 0x964C: "4A330C04",
    0x9654: "4A310C96", 0x9756: "F7F871E2", 0x982A: "F7F871E2",
    0x9F76: "22F502E0", 0xA02C: "DA011EC0", 0xA038: "F6F40CE0",
    0xA15C: "43F87C01", 0xD238: "DA01A8C3", 0x1559A: "9C04",
    0x15670: "DA01A8C3", 0x156D8: "DA01DEC3", 0x15720: "DA01A8C3",
    0x1579E: "DA01A8C3", 0x157AE: "DA01A8C3", 0x157F6: "DA01A8C3",
    0x15804: "DA01A8C3", 0x17374: "F6F462FD", 0x173A8: "F6F466FD",
    0x17852: "2891", 0x17864: "D44AC485", 0x185DC: "D0510000",
    0x18676: "168F0000", 0x1867E: "7A930000", 0x19A06: "9A0C0440", 0x19A16: "9A0C0550",
    0x1C0D0: "7BDD",
}
CONSTANTS = {
    0x1004C: 7, 0x1004D: 0x80, 0x100C7: 128, 0x100C8: 123, 0x100E8: 154,
    0x100F2: 45, 0x100F3: 61, 0x100F4: 20, 0x10117: 15, 0x1017C: 0, 0x101A7: 211,
    0x101CD: 102, 0x101CE: 5, 0x101CF: 2,
}


def spark_recovery(limit, hold):
    if limit < 128:
        if hold:
            return limit, hold - 1
        return min(128, limit + 2), hold
    return limit, hold


def slew_request(current, target, step, exponent):
    if not step:
        return target
    trial = (current + step * 2**exponent) & 0xFFFF
    if step > 0 and current < trial < target:
        return trial
    if step < 0 and target < trial < current:
        return trial
    return target


def ac_throttle_term(target, learned, weight, running_gain, transient):
    base = max(0, min(65535, target + learned))
    weighted = min(65535, base * weight // 16)
    return max(0, min(65535, (weighted * running_gain >> 16) + transient))


def verify_models():
    for cell, weight in product(range(256), repeat=2):
        byte = (((cell - 128) * weight + 0x8000) & 0xFFFF) >> 8
        assert byte == 128 + (cell - 128) * weight // 256
    state = (102, 5)
    samples = []
    for _ in range(18):
        state = spark_recovery(*state)
        samples.append(state[0])
    assert samples == [102] * 5 + list(range(104, 129, 2))
    assert slew_request(12544, 15360, 61, 6) == 15360
    assert slew_request(15360, 12544, -61, 6) == 12544
    assert slew_request(0, 15360, 61, 6) == 3904
    assert slew_request(65000, 65535, 61, 6) == 65535
    assert slew_request(100, 0, -61, 6) == 0
    assert slew_request(1000, 1000, 0, 8) == 1000
    assert ac_throttle_term(18 * 256, 0, 16, 32768, 26 * 256) == 8960
    assert ac_throttle_term(18 * 256, 0, 16, 65535, 0) == 4607
    return {"weighted_spark_cases": 65536, "throttle_slew_cases": 6,
            "ac_spark_recovery_limit": samples, "ac_throttle_examples": [8960, 4607]}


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
    for address, expected in CONSTANTS.items():
        assert all(image[address] == expected for image in images.values()), fmt(address)

    catalog = json.loads((OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))
    inventory = {row["offset"]: row for row in catalog["inventory"]}
    tables = {}
    for address in NEW_TABLES + RELATED_TABLES:
        row = inventory[address]
        if address in NEW_TABLES:
            assert row["status"] == "plně ověřeno", address
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        width = 2 if row["encoding"] == "u16le" else 1
        cells = {key: [raw_value(image, i, width) for i in range(start, stop, width)]
                 for key, image in images.items()}
        changed = {key: [i for i, (a, b) in enumerate(zip(values, cells[REF])) if a != b]
                   for key, values in cells.items() if values != cells[REF]}
        expected = {"10E64": {"AC4329": [2, 3]}, "1151A": {"AC4329": [2, 3, 4]}}.get(address, {})
        assert changed == expected, address
        axes = {}
        for axis in row["axis_readback"]:
            offset = int(axis["offset"], 16)
            data = bytes.fromhex(axis["raw_by_image"][REF])
            assert all(image[offset:offset + len(data)] == data for image in images.values()), (address, offset)
            axes[axis["offset"]] = data.hex(" ")
        tables[address] = {"cells": cells, "axes": axes, "changed_cells_from_OK4326": changed}
    assert tables["11B42"]["cells"][REF] == [10, 10, 5]
    assert tables["11598"]["cells"][REF] == [22, 18, 15, 12] * 4
    assert tables["11580"]["cells"][REF] == [16] * 16
    assert set(tables["10C2B"]["cells"][REF]) == {128}

    report = {"source_sha256": source_hashes, "code_ranges_identical_in_all_four": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "rom_constants": {fmt(address): value for address, value in CONSTANTS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "model_cases": verify_models()}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps(report["model_cases"]))


if __name__ == "__main__":
    main()
