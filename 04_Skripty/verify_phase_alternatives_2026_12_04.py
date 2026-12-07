"""Verify the two active alternate Simos 2P phase lookups and their source gaps."""

import hashlib
import json

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt


OUT = OUTPUT.parent / "RE_2026-12-04" / "zbyvajici_kalibrace_raw.json"
REF = "OK4326"
OWN = "own_5WP4326"
NEW_TABLES = ("10FB6", "10FBE")
AXES = {
    "10FB6": ((0x10A98, 2, (512, 704, 850, 1216)), (0x10772, 1, (144, 171))),
    "10FBE": ((0x10AA2, 2, (416, 736)), (0x10775, 1, (24, 44, 64, 91, 117, 144, 177, 211))),
}
CELLS = {
    "10FB6": (124, 118, 124, 118, 124, 118, 124, 118),
    "10FBE": (123, 123, 120, 118, 118, 118, 118, 118, 133, 130, 124, 112, 105, 104, 104, 104),
}
RANGES = {
    "phase_base_entry": (0x4110, 0x4140, True),
    "alternate_table_selector": (0x41EC, 0x4200, False),
    "alternate_lookup_calls": (0x4200, 0x4240, True),
    "mode_2_copy_and_common_ff_limit": (0x4240, 0x4244, False),
    "normal_map_selection": (0x4244, 0x4266, False),
    "clamp_and_store_e2c4": (0x42D2, 0x42F8, False),
    "cranking_mode_1_setup": (0x737C, 0x738C, False),
    "mode_1_reselection_low_speed": (0x754A, 0x7562, False),
    "mode_2_for_closed_throttle": (0x75CA, 0x75F0, False),
    "mode_2_on_release": (0x78A8, 0x78B8, False),
    "mode_2_after_cranking": (0x7A1A, 0x7A42, False),
    "phase_event_consumer_and_mode_2": (0x8390, 0x84A8, False),
    "phase_command_clamp_and_handlers": (0x8742, 0x87E6, False),
    "unconfirmed_compare_table_lookups": (0x87F2, 0x8836, False),
    "mode_1_phase_shortcut_checks": (0x8836, 0x8872, False),
    "alternate_compare_period_cc25": (0x2632, 0x2644, False),
    "alternate_compare_period_cc25_second_pair": (0x267A, 0x268A, False),
    "cc5_repeat_pulse_compare": (0x364A, 0x368A, False),
    "cc4_repeat_pulse_compare": (0x379A, 0x37DA, True),
    "phase_callback_dispatch_callsite": (0x151EA, 0x151EE, False),
    "priority_queue_table_base_and_gate": (0x179D0, 0x17A00, False),
    "default_data_page_mapping": (0x17AA6, 0x17AAA, False),
    "priority_slot_1_callback": (0x18576, 0x1857A, False),
    "priority_slot_1_clear_mask": (0x1870C, 0x1870E, False),
    "one_word_and_byte_axis_helpers": (0x1C2B4, 0x1C302, False),
    "second_byte_axis": (0x1C354, 0x1C3A8, False),
    "bilinear_u8_helper": (0x1C3DE, 0x1C42C, False),
    "signed_difference_interpolation_helpers": (0x1C476, 0x1C4BA, False),
}
ANCHORS = {
    0x263E: "F6F466F7", 0x2686: "F6F466F7", 0x3662: "C2F371F8", 0x37B2: "C2F371F8",
    0x41EC: "F2F416FD", 0x41F4: "2D03", 0x41F8: "2D13",
    0x4218: "DA01DEC3", 0x423C: "DA01DEC3", 0x4240: "C086",
    0x4260: "DA01DEC3", 0x42EA: "F7FCC4E2", 0x737C: "0A093F02", 0x7380: "0A0B0701",
    0x7558: "0A0B0701", 0x75E0: "0A0B0702", 0x78AC: "0A0B0702", 0x7A36: "0A0B0702",
    0x839A: "C2F6C4E2", 0x83A8: "EA204287", 0x83AE: "EA30A884",
    0x8448: "F3F8DBE2", 0x87DA: "F6F4E4E1", 0x882C: "DA014AC5",
    0x8842: "8A090B10", 0x885C: "F2F9E4E1", 0x151EA: "DA001041",
    0x179D0: "2B49", 0x179EA: "D44A7285", 0x179F6: "F2F454FD", 0x17AA6: "E6020600",
    0x18576: "F2870000", 0x1870C: "FFBF", 0x1C3E6: "1BA1", 0x1C426: "DA0176C4",
    0x1C486: "7BBB", 0x1C4A8: "7BBB",
}


def slices(offsets):
    intervals = []
    for offset in offsets:
        if intervals and intervals[-1][1] == offset:
            intervals[-1][1] += 1
        else:
            intervals.append([offset, offset + 1])
    return [[fmt(start), fmt(stop)] for start, stop in intervals]


def blend(lower, upper, offset, width):
    difference = upper - lower
    change = abs(difference) * offset // width
    return lower - change if difference < 0 else lower + change


def locate(nodes, value):
    if value <= nodes[0]:
        return 0, 0, 0, 1
    for index, upper in enumerate(nodes[1:], 1):
        if value < upper:
            lower = nodes[index - 1]
            return index - 1, index, value - lower, upper - lower
    last = len(nodes) - 1
    return last, last, 0, 1


def table_value(address, rpm, temperature):
    x_nodes = AXES[address][0][2]
    y_nodes = AXES[address][1][2]
    low_row, high_row, x_offset, x_width = locate(x_nodes, rpm)
    low_col, high_col, y_offset, y_width = locate(y_nodes, temperature)
    stride = len(y_nodes)
    cells = CELLS[address]
    lower = blend(cells[low_row * stride + low_col], cells[low_row * stride + high_col], y_offset, y_width)
    upper = blend(cells[high_row * stride + low_col], cells[high_row * stride + high_col], y_offset, y_width)
    return blend(lower, upper, x_offset, x_width)


def verify_models():
    cases = 0
    for address in NEW_TABLES:
        x_nodes, y_nodes = (axis[2] for axis in AXES[address])
        for row, rpm in enumerate(x_nodes):
            for col, temperature in enumerate(y_nodes):
                assert table_value(address, rpm, temperature) == CELLS[address][row * len(y_nodes) + col]
                cases += 1
        for rpm in (0, 65535, *x_nodes):
            for temperature in range(256):
                result = table_value(address, rpm, temperature)
                assert min(CELLS[address]) <= result <= max(CELLS[address])
                cases += 1
    assert table_value("10FBE", 560, 77) == 120
    assert table_value("10FBE", 416, 0) == 123
    assert table_value("10FBE", 65535, 255) == 104
    assert table_value("10FB6", 850, 157) == 122
    assert table_value("10FB6", 0, 255) == 118
    return {"node_and_range_cases": cases, "example_e2c4": {"10FBE_rpm560_temp77": 120,
                                                           "10FB6_rpm850_temp157": 122}}


def pattern_offsets(image, raw):
    offsets = []
    start = image.find(raw)
    while start != -1:
        offsets.append(fmt(start))
        start = image.find(raw, start + 1)
    return offsets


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

    tables = {}
    for address in NEW_TABLES:
        start = int(address, 16)
        cells = CELLS[address]
        assert all(image[start:start + len(cells)] == bytes(cells) for image in images.values()), address
        axes = {}
        for offset, width, nodes in AXES[address]:
            expected = len(nodes).to_bytes(width, "little") + b"".join(node.to_bytes(width, "little") for node in nodes)
            assert all(image[offset:offset + len(expected)] == expected for image in images.values()), fmt(offset)
            axes[fmt(offset)] = {"width_bytes": width, "nodes": nodes}
        tables[address] = {"axes_identical_all_four": axes, "cells_identical_all_four": cells}
    fd54 = {key: {"word_address_bytes": pattern_offsets(image, b"\x54\xFD"),
                  "direct_bset_2a_bit_14": pattern_offsets(image, b"\xEF\x2A")}
            for key, image in images.items()}
    assert all(not probes["direct_bset_2a_bit_14"] for probes in fd54.values())
    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "fd54_pattern_checks": fd54,
              "model_cases": verify_models()}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps(report["model_cases"]))


if __name__ == "__main__":
    main()
