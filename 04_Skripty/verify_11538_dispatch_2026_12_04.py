"""Verify capture-to-callback dispatch and compare use of Simos 2P table 11538."""

import hashlib
import json
from bisect import bisect_right

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value
from verify_phase_alternatives_2026_12_04 import pattern_offsets, slices


OUT = OUTPUT.parent / "RE_2026-12-04" / "casovani_11538_raw.json"
REF = "OK4326"
OWN = "own_5WP4326"
ADDRESS = "11538"
PERIOD_NODES = (2560, 3200, 5760, 9985, 12545, 14975, 22528, 32640)
COOLANT_NODES = (17, 24, 31, 37, 44, 51)
CELLS = (
    (44, 44, 44, 44, 44, 36),
    (53, 53, 53, 53, 44, 36),
    (62, 62, 62, 53, 53, 36),
    (71, 71, 62, 53, 53, 36),
    (62, 62, 53, 53, 53, 36),
    (53, 53, 51, 44, 44, 36),
    (44, 44, 44, 44, 44, 36),
    (44, 44, 44, 44, 44, 36),
)
RANGES = {
    "cc15_irq_vector": (0x007C, 0x0080),
    "trap_60_and_61_vectors": (0x0180, 0x0188),
    "cc15_dispatch": (0x0200, 0x0208),
    "cc15_first_capture_arms_fd56": (0x0208, 0x0278),
    "short_capture_first_requests_fd54": (0x07E2, 0x0874),
    "short_capture_second_requests_fd54": (0x0BCC, 0x0C02),
    "cc15_start_context": (0x0C4A, 0x0C5A),
    "cc25_period_copies_and_reset_values": (0x2622, 0x26C4),
    "cc5_repeat_pulse_decision": (0x3616, 0x36B8),
    "cc4_repeat_pulse_decision": (0x3766, 0x3808),
    "f871_starting_value": (0x3812, 0x381A),
    "trap_61_compare_handler": (0x3F02, 0x3FA2),
    "repeat_pulse_enable": (0x7CE6, 0x7D14),
    "slot_1_lookup_and_snapshot": (0x87F2, 0x8836),
    "cc15_enable_start_routine": (0x1705E, 0x17086),
    "priority_dispatcher_clear_and_call": (0x179C0, 0x17A00),
    "startup_data_page_context": (0x17A98, 0x17AAA),
    "startup_ram_test": (0x17BE2, 0x17C6A),
    "startup_calls_cc15_initialization": (0x17D7E, 0x17D82),
    "normal_dispatcher_entry_after_init": (0x17DF4, 0x17DFA),
    "priority_slot_1_far_pointer": (0x18576, 0x1857A),
    "priority_slot_1_clear_mask": (0x1870C, 0x1870E),
    "ram_test_end": (0x1872C, 0x1872E),
    "discrete_word_axis_helper": (0x1C50A, 0x1C532),
    "discrete_byte_matrix_helper": (0x1C54A, 0x1C56E),
}
ANCHORS = {
    0x007C: "FA000002", 0x0180: "FA004A0C", 0x0184: "FA00023F", 0x025A: "FF2B",
    0x025C: "EF2B", 0x0270: "E6F07802", 0x084E: "8A370C40", 0x0852: "F6F3C8F7",
    0x085A: "5A2A2CEE", 0x085E: "4A2B2AEE", 0x0862: "9BC2",
    0x0BCC: "9A371950", 0x0BE0: "F6F3E8F7", 0x0BE8: "5A2A2CEE", 0x0BEC: "4A2B2AEE",
    0x0BF0: "9BC2", 0x263E: "F6F466F7", 0x266A: "F7F871F8", 0x2686: "F6F466F7",
    0x26B0: "F7F871F8", 0x3618: "9A274C10", 0x3662: "C2F371F8", 0x3670: "E6F2E101",
    0x3692: "4024", 0x3696: "024562F7", 0x3768: "9A274C10", 0x37B2: "C2F371F8",
    0x37E6: "024462F7", 0x3816: "F7F871F8", 0x7CEA: "43F8B401", 0x7CF4: "43FA1001",
    0x7D0E: "1F27", 0x87F2: "F2F466F7", 0x8818: "DA010AC5",
    0x882C: "DA014AC5", 0x8830: "F7F871F8", 0x1705E: "9BC0", 0x17080: "E6CB7300",
    0x179D0: "2B49", 0x179DE: "64F554FD", 0x179F2: "DA01EC7F", 0x179F6: "F2F454FD",
    0x17AA6: "E6020600", 0x17BF4: "E6F030F6", 0x17C34: "8862", 0x17C40: "B892",
    0x17C4A: "B892", 0x17C64: "8832", 0x17D7E: "DA015E70", 0x17DF4: "DA01C079", 0x18576: "F2870000",
    0x1870C: "FFBF", 0x1872C: "EEFD",
}


def scan_bit_and_word(image, short_address):
    results = {"word_address_operands": [], "bit_write_encodings": [], "explicit_cp_aliases": []}
    word_address = 0xFD00 + 2 * short_address
    aliases = {base | (address & 0x3FFF)
               for base in (0x0000, 0x4000, 0x8000, 0xC000)
               for address in (word_address, word_address + 1)}
    for offset in range(0, len(image) - 3, 2):
        first, second, third, fourth = image[offset:offset + 4]
        if (third | fourth << 8) in aliases:
            results["word_address_operands"].append([fmt(offset), image[offset:offset + 4].hex(" ")])
        single_bit = first in (0xEE, 0xEF) and second == short_address
        bit_dest = first in (0x3A, 0x4A, 0x5A, 0x6A, 0x7A) and third == short_address and fourth & 15 == 14
        masked_high = first == 0x1A and second == short_address and fourth & 0x40
        branching_write = first in (0xAA, 0xBA) and second == short_address and fourth == 0xE0
        if single_bit or bit_dest or masked_high or branching_write:
            results["bit_write_encodings"].append([fmt(offset), image[offset:offset + 4].hex(" ")])
        if first in (0xC6, 0xE6) and second == 8:
            cp = third | fourth << 8
            if cp <= word_address < cp + 32:
                results["explicit_cp_aliases"].append([fmt(offset), fmt(cp)])
    return results


def lookup(period, temperature):
    row = max(0, bisect_right(PERIOD_NODES, min(65535, period)) - 1)
    col = max(0, bisect_right(COOLANT_NODES, temperature) - 1)
    return CELLS[row][col]


def threshold_counts(period, cell):
    return ((min(65535, period) * cell * 481 + 32768) >> 16) & 0xFFFF


def verify_models():
    assert 0xF630 <= 0xFD54 < 0xFD56 <= 0xFDEE
    assert 0x5555 & 0x4000 and not 0xAAAA & 0x4000
    assert (0xAAAA + 0x5556) & 0xFFFF == 0
    assert 16 - 0x4000.bit_length() == 1
    assert 16 - 0xC000.bit_length() == 0
    assert (0xC000 & 0xBFFF) == 0x8000
    for row, period in enumerate(PERIOD_NODES):
        for col, temperature in enumerate(COOLANT_NODES):
            assert lookup(period, temperature) == CELLS[row][col]
    assert lookup(0, 0) == 44
    assert lookup(80000, 255) == 36
    assert lookup(3200, 31) == 53
    assert lookup(3200, 90) == 36
    assert threshold_counts(3200, 53) == 1245
    assert threshold_counts(3200, 36) == 846
    for period in (0, 1, 3200, 32640, 65535, 80000):
        for cell in (0, 36, 44, 53, 62, 71, 255):
            lo_product = min(period, 65535) * cell
            low_scaled = (lo_product & 0xFFFF) * 481
            extra = (lo_product >> 16) * 481
            decomposed = ((low_scaled >> 16) + extra + ((low_scaled >> 15) & 1)) & 0xFFFF
            assert threshold_counts(period, cell) == decomposed
    return {"node_checks": 48, "compare_arithmetic_cases": 42, "threshold_examples_t1": [1245, 846]}


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for label, (start, stop) in RANGES.items():
        data = reference[start:stop]
        assert all(image[start:stop] == data for key, image in images.items() if key != OWN), label
        missing = [address for address, expected in enumerate(data, start) if images[OWN][address] != expected]
        assert bool(missing) == (label == "cc4_repeat_pulse_decision"), label
        assert all(images[OWN][address] == 0xFF for address in missing), label
        spans[label] = {"range_exclusive": [fmt(start), fmt(stop)],
                        "reference_sha256": hashlib.sha256(data).hexdigest(),
                        "own_missing_ranges_exclusive": slices(missing)}
    for address, expected in ANCHORS.items():
        data = bytes.fromhex(expected)
        assert reference[address:address + len(data)] == data, fmt(address)

    raw_table = bytes(cell for row in CELLS for cell in row)
    period_axis = len(PERIOD_NODES).to_bytes(2, "little") + b"".join(v.to_bytes(2, "little") for v in PERIOD_NODES)
    coolant_axis = bytes((len(COOLANT_NODES), *COOLANT_NODES))
    for key, image in images.items():
        assert image[0x11538:0x11568] == raw_table, key
        assert image[0x10B6A:0x10B6A + len(period_axis)] == period_axis, key
        assert image[0x108D8:0x108D8 + len(coolant_axis)] == coolant_axis, key
        assert raw_value(image, 0x101C8, 1) == 35, key
    probes = {key: {"FD54.14": scan_bit_and_word(image, 0x2A), "FD56.14": scan_bit_and_word(image, 0x2B)}
              for key, image in images.items()}
    for key, probes_by_bit in probes.items():
        assert probes_by_bit["FD54.14"]["bit_write_encodings"] == [
            ["0085E", "4a 2b 2a ee"], ["00BEC", "4a 2b 2a ee"],
        ], key
        assert probes_by_bit["FD56.14"]["bit_write_encodings"] == [["0025C", "ef 2b 6e a8"]], key
        assert not probes_by_bit["FD54.14"]["explicit_cp_aliases"], key
    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "tables_promoted": [ADDRESS], "table": {"period_nodes_t1": PERIOD_NODES,
              "coolant_nodes_raw": COOLANT_NODES, "cells_identical_all_four": CELLS},
              "bit_writer_patterns": probes,
              "slot_pointer_literal_by_image": {key: pattern_offsets(image, b"\xF2\x87\x00\x00")
                                               for key, image in images.items()},
              "model_cases": verify_models()}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and 11538 in all four images.")
    print(json.dumps(report["model_cases"]))


if __name__ == "__main__":
    main()
