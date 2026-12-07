#!/usr/bin/env python3
"""Strict straight-line extractor for C166 table lookup call sites.

Only decoded Ghidra-final instruction rows are scanned. Any raw gap, .byte,
branch, return, unknown call, TRAP, or mention of F66E/F66F/F670 clears axis
state. EXTP/EXTS/EXTR blocks are excluded until a flow barrier. No ECU image
is modified; output is a separate candidate catalog.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "03_Analyzy" / "RE_2026-11-04"
OUT_JSON = OUT_DIR / "straight_line_structures.json"
OUT_CSV = OUT_DIR / "straight_line_structures.csv"
GHIDRA_ROOT = ROOT / "03_Analyzy" / "RE_2026-10-22" / "ghidra_final"
VERIFIED_JSON = ROOT / "03_Analyzy" / "RE_2026-10-23" / "offline_next" / "structures" / "verified_structures.json"

IMAGES = {
    "own_5WP4326": (
        ROOT / "01_Originalni_dumpy" / "AM27C010@PLCC32(0).BIN",
        GHIDRA_ROOT / "own_0" / "listing.tsv",
    ),
    "OK4326": (
        ROOT / "02_Stazene_podklady" / "OKSkodn___S.4326",
        GHIDRA_ROOT / "OK4326" / "listing.tsv",
    ),
    "AC4329": (
        next(p for p in (ROOT / "01_Originalni_dumpy").glob("*.BIN") if "5WP4329 06" in p.name),
        GHIDRA_ROOT / "AC4329" / "listing.tsv",
    ),
}
EXPECTED_SHA = {
    "own_5WP4326": "67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06",
    "OK4326": "C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7",
    "AC4329": "5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056",
}

# target: (family, axis slot, descriptor node/count encoding)
AXIS_HELPERS = {
    0x1C264: ("normal", "axis1", "u8"),
    0x1C2B4: ("normal", "axis1", "u16le"),
    0x1C302: ("normal", "axis2", "u16le"),
    0x1C354: ("normal", "axis2", "u8"),
    0x1C4BA: ("discrete", "axis1", "u8"),
    0x1C50A: ("discrete", "axis1", "u16le"),
    0x1C4E0: ("discrete", "axis2", "u8"),
}
# target: (family, rank, output encoding)
VALUE_HELPERS = {
    0x1C3A8: ("normal", 1, "u8"),
    0x1C3C4: ("normal", 1, "u16le"),
    0x1C3DE: ("normal", 2, "u8"),
    0x1C42C: ("normal", 2, "u16le"),
    0x1C532: ("discrete", 1, "u8"),
    0x1C53E: ("discrete", 1, "u16le"),
    0x1C54A: ("discrete", 2, "u8"),
}

# No C0xx scalar helper is admitted without a dedicated proof that it cannot
# write axis index state. Unknown calls always clear state.
SAFE_SCALAR_C0_CALLS: set[int] = set()
AXIS_STATE_ADDRESSES = {"00f66e", "00f66f", "00f670"}
AXIS_STATE_OPERANDS = re.compile(r"(?<![0-9a-f])(?:0x)?(?:f66[ef]|f670)(?![0-9a-f])", re.I)
EXTENDED_SEGMENT_MNEMONICS = {"extp", "exts", "extr"}
DATA_START = 0x10000
DATA_END_EXCLUSIVE = 0x125EA
DPP0_VALUE = 4
MAX_AXIS_NODES = 64
R12_FRESHNESS_BYTES = 16


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def decode_values(raw: bytes, value_type: str) -> list[int]:
    width = 1 if value_type == "u8" else 2 if value_type == "u16le" else 0
    if width == 0:
        raise ValueError(f"unsupported table value encoding: {value_type}")
    if len(raw) % width:
        raise ValueError("table byte length is not aligned to value width")
    return [
        int.from_bytes(raw[index : index + width], "little")
        for index in range(0, len(raw), width)
    ]


def diff_indices(left: list[int], right: list[int]) -> list[int]:
    return [
        index
        for index in range(max(len(left), len(right)))
        if index >= len(left) or index >= len(right) or left[index] != right[index]
    ]


def lookup_view_key(candidate: dict[str, Any]) -> tuple[Any, ...]:
    """Identity of a raw lookup view, separate from its call-site evidence."""
    image_axis_signatures = []
    for image_name in IMAGES:
        axes = candidate["per_image"][image_name]["axes"]
        axis_signature = tuple(
            (
                slot,
                axis["logical_pointer_if_DPP0_4"],
                axis["helper_target"],
                axis["count_encoding"],
                axis["node_encoding"],
                axis["count"],
                axis["raw_sha256"],
            )
            for slot, axis in sorted(axes.items())
        )
        image_axis_signatures.append((image_name, axis_signature))
    return (
        candidate["table_offset_if_DPP0_4"],
        candidate["value_encoding"],
        tuple(candidate["dimensions"]),
        candidate["helper_family"],
        tuple(image_axis_signatures),
    )


def decode_counted_axis(
    image: bytes,
    logical_pointer: int,
    value_type: str,
    family: str,
) -> dict[str, Any]:
    # The candidate rule admits only pointers in DPP0's 16 KiB page.
    if not (0 <= logical_pointer < 0x4000):
        raise ValueError("axis pointer is not in the supported DPP0 page")
    physical = (DPP0_VALUE << 14) | logical_pointer
    if value_type == "u16le" and physical % 2:
        raise ValueError("u16le axis descriptor is not word-aligned")
    count_width = 1 if value_type == "u8" else 2
    if physical + count_width > len(image):
        raise ValueError("axis count exceeds source image")
    count = int.from_bytes(image[physical : physical + count_width], "little")
    if not (1 <= count <= MAX_AXIS_NODES):
        raise ValueError(f"axis count {count} outside 1..{MAX_AXIS_NODES}")
    values_width = 1 if value_type == "u8" else 2
    end = physical + count_width + count * values_width
    if end > len(image):
        raise ValueError("axis nodes exceed source image")
    raw = image[physical:end]
    nodes = [
        int.from_bytes(raw[count_width + i * values_width : count_width + (i + 1) * values_width], "little")
        for i in range(count)
    ]
    if family == "normal":
        monotonic = all(a < b for a, b in zip(nodes, nodes[1:]))
        rule = "strictly_increasing"
    else:
        monotonic = all(a <= b for a, b in zip(nodes, nodes[1:]))
        rule = "nondecreasing"
    if not monotonic:
        raise ValueError(f"axis is not {rule}")
    return {
        "logical_pointer_if_DPP0_4": logical_pointer,
        "logical_pointer_hex": f"0x{logical_pointer:04X}",
        "physical_file_offset_if_DPP0_4": physical,
        "physical_file_offset_hex": f"0x{physical:05X}",
        "count_encoding": value_type,
        "node_encoding": value_type,
        "count": count,
        "end_exclusive": end,
        "raw_hex": raw.hex(" ").upper(),
        "raw_sha256": sha256(raw),
        "nodes_raw": nodes,
        "monotonicity_rule": rule,
        "monotonicity_pass": True,
    }


def raw_instruction_bytes(row: dict[str, str]) -> bytes:
    return bytes.fromhex(row["hex"])


def is_branch_or_return(decode: str) -> bool:
    mnemonic = decode.strip().split(" ", 1)[0].lower()
    return (
        mnemonic.startswith("j")
        or mnemonic.startswith("loop")
        or mnemonic in {"djnz", "djnzw"}
        or mnemonic in {"ret", "rets", "reti", "retp"}
        or "INCOMPLETE" in decode.upper()
    )


def get_mnemonic(decode: str) -> str:
    return decode.strip().split(None, 1)[0].lower() if decode.strip() else ""


def is_call_instruction(decode: str) -> bool:
    return get_mnemonic(decode).startswith("call")


def get_call_target(decode: str) -> int | None:
    match = re.match(r"^\s*(?:calls|calla|calli|callr)\s+0x([0-9a-f]+)\s*$", decode, re.I)
    return int(match.group(1), 16) if match else None


def mov_r12_immediate(decode: str) -> int | None:
    match = re.match(r"^\s*mov\s+r12\s*,\s*#0x([0-9a-f]+)", decode, re.I)
    return int(match.group(1), 16) if match else None


def writes_r12(decode: str) -> bool:
    first = decode.strip().split(",", 1)[0].lower()
    return bool(re.match(r"^(?:mov|movb|movbz|movbs|add|addc|sub|subc|and|or|xor|shl|shr|mulu|muls|divu|divlu)\s+r12\b", first))


def has_axis_state_write(refs: str, decode: str = "") -> bool:
    # Ghidra can omit refs when DPP context is missing. Treat any textual
    # mention of these scratch addresses as a barrier, even if direction is
    # unclear, to avoid missing direct operands.
    if AXIS_STATE_OPERANDS.search(decode):
        return True
    for ref in refs.split(","):
        if ref.startswith(("WRITE@", "READ_WRITE@")):
            address = ref.rsplit("@", 1)[-1].lower()
            if address in AXIS_STATE_ADDRESSES:
                return True
    return False


def context_slice(
    block_rows: list[dict[str, str]],
    start_offset: int,
    end_offset: int,
) -> list[dict[str, str]]:
    return [
        {"offset": row["offset"], "hex": row["hex"].upper(), "decode": row["decode"]}
        for row in block_rows
        if start_offset <= int(row["offset"], 16) <= end_offset
    ]


def scan_image(
    image_name: str,
    image: bytes,
    listing_path: Path,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows = list(csv.DictReader(listing_path.open("r", encoding="utf-8", newline=""), delimiter="\t"))
    # First verify the Ghidra listing's row bytes against this BIN and ensure
    # the export covers every byte exactly once.
    coverage = bytearray(len(image))
    normalized_rows: list[dict[str, str]] = []
    for row in rows:
        offset = int(row["offset"], 16)
        raw = raw_instruction_bytes(row)
        end = offset + len(raw)
        if offset < 0 or end > len(image) or image[offset:end] != raw:
            raise RuntimeError(f"{image_name}: Ghidra row byte mismatch at 0x{offset:05X}")
        if any(coverage[offset:end]):
            raise RuntimeError(f"{image_name}: overlapping Ghidra listing at 0x{offset:05X}")
        coverage[offset:end] = b"\x01" * len(raw)
        normalized_rows.append(row)
    if not all(coverage):
        raise RuntimeError(f"{image_name}: Ghidra listing has uncovered input bytes")

    observations: list[dict[str, Any]] = []
    rejection_counts: Counter[str] = Counter()
    rejection_examples: list[dict[str, Any]] = []
    stats = {
        "listing_rows": len(rows),
        "listing_bytes_match_BIN": True,
        "full_byte_coverage": True,
        "recognized_axis_helper_calls": 0,
        "recognized_value_helper_calls": 0,
        "unknown_calls_that_clear_state": 0,
        "scalar_C0_calls_denied_by_empty_allowlist": 0,
        "raw_gap_or_byte_barriers": 0,
        "branch_or_return_barriers": 0,
        "axis_state_address_barriers": 0,
        "extended_segment_instructions": 0,
        "extended_context_instructions_skipped": 0,
        "trap_barriers": 0,
        "candidate_rejections": {},
    }
    axes: dict[str, dict[str, Any]] = {}
    pending_pointer: dict[str, Any] | None = None
    block_rows: list[dict[str, str]] = []
    previous_end: int | None = None
    extended_context = False

    def clear_all(flow_barrier: bool = False) -> None:
        nonlocal axes, pending_pointer, block_rows, extended_context
        axes = {}
        pending_pointer = None
        block_rows = []
        if flow_barrier:
            extended_context = False

    def reject(reason: str, row: dict[str, str], extra: dict[str, Any] | None = None) -> None:
        rejection_counts[reason] += 1
        if len(rejection_examples) < 60:
            item = {"image": image_name, "offset": row["offset"], "decode": row["decode"], "reason": reason}
            if extra:
                item.update(extra)
            rejection_examples.append(item)

    for row in normalized_rows:
        offset = int(row["offset"], 16)
        decode = row["decode"]
        lower = decode.strip().lower()
        raw = raw_instruction_bytes(row)
        if previous_end is not None and offset != previous_end:
            stats["raw_gap_or_byte_barriers"] += 1
            clear_all(flow_barrier=True)
        previous_end = offset + len(raw)

        if lower == ".byte" or not lower or "incomplete" in lower or "unknown" in lower:
            stats["raw_gap_or_byte_barriers"] += 1
            clear_all(flow_barrier=True)
            continue

        mnemonic = get_mnemonic(decode)
        if mnemonic in EXTENDED_SEGMENT_MNEMONICS:
            stats["extended_segment_instructions"] += 1
            extended_context = True
            clear_all()
            previous_end = offset + len(raw)
            continue

        if mnemonic == "trap":
            stats["trap_barriers"] += 1
            clear_all(flow_barrier=True)
            previous_end = offset + len(raw)
            continue

        if extended_context:
            # Exclude the rest of a straight-line block after EXTP/EXTS/EXTR.
            # Resume only after a flow/raw barrier proves a new block.
            if is_branch_or_return(decode):
                stats["branch_or_return_barriers"] += 1
                clear_all(flow_barrier=True)
            elif is_call_instruction(decode):
                target = get_call_target(decode)
                if target is None or (target not in AXIS_HELPERS and target not in VALUE_HELPERS):
                    stats["unknown_calls_that_clear_state"] += 1
                    clear_all(flow_barrier=True)
                else:
                    stats["extended_context_instructions_skipped"] += 1
            else:
                stats["extended_context_instructions_skipped"] += 1
            previous_end = offset + len(raw)
            continue

        if pending_pointer is not None and offset - pending_pointer["set_offset"] > R12_FRESHNESS_BYTES:
            pending_pointer = None

        # Check direct writes to the axis helper's scratch indices before
        # taking a new candidate observation.
        if has_axis_state_write(row.get("refs", ""), decode):
            stats["axis_state_address_barriers"] += 1
            axes = {}
            pending_pointer = None

        immediate = mov_r12_immediate(decode)
        if immediate is not None:
            pending_pointer = {"logical_pointer": immediate, "set_offset": offset}
        elif writes_r12(decode):
            pending_pointer = None

        target = get_call_target(decode)
        if target is None and is_call_instruction(decode):
            # Any indirect, conditional, or otherwise unparsed CALL* form is
            # an unknown call boundary and cannot preserve axis state.
            stats["unknown_calls_that_clear_state"] += 1
            clear_all(flow_barrier=True)
            previous_end = offset + len(raw)
            continue
        if target is not None:
            if target in AXIS_HELPERS:
                stats["recognized_axis_helper_calls"] += 1
                family, slot, axis_type = AXIS_HELPERS[target]
                if pending_pointer is None or offset - pending_pointer["set_offset"] > R12_FRESHNESS_BYTES:
                    reject("axis_helper_without_recent_R12_literal", row, {"target": f"0x{target:05X}"})
                    clear_all()
                    previous_end = offset + len(raw)
                    continue
                try:
                    descriptor = decode_counted_axis(
                        image, pending_pointer["logical_pointer"], axis_type, family
                    )
                except Exception as exc:
                    reject("axis_descriptor_rejected", row, {
                        "target": f"0x{target:05X}",
                        "logical_pointer": f"0x{pending_pointer['logical_pointer']:04X}",
                        "detail": str(exc),
                    })
                    clear_all()
                    previous_end = offset + len(raw)
                    continue
                descriptor.update({
                    "family": family,
                    "axis_slot": slot,
                    "helper_target": f"0x{target:05X}",
                    "helper_call_offset": offset,
                    "pointer_set_offset": pending_pointer["set_offset"],
                })
                axes[slot] = descriptor
                pending_pointer = None
                block_rows.append(row)
                continue

            if target in VALUE_HELPERS:
                stats["recognized_value_helper_calls"] += 1
                family, rank, output_type = VALUE_HELPERS[target]
                required_slots = ["axis1"] if rank == 1 else ["axis1", "axis2"]
                compatible = all(slot in axes and axes[slot]["family"] == family for slot in required_slots)
                if rank == 1 and "axis2" in axes:
                    compatible = False
                table_ptr = None if pending_pointer is None else pending_pointer["logical_pointer"]
                reason = None
                if not compatible:
                    reason = "missing_or_cross_family_axis_state"
                elif pending_pointer is None:
                    reason = "value_helper_without_recent_R12_literal"
                elif offset - pending_pointer["set_offset"] > R12_FRESHNESS_BYTES:
                    reason = "value_pointer_R12_literal_stale"
                elif table_ptr is None or not (0 <= table_ptr < 0x4000):
                    reason = "table_pointer_not_in_DPP0_page"
                if reason:
                    reject(reason, row, {"target": f"0x{target:05X}", "table_pointer": table_ptr})
                    clear_all()
                    previous_end = offset + len(raw)
                    continue

                dimensions = [axes[slot]["count"] for slot in required_slots]
                cells = math.prod(dimensions)
                value_width = 1 if output_type == "u8" else 2
                table_length = cells * value_width
                table_offset = (DPP0_VALUE << 14) | int(table_ptr)
                table_end = table_offset + table_length
                if not (
                    DATA_START <= table_offset < DATA_END_EXCLUSIVE
                    and table_end <= DATA_END_EXCLUSIVE
                    and table_offset % value_width == 0
                ):
                    reject("table_bounds_or_alignment_rejected", row, {
                        "table_offset": f"0x{table_offset:05X}",
                        "end_exclusive": f"0x{table_end:05X}",
                        "length_bytes": table_length,
                        "value_type": output_type,
                    })
                    clear_all()
                    previous_end = offset + len(raw)
                    continue
                raw_table = image[table_offset:table_end]
                values = decode_values(raw_table, output_type)
                if len(values) != cells:
                    reject("decoded_cell_count_mismatch", row)
                    clear_all()
                    previous_end = offset + len(raw)
                    continue
                axis_start = min(axes[slot]["pointer_set_offset"] for slot in required_slots)
                context = context_slice(block_rows + [row], axis_start, offset)
                if not context or context[-1]["offset"] != row["offset"]:
                    reject("empty_or_incomplete_code_context", row)
                    clear_all()
                    previous_end = offset + len(raw)
                    continue
                code_sig = [
                    (item["offset"], item["hex"], item["decode"])
                    for item in context
                ]
                observations.append({
                    "image": image_name,
                    "call_offset": offset,
                    "call_offset_hex": f"0x{offset:05X}",
                    "value_helper": f"0x{target:05X}",
                    "family": family,
                    "rank": rank,
                    "table_logical_pointer_if_DPP0_4": table_ptr,
                    "table_offset_if_DPP0_4": table_offset,
                    "table_offset_hex_if_DPP0_4": f"0x{table_offset:05X}",
                    "table_end_exclusive": table_end,
                    "table_end_exclusive_hex": f"0x{table_end:05X}",
                    "table_length_bytes": table_length,
                    "value_encoding": output_type,
                    "dimensions": dimensions,
                    "cell_count": cells,
                    "table_raw_hex": raw_table.hex().upper(),
                    "table_sha256": sha256(raw_table),
                    "values_raw_row_major_or_linear": values,
                    "minimum_raw": min(values) if values else None,
                    "maximum_raw": max(values) if values else None,
                    "axes": {slot: axes[slot] for slot in required_slots},
                    "code_context_start": axis_start,
                    "code_context_end_exclusive": offset + len(raw),
                    "code_context": context,
                    "code_context_signature": code_sig,
                })
                # The value helper consumes the axis state. Do not reuse it in
                # a later call unless a fresh axis call appears.
                clear_all()
                previous_end = offset + len(raw)
                continue

            if 0x1C000 <= target <= 0x1C0FF:
                stats["scalar_C0_calls_denied_by_empty_allowlist"] += 1
            stats["unknown_calls_that_clear_state"] += 1
            clear_all(flow_barrier=True)
            previous_end = offset + len(raw)
            continue

        block_rows.append(row)
        if is_branch_or_return(decode):
            stats["branch_or_return_barriers"] += 1
            clear_all(flow_barrier=True)

    stats["candidate_observations"] = len(observations)
    stats["candidate_rejections"] = dict(rejection_counts)
    stats["rejection_examples"] = rejection_examples
    return observations, stats


def main() -> None:
    verified = json.loads(VERIFIED_JSON.read_text(encoding="utf-8"))
    image_data = {name: path.read_bytes() for name, (path, _) in IMAGES.items()}
    input_manifest = {}
    for name, image in image_data.items():
        if len(image) != 0x20000 or sha256(image) != EXPECTED_SHA[name]:
            raise RuntimeError(f"Input identity mismatch for {name}")
        input_manifest[name] = {
            "path": rel(IMAGES[name][0]),
            "length_bytes": len(image),
            "sha256": sha256(image),
        }

    # Verify the upstream table/source declarations required by this scan.
    declared_sources = verified["source_images"]
    aliases = {"own_5WP4326": "own_0", "OK4326": "OK4326", "AC4329": "AC4329"}
    for image_name, alias in aliases.items():
        if sha256(image_data[image_name]) != declared_sources[alias]["sha256"].upper():
            raise RuntimeError(f"Source JSON image manifest mismatch for {image_name}")

    scan_results: dict[str, list[dict[str, Any]]] = {}
    scanner_stats: dict[str, dict[str, Any]] = {}
    for image_name, image in image_data.items():
        listing_path = IMAGES[image_name][1]
        observations, stats = scan_image(image_name, image, listing_path)
        scan_results[image_name] = observations
        scanner_stats[image_name] = stats

    # Group callsite detections across the three images. Candidates must have
    # the same table address, helper family/shape, Ghidra instruction offsets,
    # raw bytes, and decode context in every image.
    group_keys = {
        (
            item["call_offset"],
            item["table_offset_if_DPP0_4"],
            item["value_helper"],
            item["family"],
            item["value_encoding"],
            tuple(item["dimensions"]),
            tuple(
                (
                    item["axes"][slot]["axis_slot"],
                    item["axes"][slot]["logical_pointer_if_DPP0_4"],
                    item["axes"][slot]["helper_target"],
                    item["axes"][slot]["count"],
                    item["axes"][slot]["count_encoding"],
                )
                for slot in ("axis1", "axis2")
                if slot in item["axes"]
            ),
        )
        for observations in scan_results.values()
        for item in observations
    }
    grouped: dict[tuple[Any, ...], dict[str, dict[str, Any]]] = defaultdict(dict)
    for observations in scan_results.values():
        for item in observations:
            key = (
                item["call_offset"],
                item["table_offset_if_DPP0_4"],
                item["value_helper"],
                item["family"],
                item["value_encoding"],
                tuple(item["dimensions"]),
                tuple(
                    (
                        item["axes"][slot]["axis_slot"],
                        item["axes"][slot]["logical_pointer_if_DPP0_4"],
                        item["axes"][slot]["helper_target"],
                        item["axes"][slot]["count"],
                        item["axes"][slot]["count_encoding"],
                    )
                    for slot in ("axis1", "axis2")
                    if slot in item["axes"]
                ),
            )
            grouped[key][item["image"]] = item

    candidates: list[dict[str, Any]] = []
    rejected_groups: list[dict[str, Any]] = []
    for key in sorted(group_keys, key=lambda k: (k[1], k[0], k[2])):
        images_present = grouped[key]
        if set(images_present) != set(IMAGES):
            rejected_groups.append({
                "call_offset_hex": f"0x{key[0]:05X}",
                "table_offset_hex_if_DPP0_4": f"0x{key[1]:05X}",
                "reason": "candidate_not_found_in_all_three_Ghidra_images",
                "images_found": sorted(images_present),
            })
            continue
        signatures = {
            name: item["code_context_signature"]
            for name, item in images_present.items()
        }
        if len({json.dumps(value, sort_keys=True) for value in signatures.values()}) != 1:
            rejected_groups.append({
                "call_offset_hex": f"0x{key[0]:05X}",
                "table_offset_hex_if_DPP0_4": f"0x{key[1]:05X}",
                "reason": "candidate_code_context_not_byte_and_decode_identical_all_three",
                "images_found": sorted(images_present),
            })
            continue
        # Conflicting shapes for the same table address are rejected below.
        per_image = {}
        for name, item in images_present.items():
            per_image[name] = {
                "length_bytes": item["table_length_bytes"],
                "raw_hex": item["table_raw_hex"],
                "sha256": item["table_sha256"],
                "values_raw": item["values_raw_row_major_or_linear"],
                "minimum_raw": item["minimum_raw"],
                "maximum_raw": item["maximum_raw"],
                "axes": item["axes"],
            }
        candidates.append({
            "candidate_id": f"call_{key[0]:05X}_table_{key[1]:05X}_helper_{key[2]:05X}",
            "call_offset": key[0],
            "call_offset_hex": f"0x{key[0]:05X}",
            "status": "STRUCTURE_VERIFIED_BY_STRAIGHT_LINE_RAW_EVIDENCE",
            "physical_semantics": "UNPROVEN",
            "engineering_units": "UNPROVEN",
            "execution_status": "STATIC_STRAIGHT_LINE_CONTEXT_ONLY",
            "table_offset_if_DPP0_4": key[1],
            "table_offset_hex_if_DPP0_4": f"0x{key[1]:05X}",
            "table_end_exclusive": key[1] + images_present["own_5WP4326"]["table_length_bytes"],
            "table_end_exclusive_hex": f"0x{key[1] + images_present['own_5WP4326']['table_length_bytes']:05X}",
            "value_helper": key[2],
            "helper_family": key[3],
            "value_encoding": key[4],
            "dimensions": list(key[5]),
            "cell_count": math.prod(key[5]),
            "layout": "row-major for 2D helper family; linear for 1D, without a physical meaning",
            "address_mapping_status": "CONDITIONAL_ON_DPP0_EQUALS_4",
            "per_image": per_image,
            "code_context": images_present["own_5WP4326"]["code_context"],
            "code_context_byte_and_decode_identical_all_three": True,
        })

    # Reject any table address that has conflicting helper type/dimensions.
    by_address: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        by_address[candidate["table_offset_if_DPP0_4"]].append(candidate)
    conflicting_addresses = []
    for address, group in by_address.items():
        shapes = {(tuple(c["dimensions"]), c["value_encoding"]) for c in group}
        if len(shapes) > 1:
            conflicting_addresses.append(address)
    for candidate in candidates:
        if candidate["table_offset_if_DPP0_4"] in conflicting_addresses:
            candidate["status"] = "REJECTED_CONFLICTING_DIMENSIONS_AT_ADDRESS"
            rejected_groups.append({
                "table_offset_hex_if_DPP0_4": candidate["table_offset_hex_if_DPP0_4"],
                "candidate_id": candidate["candidate_id"],
                "reason": "multiple_shapes_detected_at_same_table_address",
            })
    accepted = [
        c for c in candidates
        if c["status"] == "STRUCTURE_VERIFIED_BY_STRAIGHT_LINE_RAW_EVIDENCE"
    ]
    unique_views: dict[tuple[Any, ...], dict[str, Any]] = {}
    for candidate in accepted:
        unique_views.setdefault(lookup_view_key(candidate), candidate)
    view_ids = {
        key: f"view_{index:02d}_{key[0]:05X}"
        for index, key in enumerate(sorted(unique_views), start=1)
    }
    view_calls: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for candidate in accepted:
        key = lookup_view_key(candidate)
        candidate["lookup_view_id"] = view_ids[key]
        view_calls[key].append(candidate)
    shared_lookup_views = [
        {
            "lookup_view_id": view_ids[key],
            "table_offset_hex_if_DPP0_4": f"0x{key[0]:05X}",
            "callsite_ids": sorted(c["candidate_id"] for c in calls),
            "call_offsets": sorted(c["call_offset_hex"] for c in calls),
        }
        for key, calls in sorted(view_calls.items())
        if len(calls) > 1
    ]
    axis_signatures_match_across_images = all(
        len({lookup_view_key(candidate)[4][image_index][1] for image_index in range(len(IMAGES))}) == 1
        for candidate in accepted
    )
    unique_view_cells_total = sum(
        candidate["cell_count"] for candidate in unique_views.values()
    )

    # Read source hashes again before outputs to prove the raw input files did
    # not change during the scan.
    source_after = {}
    for name, (path, _) in IMAGES.items():
        data = path.read_bytes()
        source_after[name] = {"length_bytes": len(data), "sha256": sha256(data)}
    source_unchanged = all(
        source_after[name]["sha256"] == input_manifest[name]["sha256"]
        and source_after[name]["length_bytes"] == input_manifest[name]["length_bytes"]
        for name in IMAGES
    )
    if not source_unchanged:
        raise RuntimeError("A source image changed during the scan")

    report = {
        "title": "Strict straight-line C166 raw table candidates",
        "date": "2026-11-04",
        "scope": "Ghidra-final decoded listing + direct BIN bytes; no physical-unit assignment.",
        "input_images": input_manifest,
        "input_hashes_match_verified_structures_manifest": True,
        "scan_policy": {
            "normal_axis_helpers": {
                "axis1": {"C264": "u8", "C2B4": "u16le"},
                "axis2": {"C302": "u16le", "C354": "u8"},
            },
            "normal_value_helpers": {
                "C3A8": {"rank": 1, "type": "u8"},
                "C3C4": {"rank": 1, "type": "u16le"},
                "C3DE": {"rank": 2, "type": "u8"},
                "C42C": {"rank": 2, "type": "u16le"},
            },
            "discrete_axis_helpers": {
                "axis1": {"C4BA": "u8", "C50A": "u16le"},
                "axis2": {"C4E0": "u8"},
            },
            "discrete_value_helpers": {
                "C532": {"rank": 1, "type": "u8"},
                "C53E": {"rank": 1, "type": "u16le"},
                "C54A": {"rank": 2, "type": "u8"},
            },
            "axis_pointer_freshness_bytes": R12_FRESHNESS_BYTES,
            "axis_node_count_range": [1, MAX_AXIS_NODES],
            "normal_axis_monotonicity": "strictly increasing",
            "discrete_axis_monotonicity": "nondecreasing",
            "tables_allowed_range_half_open": ["0x10000", "0x125EA"],
            "u16_table_alignment": "even offset required",
            "axis_state_address_barriers": {
                "addresses": sorted(AXIS_STATE_ADDRESSES),
                "detection": "write refs or any textual operand mention (direction may be unclear)",
            },
            "extended_segment_instructions": sorted(EXTENDED_SEGMENT_MNEMONICS),
            "extended_segment_policy": "skip rest of block until branch, return, raw gap, or unknown call",
            "trap_policy": "TRAP clears axis and pointer state",
            "unparsed_CALL_mnemonics": "all CALL* forms without a single explicit 0x target are unknown-call barriers",
            "u16_axis_alignment": "even physical offset required",
            "safe_C0xx_scalar_call_allowlist": sorted(SAFE_SCALAR_C0_CALLS),
            "unknown_calls": "clear axis and pointer state",
            "jumps_returns_byte_rows_raw_gaps": "clear all state",
            "candidate_context": "must be decoded and raw-byte identical across own/OK/AC",
        },
        "scan_statistics_by_image": scanner_stats,
        "accepted_candidates": accepted,
        "shared_lookup_views": shared_lookup_views,
        "rejected_candidate_groups": rejected_groups,
        "candidate_counting": {
            "accepted_rows_are_callsite_evidence": True,
            "callsite_evidence_count": len(accepted),
            "unique_callsite_count": len({c["call_offset"] for c in accepted}),
            "unique_table_start_count_if_DPP0_4": len({c["table_offset_if_DPP0_4"] for c in accepted}),
            "unique_lookup_view_count": len(unique_views),
            "unique_lookup_view_cells_total": unique_view_cells_total,
            "lookup_view_identity": "table start + value encoding + dimensions + helper family + each image's axis slot, pointer, helper, encoding, count, and raw axis SHA-256",
            "axis_signatures_identical_across_own_OK_AC": axis_signatures_match_across_images,
            "duplicate_calls_share_lookup_view_id": True,
            "shared_lookup_view_count": len(shared_lookup_views),
        },
        "result_summary": {
            "candidate_observations": sum(s["candidate_observations"] for s in scanner_stats.values()),
            "accepted_cross_image_structures": len(accepted),
            "accepted_cross_image_structures_counting": "callsite evidence; not deduplicated table count",
            "accepted_callsite_evidence_count": len(accepted),
            "unique_callsite_count": len({c["call_offset"] for c in accepted}),
            "unique_table_start_count_if_DPP0_4": len({c["table_offset_if_DPP0_4"] for c in accepted}),
            "unique_lookup_view_count": len(unique_views),
            "rejected_groups": len(rejected_groups),
            "accepted_cells_total": sum(c["cell_count"] for c in accepted),
            "unique_lookup_view_cells_total": unique_view_cells_total,
            "shared_lookup_view_count": len(shared_lookup_views),
            "axis_signatures_identical_across_own_OK_AC": axis_signatures_match_across_images,
            "source_bins_unchanged": source_unchanged,
            "no_units_or_engine_function_names_inferred": True,
        },
        "context_only": {
            "existing_12_table_catalog_modified": False,
            "discrete_phase_trim_table_13_catalog_modified": False,
            "interpretation": "These are additional strict raw-structure candidates; they are not merged into prior catalogs.",
        },
        "limits": [
            "A candidate is a structurally consistent lookup call in a straight-line basic block, not a proven complete engine function.",
            "Accepted candidate rows count call-site evidence. Multiple calls can share one table start and one deduplicated lookup_view_id.",
            "DPP0=4 is an explicit conditional mapping assumption; Ghidra DPP context remains unknown.",
            "Unknown calls and branches intentionally discard tracked axis state, even if a looser analyzer could reconnect it.",
            "No engineering units, control roles, safe tune labels, or physical behavior are inferred.",
        ],
    }

    csv_rows: list[list[Any]] = []
    for candidate in accepted:
        per = candidate["per_image"]
        cross = {}
        for first, second, label in (
            ("own_5WP4326", "OK4326", "own_vs_OK"),
            ("own_5WP4326", "AC4329", "own_vs_AC"),
            ("OK4326", "AC4329", "OK_vs_AC"),
        ):
            diffs = diff_indices(per[first]["values_raw"], per[second]["values_raw"])
            cross[label] = diffs
        csv_rows.append([
            candidate["candidate_id"],
            candidate["call_offset_hex"],
            candidate["lookup_view_id"],
            candidate["status"],
            candidate["table_offset_hex_if_DPP0_4"],
            candidate["table_end_exclusive_hex"],
            candidate["value_helper"],
            candidate["helper_family"],
            candidate["value_encoding"],
            "x".join(str(x) for x in candidate["dimensions"]),
            candidate["cell_count"],
            candidate["engineering_units"],
            per["own_5WP4326"]["sha256"],
            per["OK4326"]["sha256"],
            per["AC4329"]["sha256"],
            len(cross["own_vs_OK"]),
            len(cross["own_vs_AC"]),
            len(cross["OK_vs_AC"]),
            ",".join(str(x) for x in cross["OK_vs_AC"]),
        ])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    with OUT_CSV.open(
        "w", newline="", encoding="utf-8-sig"
    ) as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow([
            "candidate_id", "call_offset", "lookup_view_id", "status", "table_offset_if_DPP0_4", "end_exclusive",
            "value_helper", "family", "value_type", "dimensions", "cells",
            "engineering_units", "own_sha256", "OK_sha256", "AC_sha256",
            "own_vs_OK_diff_cells", "own_vs_AC_diff_cells", "OK_vs_AC_diff_cells",
            "OK_vs_AC_diff_indices",
        ])
        writer.writerows(csv_rows)
    print(
        json.dumps(
            report["result_summary"],
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
