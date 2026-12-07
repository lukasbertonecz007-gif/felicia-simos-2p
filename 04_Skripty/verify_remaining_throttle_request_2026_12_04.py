"""Verify the remaining throttle-command calibration paths against four Simos ROMs."""

import hashlib
import json

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value
from verify_phase_alternatives_2026_12_04 import blend, locate, slices


OUT = OUTPUT.parent / "RE_2026-12-04" / "zbyvajici_aktivni_raw.json"
REF = "OK4326"
OWN = "own_5WP4326"
NEW_TABLES = ("10D35", "10D65", "10E70", "115A8", "11914", "11E5C")
TABLE_AXES = {
    "10D35": (("109E0", (208, 420, 890)), ("10661", (24, 44, 64, 91, 117, 144, 177, 211))),
    "10D65": (("10683", (24, 51, 77, 104, 144, 184)),),
    "10E70": (("10673", (24, 44, 64, 91, 117, 171)),),
    "115A8": (("108F9", (25, 38, 75, 125)), ("108FE", (130, 140, 160, 190))),
    "11914": (("10661", (24, 44, 64, 91, 117, 144, 177, 211)),),
    "11E5C": (("10A86", (0, 6554, 13107, 19661, 26214, 32768, 49152, 65535)),),
}
EXPECTED_CELLS = {
    "10D65": (115, 119, 124, 128, 134, 141),
    "10E70": (0, 0, 0, 21, 16, 0),
    "11914": (1, 1, 1, 3, 5, 10, 15, 15),
    "11E5C": (0, 1205, 2411, 3616, 4821, 6215, 9862, 13149),
}
RANGES = {
    "e09a_variant_and_signed_sum": (0x937A, 0x93B4),
    "e094_component_sum": (0x93B4, 0x941C),
    "e09c_stock_gain_gate": (0x941C, 0x9438),
    "e094_build_and_e096_holder": (0x9438, 0x9514),
    "e094_to_e028_angle_map": (0x9514, 0x952C),
    "e024_target_selection_and_e026_slew": (0x952C, 0x9640),
    "idle_throttle_modifier_consumer": (0x91BA, 0x91C2),
    "idle_throttle_modifier_decay": (0x91A0, 0x91BA),
    "pressure_altitude_component": (0x9348, 0x937A),
    "low_load_pressure_reference_producer": (0xC574, 0xC5FA),
    "throttle_temperature_dispatch": (0x156FC, 0x15812),
    "intake_temperature_weight_refresh": (0x15962, 0x1597A),
    "discrete_map_and_temperature_helpers": (0x1C50A, 0x1C3A8),
    "interpolated_u8_helper": (0x1C3DE, 0x1C42C),
    "interpolated_u16_helper": (0x1C42C, 0x1C476),
    "saturating_unsigned_multiply": (0x1C0BC, 0x1C0DE),
    "saturating_double_and_blend_helpers": (0x1C010, 0x1C078),
    "throttle_pwm_consumer": (0xD102, 0xD356),
    "stock_variant_initialization": (0x17A98, 0x17AAA),
    "idle_temperature_variant_loaders": (0x5DD6, 0x5E3A),
    "temperature_dispatch_callers": (0x15584, 0x1559C),
    "temperature_weight_map_case": (0x1593A, 0x15976),
    "fd28_configuration_and_loader": (0x5E72, 0x5E86),
}
ANCHORS = {
    0x93A6: "F2FCA8E0", 0x93D2: "F6F49AE0", 0x9408: "E6FC350D",
    0x9418: "DA01BCC0", 0x9420: "1C24", 0x942A: "F68F9CE0",
    0x9472: "C2FD6EE2", 0x9478: "DA01BCC0", 0x9480: "1C14", 0x948A: "F68F94E0",
    0x9498: "DA0146BF", 0x94CE: "DA01A8C3", 0x94D6: "F6F496E0",
    0x94EA: "22F596E0", 0x9500: "F6F598E0", 0x9506: "F68E96E0",
    0x9518: "F2FD94E0", 0x9524: "DA01C4C3", 0x9528: "F6F428E0",
    0x954A: "FD11", 0x9558: "F6F424E0", 0x9594: "F6F424E0",
    0x95AA: "F6F424E0", 0x95D2: "DA0114C2", 0x95D6: "F6F426E0",
    0x91A0: "F2F49EE0", 0x91B6: "F6F49EE0", 0x91BA: "8A0C02B0",
    0x91BE: "EA004493", 0x935C: "DA0154C3", 0x9364: "DA01DEC3",
    0x936C: "F6F4A4E0", 0x9382: "9A0C0CF0", 0x93B4: "F2FC84E0",
    0x157C6: "DA01A8C3", 0x157CE: "F6F4A0E0", 0x15972: "DA01A8C3",
    0x15976: "F7F86EE2", 0xD134: "F6F44CE0", 0xD168: "E6FC8824", 0xD16C: "DA01C4C3",
    0xD244: "DA0142C0", 0x17A9E: "E6000400", 0x5E24: "C2F4BEE2",
    0x5E2E: "DA003260", 0x5E7C: "AF14", 0x18228: "1258",
    0x1595A: "DA01DEC3",
}
CONSTANTS = {
    0x1004C: (1, 7), 0x1004D: (1, 0x80), 0x1014E: (1, 20), 0x1014F: (1, 0),
    0x101E5: (1, 4), 0x103A0: (2, 4096), 0x103C2: (2, 200), 0x103C4: (2, 219),
    0x103C8: (1, 20), 0x103CA: (2, 655), 0x103CE: (2, 4588), 0x103FE: (2, 0xF99A),
}
AC_10D35_CHANGED = [3, 4, 5, 6, 11, 12, 13, 14, 19, 20, 21]


def interpolation(data, nodes, value):
    low, high, offset, width = locate(nodes, value)
    if low == high:
        return data[low]
    return blend(data[low], data[high], offset, width)


def bilinear(data, x_nodes, y_nodes, x_value, y_value):
    height, width = len(x_nodes), len(y_nodes)
    low_row, high_row, x_offset, x_step = locate(x_nodes, x_value)
    low_col, high_col, y_offset, y_step = locate(y_nodes, y_value)
    at_low = interpolation(data[low_row * width:(low_row + 1) * width], y_nodes, y_value)
    if high_row == low_row:
        return at_low
    at_high = interpolation(data[high_row * width:(high_row + 1) * width], y_nodes, y_value)
    return blend(at_low, at_high, x_offset, x_step)


def gain_e094(e094, gain):
    scaled = e094 * gain // 256
    return min(65535, scaled * 2)


def step_holder(current, old, step):
    if not step or old <= current:
        return current, old, step
    new = max(0, old - step)
    if new <= current:
        return current, old, 0
    return new, new, step


def verify_models(tables):
    catalog = tables
    temp = catalog["10D65"]["cells_by_image"][REF]
    assert [interpolation(temp, TABLE_AXES["10D65"][0][1], node) for node in TABLE_AXES["10D65"][0][1]] == temp
    e70 = catalog["10E70"]["cells_by_image"][REF]
    assert [interpolation(e70, TABLE_AXES["10E70"][0][1], node) for node in TABLE_AXES["10E70"][0][1]] == e70
    angle = catalog["11E5C"]["cells_by_image"][REF]
    axis = TABLE_AXES["11E5C"][0][1]
    for node, result in zip(axis, angle):
        assert interpolation(angle, axis, node) == result
    assert all(0 <= interpolation(angle, axis, request) <= max(angle) for request in range(65536))
    assert gain_e094(4096, 192) == 6144
    assert gain_e094(4096, 255) == 8160
    assert gain_e094(65535, 255) == 65535
    assert step_holder(9000, 10000, 768) == (9232, 9232, 768)
    assert step_holder(9000, 9232, 768) == (9000, 9232, 0)
    return {"11E5C_input_range_cases": 65536, "interpolated_node_cases": 20,
            "gain_examples": [6144, 8160, 65535], "step_holder_examples": [9232, 9000]}


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    ranges = {}
    for label, (start, stop) in RANGES.items():
        data = reference[start:stop]
        assert all(image[start:stop] == data for key, image in images.items() if key != OWN), label
        missing = [address for address, expected in enumerate(data, start) if images[OWN][address] != expected]
        assert not missing, label
        ranges[label] = {"range_exclusive": [fmt(start), fmt(stop)],
                         "sha256": hashlib.sha256(data).hexdigest(),
                         "own_missing_ranges": slices(missing)}
    for address, expected in ANCHORS.items():
        data = bytes.fromhex(expected)
        assert reference[address:address + len(data)] == data, fmt(address)
    for address, (width, expected) in CONSTANTS.items():
        assert all(raw_value(image, address, width) == expected for image in images.values()), fmt(address)

    inventory = {row["offset"]: row for row in json.loads(
        (OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    tables = {}
    for address in NEW_TABLES + ("11538",):
        row = inventory[address]
        begin, end = int(address, 16), int(row["byte_span_exclusive"], 16)
        size = 2 if row["encoding"] == "u16le" else 1
        cells = {key: [raw_value(image, pos, size) for pos in range(begin, end, size)]
                 for key, image in images.items()}
        changed = {key: [index for index, (left, right) in enumerate(zip(data, cells[REF])) if left != right]
                   for key, data in cells.items() if data != cells[REF]}
        expected = {"AC4329": AC_10D35_CHANGED} if address == "10D35" else {}
        assert changed == expected, address
        axes = {}
        for axis in row["axis_readback"]:
            pos = int(axis["offset"], 16)
            raw_axis = bytes.fromhex(axis["raw_by_image"][REF])
            assert all(image[pos:pos + len(raw_axis)] == raw_axis for image in images.values()), (address, pos)
            width_bytes = 2 if len(raw_axis) > 1 and raw_axis[1] == 0 else 1
            nodes = tuple(raw_value(reference, p, width_bytes) for p in range(pos + width_bytes,
                           pos + len(raw_axis), width_bytes))
            axes[axis["offset"]] = {"raw": raw_axis.hex(" "), "nodes": nodes}
        tables[address] = {"cells_by_image": cells, "axes_identical_all_four": axes, "changed_cells": changed}
    for address, expected in EXPECTED_CELLS.items():
        assert tables[address]["cells_by_image"][REF] == list(expected), address

    angle_data = tables["11E5C"]["cells_by_image"][REF]
    angle_result = {"nodes": list(TABLE_AXES["11E5C"][0][1]),
                    "cells": angle_data,
                    "maximum_programmed_angle_degrees": max(angle_data) / 512}
    report = {"source_sha256": source_hashes, "code_ranges_identical_all_four": ranges,
              "instruction_and_rom_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "rom_constants": {fmt(address): value for address, (_, value) in CONSTANTS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "11E5C_programmed_angle": angle_result,
              "model_cases": verify_models(tables)}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(ranges)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps(report["model_cases"]))


if __name__ == "__main__":
    main()
