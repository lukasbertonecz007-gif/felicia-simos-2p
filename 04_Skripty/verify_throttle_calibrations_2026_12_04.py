"""Verify the Simos 2P throttle request, backup angle and actuator paths."""

import hashlib
import json

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value
from verify_phase_alternatives_2026_12_04 import blend, locate, slices


OUT = OUTPUT.parent / "RE_2026-12-04" / "rizeni_klapky_raw.json"
REF = "OK4326"
OWN = "own_5WP4326"
NEW_TABLES = ("10D35", "10D65", "10E70", "115A8", "115B8", "11914", "11E5C")
RANGES = {
    "fuel_path_and_conditioned_throttle_gain_flag": (0x482C, 0x484A, True),
    "fuel_history_flag_clear": (0x4C64, 0x4C74, False),
    "previous_filtered_MAP_axis_for_fuel": (0x41A6, 0x41D8, False),
    "warmup_timer_expiry": (0x42F8, 0x4306, True),
    "fuel_load_axis_producer": (0x4752, 0x4766, False),
    "throttle_actuator_initial_mode": (0x5220, 0x5246, False),
    "throttle_actuator_transition_to_measurement": (0x527C, 0x528A, False),
    "throttle_actuator_transition_to_control": (0x54A0, 0x54AA, False),
    "throttle_actuator_measurement_gate_clear": (0x5708, 0x5718, False),
    "enter_warmup_and_seed_modes": (0x7A1A, 0x7AA4, False),
    "sensor_classification_and_record_updates": (0x7F26, 0x8238, False),
    "foreground_start_gate": (0x8CB6, 0x8CCA, False),
    "temperature_reserve_use": (0x918A, 0x91BE, False),
    "pressure_offset_throttle_request_and_limits": (0x9348, 0x9514, False),
    "throttle_angle_target_and_fuel_axis_flag": (0x9514, 0x9640, False),
    "throttle_initial_values": (0x965E, 0x96AE, False),
    "throttle_step_exponent_selection": (0x9748, 0x982E, False),
    "pressure_reference_range": (0xC574, 0xC5FA, False),
    "normal_or_backup_throttle_input": (0xC840, 0xC8BE, False),
    "alternate_throttle_measurement_caller": (0xCA5E, 0xCAB8, False),
    "backup_throttle_load_lookup": (0xCC1E, 0xCD74, False),
    "angle_regulation_and_pwm_output": (0xD102, 0xD356, False),
    "start_and_history_flag_transfer": (0x151A2, 0x151B4, False),
    "warmup_flag_clear_on_diagnostic_state": (0x152C2, 0x152DA, False),
    "periodic_calibration_dispatch": (0x15584, 0x1559C, False),
    "temperature_selection_stock_variant": (0x156FC, 0x157CE, False),
    "temperature_weight_e26e_refresh": (0x15962, 0x1597A, False),
    "pressure_reference_direct_copy": (0x16D80, 0x16D98, False),
    "capture_start_gate": (0x17018, 0x1702C, False),
    "alternate_mode_selector": (0x18222, 0x1822C, False),
    "warmup_duration_timer_callback": (0x1860E, 0x18612, False),
    "throttle_foreground_event_pointers": (0x18666, 0x18682, False),
    "capture_start_gate_event_pointer": (0x18692, 0x18696, False),
    "throttle_input_and_actuation_events": (0x186CE, 0x186D6, False),
    "unsigned_fractional_filter": (0x1C214, 0x1C22E, False),
}
ANCHORS = {
    0x41B2: "8A1707B0", 0x41C8: "C2FD1BE0", 0x42F8: "6E11", 0x475E: "DA0160C1",
    0x4844: "1F1B", 0x4C66: "1E1B", 0x523A: "9F01", 0x5282: "9E01",
    0x54A4: "9F01", 0x5714: "9E01", 0x7A46: "3F0B", 0x7A54: "43F85301",
    0x7A78: "F6F402F7", 0x7A80: "6F11", 0x7F2C: "F6F42AFD", 0x7F6E: "6E15",
    0x7FF4: "6F15", 0x81BA: "F6F42AFD", 0x81C2: "B98C", 0x81FE: "6F15", 0x8224: "B98C",
    0x8CBA: "4F26", 0x8CC4: "4E26", 0x9192: "9A110560", 0x919A: "F6F59EE0",
    0x91B6: "F6F49EE0", 0x9364: "DA01DEC3", 0x936C: "F6F4A4E0", 0x937A: "8A260240",
    0x93CE: "DA0146BF", 0x940C: "DA01DEC3", 0x9420: "1C24", 0x942A: "F68F9CE0",
    0x9478: "DA01BCC0", 0x9480: "1C14", 0x948A: "F68F94E0", 0x9498: "DA0146BF",
    0x94A4: "9A090600", 0x94CE: "DA01A8C3", 0x94D6: "F6F496E0", 0x94EA: "22F596E0",
    0x9500: "F6F598E0", 0x9506: "F68E96E0", 0x9524: "DA01C4C3", 0x9528: "F6F428E0",
    0x954A: "FD11", 0x95AA: "F6F424E0", 0x95C2: "F6F424E0", 0x95D2: "DA0114C2",
    0x962C: "BF17", 0x963E: "BE17", 0x968A: "F7F86EE2",
    0xC886: "8A244A30", 0xC8B2: "F7F875E2", 0xCA8E: "F7F875E2", 0xCC7E: "9A090210",
    0xCC9C: "E158", 0xCCAA: "E168", 0xCCD2: "DA00267F", 0xCCD6: "4A152463",
    0xCCF0: "F6F42AFD", 0xCD18: "DA01DEC3", 0xCD1C: "F7F875E2",
    0xD126: "F2FC24E0", 0xD134: "F6F44CE0", 0xD1F0: "F2FD0004", 0xD212: "F2FDFE03",
    0xD304: "F68E44E0", 0xD32A: "F21A0CFE", 0xD34C: "F21A0CFE",
    0x151A6: "4A1B0B13", 0x157C6: "DA01A8C3", 0x157CE: "F6F4A0E0",
    0x15972: "DA01A8C3", 0x15976: "F7F86EE2", 0x16D92: "F7FA5AE2",
    0x1701C: "4E26", 0x17024: "4F26", 0x1860E: "F8420000",
    0x18676: "168F0000", 0x1867E: "7A930000", 0x18692: "18700100",
    0x186CE: "40C80000", 0x186D2: "02D10000",
}
CONSTANTS = {
    0x1004D: (1, 128), 0x100B6: (1, 64), 0x100BB: (1, 5), 0x100C0: (1, 250),
    0x1014E: (1, 20), 0x1014F: (1, 0), 0x10177: (1, 213), 0x1019C: (1, 2),
    0x101E0: (1, 6), 0x101E5: (1, 4), 0x1027A: (2, 20), 0x1027C: (2, 1004),
    0x103A0: (2, 4096), 0x103C2: (2, 200), 0x103C4: (2, 219), 0x103C8: (1, 20),
    0x103CA: (2, 655), 0x103CE: (2, 4588), 0x103FE: (2, 0xF99A), 0x10400: (2, 1638),
}


def clip_u16(value):
    return max(0, min(65535, value))


def requested_angle(cells, axis, request):
    lower, upper, offset, width = locate(axis, request)
    return blend(cells[lower], cells[upper], offset, width)


def held_request(current, remembered, step):
    if not step or remembered <= current:
        return current, remembered, step
    trial = (remembered - step) & 0xFFFF
    if trial <= current:
        return current, remembered, 0
    return trial, trial, step


def select_actuator_target(map_angle, previous_byte, sensed_byte, active, stopped_or_fault,
                           cranking, closed):
    if not active:
        return None, previous_byte
    if stopped_or_fault:
        return 4096, previous_byte
    if cranking:
        return map_angle, previous_byte
    if closed:
        return map_angle, 0
    sensed_held = max(0, sensed_byte - 4)
    if sensed_byte * 256 > map_angle:
        return max(0, map_angle - 1024), sensed_held
    new_byte = max(previous_byte, sensed_held)
    return new_byte * 256, new_byte


def verify_uninterrupted_sensor_confirmation():
    # This models a fresh unchanged class, with FD2C.4 clear throughout.
    # Reaching 250 sets both the confirmation and the FD2A.5 record flag.
    count = 0
    confirmed = False
    for call in range(1, 51):
        count = min(250, count + 5)
        confirmed = confirmed or count == 250
        assert confirmed == (call == 50)

    # The healthy class takes one count per call. FD2A.5 permits clearing bit 6.
    for call in range(1, 251):
        count -= 1
        if count == 0:
            confirmed = False
        assert confirmed == (call < 250)


def verify_models(angle_table):
    cells = angle_table["cells_by_image"][REF]
    nodes = angle_table["axes"]["10A86"]["nodes"]
    assert [requested_angle(cells, nodes, node) for node in nodes] == cells
    last = -1
    for request in range(65536):
        angle = requested_angle(cells, nodes, request)
        assert last <= angle <= 13149
        last = angle

    assert clip_u16(4 * (4096 * 192 // 256)) == 12288
    assert clip_u16(4 * (4096 * 255 // 256)) == 16320
    assert clip_u16(4 * (65535 * 255 // 256)) == 65535
    assert clip_u16(2 * (10001 * 128 // 256)) == 10000
    assert held_request(9000, 10000, 768) == (9232, 9232, 768)
    assert held_request(9000, 9232, 768) == (9000, 9232, 0)
    assert held_request(16, 17, 256) == (65297, 65297, 256)
    assert select_actuator_target(4096, 12, 16, True, False, False, False) == (3072, 12)
    assert select_actuator_target(4095, 15, 16, True, False, False, False) == (3071, 12)
    assert select_actuator_target(1205, 15, 16, True, False, False, True) == (1205, 0)
    assert select_actuator_target(1205, 15, 16, True, True, False, True) == (4096, 15)
    assert select_actuator_target(1205, 15, 16, False, True, True, True) == (None, 15)
    verify_uninterrupted_sensor_confirmation()
    assert [code & 3 != 0 for code in (5, 6, 8)] == [True, True, False]
    assert abs(4096 - 0) * 655 // 65536 == 40
    return {"angle_inputs_checked": 65536, "throttle_gain_examples": [12288, 16320, 65535, 10000],
            "release_examples": [9232, 9000, 65297], "uninterrupted_classification_calls": [50, 250],
            "angle_test_word_values": cells}


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for label, (start, stop, allow_gap) in RANGES.items():
        data = reference[start:stop]
        assert all(image[start:stop] == data for key, image in images.items() if key != OWN), label
        missing = [address for address, expected in enumerate(data, start) if images[OWN][address] != expected]
        assert bool(missing) == allow_gap, label
        assert all(images[OWN][address] == 0xFF for address in missing), label
        spans[label] = {"range_exclusive": [fmt(start), fmt(stop)],
                        "reference_sha256": hashlib.sha256(data).hexdigest(),
                        "own_missing_ranges_exclusive": slices(missing)}
    for address, expected in ANCHORS.items():
        data = bytes.fromhex(expected)
        assert reference[address:address + len(data)] == data, fmt(address)
    for address, (width, expected) in CONSTANTS.items():
        assert all(raw_value(image, address, width) == expected for image in images.values()), fmt(address)
    warmup_threshold = {key: image[0x10153] for key, image in images.items()}
    assert warmup_threshold == {key: (251 if key == "TUN_5WP4352" else 84) for key in images}

    inventory = {row["offset"]: row for row in json.loads(
        (OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    tables = {}
    for address in NEW_TABLES:
        row = inventory[address]
        assert row["status"] == "plně ověřeno", address
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        width = 2 if row["encoding"] == "u16le" else 1
        cells = {key: [raw_value(image, i, width) for i in range(start, stop, width)]
                 for key, image in images.items()}
        changes = {key: [i for i, (a, b) in enumerate(zip(values, cells[REF])) if a != b]
                   for key, values in cells.items() if values != cells[REF]}
        expected = {"AC4329": [3, 4, 5, 6, 11, 12, 13, 14, 19, 20, 21]} if address == "10D35" else {}
        assert changes == expected, address
        axes = {}
        for axis in row["axis_readback"]:
            desc = int(axis["offset"], 16)
            data = bytes.fromhex(axis["raw_by_image"][REF])
            assert all(image[desc:desc + len(data)] == data for image in images.values()), (address, desc)
            axes[axis["offset"]] = {"raw": data.hex(" ")}
            if axis["offset"] == "10A86":
                axes[axis["offset"]]["nodes"] = [raw_value(reference, i, 2) for i in range(desc + 2, desc + len(data), 2)]
        tables[address] = {"cells_by_image": cells, "axes": axes, "changed_cells": changes}

    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "rom_constants": {fmt(address): value for address, (_, value) in CONSTANTS.items()},
              "warmup_iat_threshold_by_image": warmup_threshold,
              "tables_promoted": NEW_TABLES, "tables": tables, "model_cases": verify_models(tables["11E5C"])}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps(report["model_cases"]))


if __name__ == "__main__":
    main()
