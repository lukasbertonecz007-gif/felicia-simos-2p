#!/usr/bin/env python3
"""Independent boundary check for the AC4329 discrete axis-search loop.

The source BIN is read only. This checks the candidate byte axis/table at raw
file offsets and compares a literal translation of the C166 countdown loop
against the mathematical clamped lower-interval index for every u8 input.
It does not claim the DPP mapping at the runtime caller.
"""

from __future__ import annotations

import bisect
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "03_Analyzy" / "RE_2026-10-22" / "ghidra_final" / "inputs" / "AC4329.bin"
OUT = ROOT / "03_Analyzy" / "RE_2026-11-04" / "discrete_lookup_probe" / "axis_semantics_check.txt"
AXIS_OFFSET = 0x1086C
TABLE_OFFSET = 0x113BA


def cmp_loop_u8(axis: list[int], value: int) -> int:
    """Translate the helper's decrement-pointer/decrement-index sequence."""
    remaining = len(axis)
    p = remaining
    while True:
        p -= 1
        # CMPB op1,op2 subtracts op2 from op1; JNC means no unsigned borrow.
        if value >= axis[p]:
            remaining -= 1
            return remaining
        remaining -= 1
        if remaining == 0:
            return 0


def clamped_floor(axis: list[int], value: int) -> int:
    return max(0, bisect.bisect_right(axis, value) - 1)


def main() -> int:
    raw = BIN.read_bytes()
    axis_blob = raw[AXIS_OFFSET : AXIS_OFFSET + 9]
    table = raw[TABLE_OFFSET : TABLE_OFFSET + 8]
    if len(axis_blob) != 9 or axis_blob[0] != 8:
        raise ValueError(f"unexpected axis record at {AXIS_OFFSET:05X}: {axis_blob.hex()}")
    axis = list(axis_blob[1:])
    if axis != sorted(axis) or len(set(axis)) != len(axis):
        raise ValueError(f"axis is not strictly increasing: {axis}")
    if table != bytes([0x80] * 8):
        raise ValueError(f"unexpected neutral table bytes: {table.hex()}")

    mismatches = [
        (value, cmp_loop_u8(axis, value), clamped_floor(axis, value))
        for value in range(256)
        if cmp_loop_u8(axis, value) != clamped_floor(axis, value)
    ]
    if mismatches:
        raise AssertionError(f"lookup algorithm differs at {mismatches[:8]}")

    sample_inputs = [0, 1, 2, 3, 5, 6, 15, 16, 26, 27, 93, 94, 124, 125, 249, 250, 251, 255]
    lines = [
        "AC4329 discrete lower-interval boundary check",
        "============================================",
        f"Input: {BIN.relative_to(ROOT)}",
        f"Size: {len(raw)} bytes",
        f"SHA-256: {hashlib.sha256(raw).hexdigest()}",
        f"Candidate raw axis record at file offset 0x{AXIS_OFFSET:05X}: {axis_blob.hex(' ').upper()}",
        f"Candidate raw table at file offset 0x{TABLE_OFFSET:05X}: {table.hex(' ').upper()}",
        "The program passes logical data pointers 0x086C and 0x13BA; file offsets above are conditional on DPP0=4.",
        "",
        f"Axis nodes: {axis}",
        "Compared the C166 loop translation against max(i: axis[i] <= x), clamped to the first/last index.",
        f"All 256 u8 inputs agree: {len(mismatches) == 0}.",
        "",
        "Input -> returned index:",
    ]
    for value in sample_inputs:
        lines.append(f"{value:3d} -> {cmp_loop_u8(axis, value)}")
    lines += [
        "",
        "Comparison rationale: the loop visits nodes from highest to lowest. CMPB subtracts the memory operand from the input; "
        "JNC takes the branch when no unsigned borrow occurs, i.e. input >= current node. It returns that node's index. "
        "If every comparison borrows, the index decrements to zero and the helper returns zero. This is a clamped lower-interval "
        "selector, not interpolation.",
        "The separate 1C532/1C53E/1C54A helpers fetch a byte, word, or row-major 2D byte after the index is selected.",
        "No ECU, DPP state, live measurement, or input file was modified.",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}")
    print(f"Axis={axis}; all 256 u8 results match clamped lower-interval indexing")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
