"""Extract six additional structures and check the raw C11A arithmetic.

Reads existing images only. Writes analysis JSON, never a patched BIN.
The instruction subset below is not a physical C167 or an ECU emulator.
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-03"
HELPER = bytes.fromhex("F6FC0CFE F2071CFF 7BDD 5D02 F2071EFF F2F40EFE 7C84 DB00")
SOURCES = {
    "own4326": ROOT / "01_Originalni_dumpy/AM27C010@PLCC32(0).BIN",
    "OK4326": ROOT / "02_Stazene_podklady/OKSkodn___S.4326",
    "AC4329": next((ROOT / "01_Originalni_dumpy").glob("*5WP4329*.BIN")),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def execute_c11a(code, a, b):
    """Selected actual opcodes; nonzero divisor, normal SFR map required."""
    if not 0 <= a <= 65535 or not 1 <= b <= 65535:
        raise ValueError("Expected u16 numerator and nonzero u16 divisor")
    mdh = mdl = r4 = 0
    overflow = False
    pc = 0
    for _ in range(16):
        op = code[pc:pc+2]
        if op == bytes.fromhex("F6FC"):
            assert code[pc+2:pc+4] == bytes.fromhex("0CFE")
            mdh = a
            pc += 4
        elif op == bytes.fromhex("F207"):
            addr = int.from_bytes(code[pc+2:pc+4], "little")
            assert addr in (0xFF1C, 0xFF1E)
            mdl = 0 if addr == 0xFF1C else 65535
            pc += 4
        elif op == bytes.fromhex("7BDD"):
            q, remainder = divmod((mdh << 16) | mdl, b)
            overflow = q > 65535
            mdl = None if overflow else q
            mdh = None if overflow else remainder
            pc += 2
        elif op[0] == 0x5D:
            disp = op[1] if op[1] < 128 else op[1] - 256
            pc += 2 + (2 * disp if not overflow else 0)
        elif op == bytes.fromhex("F2F4"):
            assert code[pc+2:pc+4] == bytes.fromhex("0EFE")
            assert mdl is not None
            r4 = mdl
            pc += 4
        elif op == bytes.fromhex("7C84"):
            r4 >>= 8
            pc += 2
        elif op == bytes.fromhex("DB00"):
            return r4
        else:
            raise ValueError(f"Unsupported opcode {pc}: {code[pc:pc+4].hex()}")
    raise RuntimeError("Instruction limit")


def axis(image, offset, width):
    count = int.from_bytes(image[offset:offset+width], "little")
    assert 1 <= count <= 64
    end = offset + width * (count + 1)
    nodes = [int.from_bytes(image[p:p+width], "little")
             for p in range(offset+width, end, width)]
    assert all(x < y for x, y in zip(nodes, nodes[1:]))
    return {"offset": f"0x{offset:05X}", "count": count,
            "header_and_node_type": "u8" if width == 1 else "u16le",
            "nodes": nodes, "raw_hex": image[offset:end].hex(" ").upper()}


def main():
    images = {name: path.read_bytes() for name, path in SOURCES.items()}
    before = {name: digest(image) for name, image in images.items()}
    for image in images.values():
        assert len(image) == 0x20000
        assert image[0x1C11A:0x1C11A+len(HELPER)] == HELPER
    ref = images["OK4326"]
    specs = [
        ("timer_addend_11052", 0x11052, 1, [(0x105EC, 1)],
         "lookup(E252) << 3 -> F746; added to compare-time calculations", [0x43DE, 0x7C54]),
        ("coefficient_1104A", 0x1104A, 1, [(0x107B2, 1)],
         "lookup(E254) + 128 -> multiplier in E122/E291 preparation", [0x4132]),
        ("coefficient_114D4", 0x114D4, 1, [(0x10B58, 2), (0x108C3, 1)],
         "lookup(E1EE,E28D) -> E122/E291 preparation", [0x414C]),
        ("alternate_base_11E9C", 0x11E9C, 2, [(0x10661, 1)],
         "lookup(E253), later scaled -> E0E6 in branch 4354", [0x439C, 0x43BE]),
        ("sensor_transfer_10C33", 0x10C33, 1, [(0x105F5, 1)],
         "lookup((F7AE & 0x3FF) >> 2) -> E254 before validity/fallback branches", [0x15360]),
        ("sensor_transfer_10E7C", 0x10E7C, 1, [(0x10A52, 2)],
         "lookup(F7B0 & 0x3FF) -> E253 before validity/fallback branches", [0x15442]),
    ]
    tables = []
    for name, offset, width, axis_specs, role, callers in specs:
        axes = [axis(ref, p, w) for p, w in axis_specs]
        dimensions = [a["count"] for a in axes]
        cells = 1
        for n in dimensions:
            cells *= n
        size = cells * width
        raw = ref[offset:offset+size]
        rows = {}
        for image_name, image in images.items():
            data = image[offset:offset+size]
            assert len(data) == size
            assert data == raw
            for p, w in axis_specs:
                assert axis(image, p, w) == axis(ref, p, w)
            rows[image_name] = digest(data)
        values = [int.from_bytes(raw[i:i+width], "little") for i in range(0, size, width)]
        tables.append({"id": name, "table_offset": f"0x{offset:05X}",
                       "end_exclusive": f"0x{offset+size:05X}", "cell_count": cells,
                       "value_type": "u8" if width == 1 else "u16le",
                       "dimensions": dimensions, "axes": axes, "values_row_major": values,
                       "table_sha256_by_image": rows, "tables_and_axes_equal_all_three": True,
                       "static_role": role, "engineering_units": "UNPROVEN",
                       "callsite_anchors": [f"0x{p:05X}" for p in callers]})
    edge = [0, 1, 127, 128, 255, 256, 257, 364, 455, 728, 910, 32767, 32768, 65534, 65535]
    pairs = [(a, b) for a in edge for b in edge if b]
    rng = random.Random(20261103)
    pairs += [(rng.randrange(65536), rng.randrange(1, 65536)) for _ in range(10000)]
    for a, b in pairs:
        assert execute_c11a(HELPER, a, b) == min(255, (a * 256) // b)
    try:
        execute_c11a(HELPER, 1, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("zero-divisor scope guard failed")
    constants = {f"0x{p:05X}": ref[p] for p in (0x10193, 0x101A5)}
    assert all(images[n][0x10193] == 91 and images[n][0x101A5] == 0 for n in images)
    examples = [{"E122_raw": x, "E291_raw": execute_c11a(HELPER, 455, 2*(x+364)),
                 "effective_E0EE_multiplier": f"2*{execute_c11a(HELPER,455,2*(x+364))}/256"}
                for x in (40, 91, 144, 200, 400, 509)]
    result = {
        "date": "2026-11-03", "schema": "simos_aux_corrections_v1",
        "source_sha256": before, "new_structure_count": len(tables),
        "new_cell_count": sum(x["cell_count"] for x in tables), "structures": tables,
        "helper_01_C11A": {"raw_hex": HELPER.hex(" ").upper(),
            "formula_nonzero_divisor": "min(255, floor(256*u16(R12)/u16(R13)))",
            "instruction_subset_vs_algebra_cases_passed": len(pairs),
            "limits": ["Not a physical CPU execution", "Normal SFR addressing assumed",
                       "No interrupts or peripheral state", "Zero divisor outside modeled scope"]},
        "E291_chain": {"constants": constants,
            "scope": "Complete OK4326/AC4329 reference path; boot DPP0=4 must remain active for ROM literals. Own 0x4132 lies in an FF block.",
            "formula_given_nonwrapping_input": "E291=min(255,floor(256*455/(2*(E122+364))))",
            "E122_meaning": "E254 + scaled lookup 114D4 + ROM byte 101A5, saturating additions",
            "next_stage": "E0F0=min(65535,floor(E0EE*(2*E291)/256))",
            "conservative_E122_upper_bound_from_tables": 509,
            "examples_are_synthetic_raw_inputs_not_live_measurements": True,
            "engineering_units": "UNPROVEN", "examples": examples},
        "hardware_access": False, "patched_bin_written": False,
    }
    for name, path in SOURCES.items():
        assert digest(path.read_bytes()) == before[name]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "aux_corrections.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"new_structures": len(tables), "new_cells": result["new_cell_count"],
                      "C11A_cases_passed": len(pairs), "source_hashes_unchanged": True}, indent=2))


if __name__ == "__main__":
    main()
