"""Verify the additional 10x8 fuel-correction surface at 120AC."""
from pathlib import Path
import hashlib
import json


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "03_Analyzy/RE_2026-11-04/combined_lookup_objects.json"
OUTPUT = ROOT / "03_Analyzy/RE_2026-12-03/lookup_candidate_120AC.json"

IMMEDIATE = {
    0x17A9E: "E6000400E6010500E602",
    0x73F8: "F3F853E2F7F884E2",
    0x4B92: "E6FCBB07C2FD84E2DA0164C2",
    0x4B9E: "E6FCC00AF2FDF6E0DA0102C3",
    0x4BAA: "E6FCAC20DA012CC4F074E6FCE81ADA01A8C3C0895C89",
    0x4BC0: "F2F4F6E046F4FFFF9D030841F6F4F6E0",
    0x4BD0: "E6FCC607C2FD58E2DA0164C2E6FC5A10DA01A8C3B980",
    0x4BE6: "E6FC6106C2FD53E2DA0164C2E6FC6210DA01A8C3F1C8",
    0x4BFC: "E6FCD20A",
    0x151E2: "DA0096C6DA0074C5DA001041DA002C48",
    0x1C302: "3E06F03C9823F124F7F470F600220032F05DF7F26EF6",
    0x1C32E: "43F26EF63D053F062921F7F26EF6DB00982324F266F6940368F6",
    0x1C42C: "C2FA70F6C2F16FF61BA1C2F16EF602F10EFE0011001CA841",
    0x1C3A8: "C2F16FF6001CA981",
    0x1C0DE: "F04C1B4DF2F40EFEF2F40CFE46F400809D08",
    0x1C0F0: "F2F40CFE5C14F2F50EFE7CF50045DB00E6F4FFFFDB00",
    0x1C106: "1BCDE6FD00017BDD5D02F2071EFFF2F40EFE",
    0x1BF6A: "00CD9A880310E6F4FFFFDB00F04CDB00",
}

MATRIX_OFFSET = 0x120AC
MATRIX_ROWS = 10
MATRIX_COLUMNS = 8
MATRIX_BYTES = MATRIX_ROWS * MATRIX_COLUMNS * 2
SCALE_VECTOR_OFFSET = 0x11AE8


def decode_words(data, start, count):
    raw = data[start:start + count * 2]
    return raw, [int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2)]


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    manifest = catalog["source_manifest"]
    images = {}
    verification = {}
    for name in ("own_5WP4326", "OK4326", "AC4329"):
        entry = manifest[name]
        data = (ROOT / entry["path"]).read_bytes()
        digest = hashlib.sha256(data).hexdigest().upper()
        assert len(data) == 0x20000 and digest == entry["sha256"]
        images[name] = data
        image_anchors = {}
        for offset, raw_hex in IMMEDIATE.items():
            raw = bytes.fromhex(raw_hex)
            assert data[offset:offset + len(raw)] == raw, (name, f"{offset:05X}")
            image_anchors[f"{offset:05X}"] = raw.hex().upper()
        assert data[0x4C00:0x4C40] == b"\xFF" * 0x40 if name == "own_5WP4326" else True
        verification[name] = {"sha256": digest, "raw_instruction_anchors": image_anchors}

    nodes_temperature = images["OK4326"][0x107BC:0x107C6]
    count_temperature = images["OK4326"][0x107BB]
    nodes_counter_raw, nodes_counter = decode_words(images["OK4326"], 0x10AC2, 8)
    assert count_temperature == MATRIX_ROWS
    assert nodes_temperature == bytes([21, 32, 44, 51, 64, 87, 88, 137, 177, 211])
    assert nodes_counter == [0, 32, 64, 128, 768, 1000, 1990, 2000]
    assert nodes_counter_raw == bytes.fromhex("00002000400080000003E803C607D007")
    assert all(left < right for nodes in (nodes_temperature, nodes_counter)
               for left, right in zip(nodes, nodes[1:]))

    rows = {}
    for name, data in images.items():
        raw, flat = decode_words(data, MATRIX_OFFSET, MATRIX_ROWS * MATRIX_COLUMNS)
        vector = list(data[SCALE_VECTOR_OFFSET:SCALE_VECTOR_OFFSET + MATRIX_ROWS])
        assert len(flat) == 80 and vector == [147] * 4 + [154] * 6
        rows[name] = {"table_raw_hex": raw.hex().upper(),
                      "table_values_u16le": [flat[i:i + MATRIX_COLUMNS] for i in range(0, len(flat), MATRIX_COLUMNS)],
                      "temperature_scale_vector_u8": vector}
    assert rows["own_5WP4326"] == rows["OK4326"] == rows["AC4329"]
    assert MATRIX_OFFSET + MATRIX_BYTES == 0x1214C
    assert 0x11EAC + 256 * 2 == MATRIX_OFFSET
    assert MATRIX_OFFSET >= 0x10000 and MATRIX_OFFSET + MATRIX_BYTES <= 0x125EA

    result = {
        "date": "2026-12-03",
        "candidate_offset_hex": "0x120AC",
        "candidate_span_end_exclusive_hex": "0x1214C",
        "classification": "Strictly decoded two-axis u16 table candidate; call 04BAE to normal C42C.",
        "encoding": "u16le",
        "dimensions": [MATRIX_ROWS, MATRIX_COLUMNS],
        "layout": "row-major: 8*axis1_index + axis2_index",
        "axis1": {
            "file_offset_hex": "0x107BB",
            "input": "E284",
            "writer": "E284 <- E253 at 073F8-073FC",
            "count": count_temperature,
            "nodes_raw": list(nodes_temperature),
            "nodes_if_E253_scale_075xMinus48_degC": [round(x * 0.75 - 48, 3) for x in nodes_temperature],
            "raw_hex": images["OK4326"][0x107BB:0x107C6].hex().upper(),
        },
        "axis2": {
            "file_offset_hex": "0x10AC0",
            "input": "E0F6",
            "format": "u16le count followed by u16le nodes",
            "count": MATRIX_COLUMNS,
            "nodes_raw": nodes_counter,
            "raw_hex": images["OK4326"][0x10AC0:0x10AD2].hex().upper(),
            "scale": "E0F6 resets to 0 at 04840 and increments by 1 per 04B88 call until saturating at FFFF; elapsed time per count is unestablished.",
        },
        "downstream": {
            "table_call": "04BAA-04BAE, MOV R12,#20AC; CALLS 01:C42C",
            "table_result": "R7",
            "temperature_scale_vector_offset_hex": "0x11AE8",
            "temperature_scale_vector_values_raw": [147] * 4 + [154] * 6,
            "scale_selection": "04BB4-04BBE, C3A8 consumes inherited E284 axis1 index F66F; R9 = vector[F66F] << 8",
            "q15_branch": "If state bit 0014.3 is set, C0DE computes min(65535,floor(R7*R9/32768)), then C106 applies floor(value*E285/256).",
            "q8_branch": "Otherwise C106 computes floor(R7*E285/256).",
            "secondary_term": "R8 is calculated from additional lookups at 04BD0-04C24.",
            "final": "BF6A saturating-adds the branch result and R8 into E0F2 at 04C40-04C60 in complete reference images.",
            "fuel_consumer": "The existing 04554-04558 path adds E0F2 before the 2048 divisor for the effective fuel multiplier.",
        },
        "conditions": {
            "outer": "Routine 0482C calls 04B88 when PW3.1 is set, or after a state branch resets E0F6=0 and sets PW3.1.",
            "counter_increment": "04BC0-04BCC increments E0F6 by 1 unless it has reached FFFF.",
            "counter_reset": "04C? local state and callers include initialization/reset; physical time of each call is not established.",
            "axis_table_selection": "No static table-pointer alternative is selected at 04BAA; runtime scale and later branch depend on state.",
        },
        "per_image": rows,
        "evidence": verification,
        "limits": [
            "The 2D lookup dimensions, axes, helper and immediate downstream use are verified from common raw instructions and data in all three images.",
            "The temperature nodes inherit the known E253 scale; no physical unit is assigned to E0F6 nodes.",
            "The table result contributes to E0F2 with additional runtime coefficients, state gates and saturation, so no standalone percent or pulse-width unit is assigned to a cell.",
            "In own 5WP4326, lower-code FF span 04C00-04C3F interrupts the tail that computes R8 and writes final E0F2; that continuation is verified only in complete OK4326 and AC4329 references.",
            "No chassis, dynamometer, lambda or live ECU measurement was performed."
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"candidate": "0x120AC", "dimensions": [10, 8], "cells": 80,
                      "temperature_vector": 10, "raw_checks_per_image": len(IMMEDIATE),
                      "all_three_data_and_instruction_hashes_match": True,
                      "own_final_consumer_reference_only": True}))


if __name__ == "__main__":
    main()
