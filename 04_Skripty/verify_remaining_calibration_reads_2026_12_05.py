"""Verify three lookup paths and screen their RAM outputs in four Simos images."""

import json
from hashlib import sha256

from audit_indirect_calibration_2026_12_04 import GAPS, REG_READ, REG_WRITE
from inventory_calibration_2026_12_03 import CATALOG, DISASSEMBLY, OUTPUT, fmt, load_inputs, parse_disassembly


OUT = OUTPUT.parent / "RE_2026-12-04/zbyvajici_cteni_raw.json"
WATCH = {0xF690: 1, 0xE2CE: 1, 0xF6E8: 2, 0xFD30: 2}
DIRECT_WORD = {0xF2, 0xF6, 0x84, 0x94, 0xC5, 0xD5} | {bank + op for bank in range(0, 0x80, 16) for op in (2, 4)}
DIRECT_BYTE = {0xF3, 0xF7, 0xA4, 0xB4, 0xC2, 0xD2} | {bank + op for bank in range(0, 0x80, 16) for op in (3, 5)}
BIT_PAIRS = {0x2A, 0x3A, 0x4A, 0x5A, 0x6A, 0x7A}
SPANS = {
    "speed_init": (0x8DC4, 0x8DCA),
    "speed_lookup": (0x16998, 0x169DE),
    "next_speed_dependent_routine": (0x169E2, 0x16A5A),
    "temperature_startup_calls": (0x8D6C, 0x8D80),
    "temperature_dispatch": (0x15584, 0x1559C),
    "temperature_phase_four": (0x1593A, 0x159A6),
    "temperature_phase_pointers": (0x18222, 0x1822C),
    "temperature_event_pointer": (0x1866E, 0x18672),
    "engine_reset_timer": (0x733E, 0x7344),
    "timer_reload_and_scheduler": (0x96F4, 0x98BC),
    "runtime_poll_gate_init": (0x8E00, 0x8E06),
    "runtime_poll_gate_and_call": (0x1751A, 0x17584),
    "timer_bank_and_callback_dispatch": (0x17830, 0x17882),
    "timer_bank_callback_pointer": (0x185D8, 0x185DC),
    "rpm_interpolation_reader": (0x1C3A8, 0x1C3DE),
    "byte_axis_discrete_reader": (0x1C4BA, 0x1C4E0),
    "byte_value_discrete_reader": (0x1C532, 0x1C53E),
}
ANCHORS = {
    0x8DC4: "E118F7F890F6", 0x1699E: "8D10", 0x169D0: "E6FC240DDA0132C5F7F890F6DB00",
    0x18626: "E2690100", 0x186FA: "E2690100",
    0x15594: "06F42282A8449C04", 0x15986: "E6FC290DDA0132C5F7F8CEE2", 0x15992: "258FCFE2",
    0x1822A: "3A59", 0x1866E: "84550100",
    0x733E: "F68EE8F60E18", 0x96F4: "0F18DB00", 0x9712: "8A0916009A1A14008A181500",
    0x9730: "E6FC310DDA01A8C3C0845C24F6F4E8F6",
    0x9742: "F68EE8F60E18", 0x17580: "DA00F896", 0x17830: "058F26F8",
    0x1783A: "E12AF7FA26F8DA01AE74", 0x1784C: "D494DEF6", 0x185D8: "F4960000",
}


def overlaps(direct, width, address, size):
    base = direct & 0x3FFF
    target = address & 0x3FFF
    return base < target + size and target < base + width


def bit_use(raw, short, bit):
    first, second, third, fourth = raw
    if second == short and first in (16 * bit + 14, 16 * bit + 15):
        return "clear" if first & 15 == 14 else "set"
    if second == short and first in (0x8A, 0x9A, 0xAA, 0xBA) and fourth >> 4 == bit:
        return "branch"
    if (first in BIT_PAIRS and
            ((second == short and fourth >> 4 == bit) or (third == short and fourth & 15 == bit))):
        return "bit pair"
    if second == short and first == (0x0A if bit < 8 else 0x1A) and (third | fourth) & (1 << (bit % 8)):
        return "masked"
    return None


def scan_aligned(image):
    direct = {fmt(target): [] for target in WATCH}
    bit_refs = {"FD30.0": [], "FD1A.2": []}
    for pc in range(0, len(image) - 3, 2):
        raw = image[pc:pc + 4]
        opcode = raw[0]
        width = 2 if opcode in DIRECT_WORD else int(opcode in DIRECT_BYTE)
        if width:
            address = int.from_bytes(raw[2:], "little")
            for target, size in WATCH.items():
                if overlaps(address, width, target, size):
                    direct[fmt(target)].append([fmt(pc), raw.hex(" "), fmt(address), width])
        for label, short, bit in (("FD30.0", 0x18, 0), ("FD1A.2", 0x0D, 2)):
            form = bit_use(raw, short, bit)
            if form:
                bit_refs[label].append([fmt(pc), raw.hex(" "), form])
    return {"direct_alias_candidates": direct, "bit_encoding_candidates": bit_refs}


def scan_local_pointers(rows):
    """Resolve local register constants, discarding unmodeled and branching state."""
    registers = {}
    resolved = 0
    previous_end = None
    matches = []
    for row in rows:
        pc, raw = row["offset"], row["raw"]
        if pc != previous_end:
            registers.clear()
        previous_end = pc + len(raw)
        opcode, operand = raw[:2]
        imm = int.from_bytes(raw[2:], "little")
        lo, hi = operand & 15, operand >> 4
        width = (REG_READ | REG_WRITE).get(opcode)
        if width and lo in registers:
            direct = (registers[lo] + imm) & 0xFFFF
            resolved += 1
            kind = "read" if opcode in REG_READ else "write"
            for target, size in WATCH.items():
                if overlaps(direct, width, target, size):
                    matches.append([fmt(pc), fmt(direct), width, kind, fmt(target)])
            for start, end in GAPS:
                if kind == "read" and direct < 0x4000 and start < 0x10000 + direct + width and 0x10000 + direct < end:
                    matches.append([fmt(pc), fmt(direct), width, kind, fmt(start)])
        if opcode == 0xE0:
            registers[lo] = hi
        elif opcode == 0xE6 and hi == 15:
            registers[lo] = imm
        elif opcode in (0x06, 0x26) and hi == 15 and lo in registers:
            registers[lo] = (registers[lo] + (imm if opcode == 0x06 else -imm)) & 0xFFFF
        elif opcode in (0x5C, 0x7C) and lo in registers:
            old = registers[lo]
            registers[lo] = (old << hi if opcode == 0x5C else old >> hi) & 0xFFFF
        elif opcode in (0xF0, 0x00, 0x20):
            if lo in registers and (opcode == 0xF0 or hi in registers):
                old, source = registers.get(hi, 0), registers[lo]
                registers[hi] = (source if opcode == 0xF0 else old + (source if opcode == 0x00 else -source)) & 0xFFFF
            else:
                registers.pop(hi, None)
        elif opcode in REG_READ:
            if opcode in (0x98, 0x99) and lo in registers:
                registers[lo] = (registers[lo] + width) & 0xFFFF
            registers.pop(hi if width == 2 else hi // 2, None)
        elif opcode not in (0xC4, 0xE4, 0xF6, 0xF7) and row["mnemonic"] not in ("CMP", "CMPB", "NOP"):
            registers.clear()
    return {"accesses_resolved": resolved, "candidate_aliases_and_gap_reads": matches}


def speed_entry_references(image):
    references = []
    for pc in range(0x16894, 0x16AE2, 2):
        opcode, second, third, _ = image[pc:pc + 4]
        if opcode == 0xBB or opcode & 15 == 13:
            target = pc + 2 + 2 * int.from_bytes(bytes((second,)), signed=True)
        elif opcode in (0x8A, 0x9A, 0xAA, 0xBA):
            target = pc + 4 + 2 * int.from_bytes(bytes((third,)), signed=True)
        else:
            continue
        if 0x16998 <= target < 0x169DE and not 0x16998 <= pc < 0x169DE:
            references.append([fmt(pc), fmt(target)])
    return references


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images["OK4326"]
    spans = {}
    for label, (start, end) in SPANS.items():
        data = reference[start:end]
        assert all(image[start:end] == data for image in images.values()), label
        spans[label] = {"range_exclusive": [fmt(start), fmt(end)], "sha256_identical_in_all_four": sha256(data).hexdigest()}
    for address, expected in ANCHORS.items():
        raw = bytes.fromhex(expected)
        assert all(image[address:address + len(raw)] == raw for image in images.values()), fmt(address)

    tables = {}
    for start, axis, nodes in ((0x10D24, 0x1064C, (30, 70, 120, 160, 200)),
                               (0x10D29, 0x10657, (51, 104, 132, 172)),
                               (0x10D31, 0x10652, (38, 78, 100, 153))):
        assert all(image[axis:axis + len(nodes) + 1] == bytes((len(nodes), *nodes)) for image in images.values())
        tables[fmt(start)] = {"axis": fmt(axis), "axis_nodes_raw": nodes,
                              "cells": {name: list(image[start:start + len(nodes)]) for name, image in images.items()}}
    assert all(cells == [18] * 5 for cells in tables["10D24"]["cells"].values())
    assert all(cells == [0, 70, 160, 211] for cells in tables["10D29"]["cells"].values())
    assert tables["10D31"]["cells"]["AC4329"] == [88, 96, 120, 135]
    assert all(cells == [128, 128, 160, 180] for name, cells in tables["10D31"]["cells"].items() if name != "AC4329")
    tables["10D31"]["nominal_node_times_ms"] = {
        name: [4 * cell * 2500 * 4 // 1000 for cell in cells] for name, cells in tables["10D31"]["cells"].items()
    }

    rows = [row for row in parse_disassembly(DISASSEMBLY)
            if row["offset"] < 0x10000 or 0x15000 <= row["offset"] < 0x18000 or 0x18800 <= row["offset"]]
    assert all(reference[r["offset"]:r["offset"] + len(r["raw"])] == r["raw"] for r in rows)
    probes = {name: scan_aligned(image) for name, image in images.items()}
    local = scan_local_pointers(rows)
    speed = {name: {"entry_literal_present": b"\x98\x69" in image, "possible_relative_entries": speed_entry_references(image)}
             for name, image in images.items()}
    assert all(not entry["entry_literal_present"] and not entry["possible_relative_entries"] for entry in speed.values())
    constants = {0x1004D: 0x80, 0x1004F: 0x08, 0x1018F: 0xFF, 0x101E8: 0x80}
    assert all(image[address] == value for image in images.values() for address, value in constants.items())
    assert all(image[0x10FA8:0x10FAE] == b"\xff" * 6 for image in images.values())
    gaps = {fmt(start): reference[start:end].hex(" ") for start, end in GAPS}
    assert all(image[start:end] == reference[start:end] for image in images.values() for start, end in GAPS)
    report = {
        "source_sha256": source_hashes, "code_ranges": spans, "tables": tables,
        "instruction_and_pointer_anchors": {fmt(address): value for address, value in ANCHORS.items()},
        "raw_candidates_by_image": probes, "reference_local_pointer_screen": local, "speed_entry_screen": speed,
        "stock_option_and_threshold_bytes": {fmt(address): value for address, value in constants.items()},
        "unassigned_ranges": gaps,
        "limit": "Aligned hits include data and non-default DPP aliases. Local propagation does not resolve dynamic indices, indirect calls or page overrides. The timer bank has a separately proven indexed read.",
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans and {len(tables)} tables in four images.")
    print(json.dumps(local))


if __name__ == "__main__":
    main()
