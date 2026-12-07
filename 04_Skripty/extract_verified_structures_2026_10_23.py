#!/usr/bin/env python3
"""Extract byte-verified table and axis structures from three Felicia ECU dumps.

The script is intentionally read-only for its source dumps. It writes only new
artifacts into 03_Analyzy/RE_2026-10-23/offline_next/structures/.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any


BASE = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE / "03_Analyzy" / "RE_2026-10-23" / "offline_next" / "structures"
GHIDRA_DIR = BASE / "03_Analyzy" / "RE_2026-10-22" / "ghidra_final"

INPUTS = {
    "own_0": {
        "path": BASE / "01_Originalni_dumpy" / "AM27C010@PLCC32(0).BIN",
        "sha256": "67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06",
    },
    "OK4326": {
        "path": BASE / "02_Stazene_podklady" / "AM27C010@PLCC32 felicia.BIN",
        "sha256": "c852f0d413a6c8b5bdb2dda33b7c1fd7010ce78a486fbec67e8ca70bec179fa7",
    },
    "AC4329": {
        "path": BASE
        / "01_Originalni_dumpy"
        / "AM27C010@PLCC32(1.3MPI 50kw)(klimatizace)(5WP4329 06)(047 906 030 N)(Benzin SIMONS2.3D.BIN",
        "sha256": "5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056",
    },
}

# Offset ranges are half-open file/ROM offsets. These are the Ghidra-final
# function boundaries checked against raw bytes by the analysis pass.
HELPER_RANGES = {
    0x1C264: (0x1C264, 0x1C2B4, "axis_u8_first"),
    0x1C2B4: (0x1C2B4, 0x1C302, "axis_u16_first"),
    0x1C354: (0x1C354, 0x1C3A8, "axis_u8_second"),
    0x1C3A8: (0x1C3A8, 0x1C3C4, "lookup_u8_1d"),
    0x1C3DE: (0x1C3DE, 0x1C42C, "lookup_u8_2d"),
    0x1C42C: (0x1C42C, 0x1C476, "lookup_u16_2d"),
    0x1C476: (0x1C476, 0x1C498, "interpolate_axis1"),
    0x1C498: (0x1C498, 0x1C4BA, "interpolate_axis2"),
}


def ev(
    label: str,
    start: int,
    raw_hex: str,
    helper: int,
    pointer: int,
    input_address: int | None,
    role: str,
) -> dict[str, Any]:
    return {
        "label": label,
        "start_offset": start,
        "raw_hex_expected": raw_hex.upper(),
        "helper_target_expected": helper,
        "pointer_expected": pointer,
        "input_memory_address": input_address,
        "role": role,
    }


# These are concrete raw instruction sequences, not conclusions copied from
# old map labels. Each sequence includes MOV R12,#pointer and the direct CALLS;
# axis sequences also include the R13 input load where it is adjacent.
STRUCTURE_SPECS: list[dict[str, Any]] = [
    {
        "id": "rom_11eac_u16_16x16",
        "table_offset": 0x11EAC,
        "value_type": "u16le",
        "dimensions": [16, 16],
        "layout": "row_major_axis1_rows_axis2_columns",
        "axes": [
            {"role": "axis1_row", "offset": 0x1099A, "count_type": "u16le", "value_type": "u16le"},
            {"role": "axis2_column", "offset": 0x107A1, "count_type": "u8", "value_type": "u8"},
        ],
        "table_helper": 0x1C42C,
        "caller_evidence": [
            ev("axis1_u16_from_E002", 0x041A6, "E6FC9A09F2FD02E0DA01B4C2", 0x1C2B4, 0x099A, 0xE002, "axis1_lookup"),
            ev("axis2_u8_from_E258", 0x041B6, "E6FCA107C2FD58E2DA0154C3", 0x1C354, 0x07A1, 0xE258, "axis2_lookup_branch_a"),
            ev("axis2_u8_from_E01B", 0x041C4, "E6FCA107C2FD1BE0DA0154C3", 0x1C354, 0x07A1, 0xE01B, "axis2_lookup_branch_b"),
            ev("table_u16_2d", 0x041D0, "E6FCAC1EDA012CC4", 0x1C42C, 0x1EAC, None, "table_lookup"),
        ],
    },
    {
        "id": "rom_111ba_u8_16x16",
        "table_offset": 0x111BA,
        "value_type": "u8",
        "dimensions": [16, 16],
        "layout": "row_major_axis1_rows_axis2_columns",
        "axes": [
            {"role": "axis1_row", "offset": 0x10AF6, "count_type": "u16le", "value_type": "u16le"},
            {"role": "axis2_column", "offset": 0x1081D, "count_type": "u8", "value_type": "u8"},
        ],
        "table_helper": 0x1C3DE,
        "caller_evidence": [
            ev("axis1_u16_from_E002", 0x04244, "E6FCF60AF2FD02E0DA01B4C2", 0x1C2B4, 0x0AF6, 0xE002, "axis1_lookup"),
            ev("axis2_u8_from_E258", 0x04250, "E6FC1D08C2FD58E2DA0154C3", 0x1C354, 0x081D, 0xE258, "axis2_lookup"),
            ev("table_u8_2d", 0x0425C, "E6FCBA11DA01DEC3", 0x1C3DE, 0x11BA, None, "table_lookup"),
        ],
    },
    {
        "id": "rom_10d31_u8_len4",
        "table_offset": 0x10D31,
        "value_type": "u8",
        "dimensions": [4],
        "layout": "one_dimensional",
        "axes": [
            {"role": "axis1_index", "offset": 0x10652, "count_type": "u8", "value_type": "u8"},
        ],
        "table_helper": 0x1C3A8,
        "caller_evidence": [
            ev("axis1_u8_from_E24E", 0x09724, "E6FC5206C2FD4EE2DA0164C2", 0x1C264, 0x0652, 0xE24E, "axis1_lookup"),
            ev("table_u8_1d", 0x09730, "E6FC310DDA01A8C3", 0x1C3A8, 0x0D31, None, "table_lookup"),
        ],
    },
    {
        "id": "rom_10d35_u8_3x8",
        "table_offset": 0x10D35,
        "value_type": "u8",
        "dimensions": [3, 8],
        "layout": "row_major_axis1_rows_axis2_columns",
        "axes": [
            {"role": "axis1_row", "offset": 0x109E0, "count_type": "u16le", "value_type": "u16le"},
            {"role": "axis2_column", "offset": 0x10661, "count_type": "u8", "value_type": "u8"},
        ],
        "table_helper": 0x1C3DE,
        "caller_evidence": [
            ev("axis1_u16_from_E002", 0x093F0, "E6FCE009F2FD02E0DA01B4C2", 0x1C2B4, 0x09E0, 0xE002, "axis1_lookup"),
            ev("axis2_u8_from_E253", 0x093FC, "E6FC6106C2FD53E2DA0154C3", 0x1C354, 0x0661, 0xE253, "axis2_lookup"),
            ev("table_u8_2d", 0x09408, "E6FC350DDA01DEC3", 0x1C3DE, 0x0D35, None, "table_lookup"),
        ],
    },
    {
        "id": "rom_11570_u8_4x4",
        "table_offset": 0x11570,
        "value_type": "u8",
        "dimensions": [4, 4],
        "layout": "row_major_axis1_rows_axis2_columns",
        "axes": [
            {"role": "axis1_row", "offset": 0x10B18, "count_type": "u16le", "value_type": "u16le"},
            {"role": "axis2_column", "offset": 0x1065C, "count_type": "u8", "value_type": "u8"},
        ],
        "table_helper": 0x1C3DE,
        "caller_evidence": [
            ev("axis1_u16_from_E002", 0x086B6, "E6FC180BF2FD02E0DA01B4C2", 0x1C2B4, 0x0B18, 0xE002, "axis1_lookup"),
            ev("axis2_u8_from_E253", 0x086EE, "E6FC5C06C2FD53E2DA0154C3", 0x1C354, 0x065C, 0xE253, "axis2_lookup"),
            ev("table_u8_2d", 0x086FA, "E6FC7015DA01DEC3", 0x1C3DE, 0x1570, None, "table_lookup"),
        ],
    },
    {
        "id": "rom_10c50_u8_len16",
        "table_offset": 0x10C50,
        "value_type": "u8",
        "dimensions": [16],
        "layout": "one_dimensional",
        "axes": [
            {"role": "axis1_index", "offset": 0x1099A, "count_type": "u16le", "value_type": "u16le"},
        ],
        "table_helper": 0x1C3A8,
        "caller_evidence": [
            ev("axis1_u16_from_E002", 0x0426A, "E6FC9A09F2FD02E0DA01B4C2", 0x1C2B4, 0x099A, 0xE002, "axis1_lookup"),
            ev("table_u8_1d", 0x04276, "E6FC500CDA01A8C3", 0x1C3A8, 0x0C50, None, "table_lookup"),
        ],
    },
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fmt_addr(value: int | None) -> str | None:
    return None if value is None else f"0x{value:05X}"


def decode_values(raw: bytes, value_type: str) -> list[int]:
    if value_type == "u8":
        return list(raw)
    if value_type == "u16le":
        if len(raw) % 2:
            raise ValueError("u16le byte range has odd length")
        return [raw[i] | (raw[i + 1] << 8) for i in range(0, len(raw), 2)]
    raise ValueError(f"Unsupported value type: {value_type}")


def parse_axis(image: bytes, spec: dict[str, Any], expected_count: int) -> dict[str, Any]:
    offset = spec["offset"]
    count_type = spec["count_type"]
    count_size = 2 if count_type == "u16le" else 1
    if offset + count_size > len(image):
        raise ValueError(f"Axis header at {offset:#x} is outside input")
    count_raw = image[offset : offset + count_size]
    count = decode_values(count_raw, count_type)[0]
    if count != expected_count:
        raise ValueError(
            f"Axis {offset:#x} has count {count}, expected {expected_count}"
        )
    body_offset = offset + count_size
    body_size = count * (2 if spec["value_type"] == "u16le" else 1)
    end = body_offset + body_size
    if end > len(image):
        raise ValueError(f"Axis {offset:#x} body is outside input")
    raw = image[offset:end]
    body = image[body_offset:end]
    values = decode_values(body, spec["value_type"])
    return {
        "role": spec["role"],
        "offset": offset,
        "logical_pointer_if_DPP0_4": (offset - 0x10000) if 0x10000 <= offset < 0x14000 else None,
        "physical_rom_file_offset_if_DPP0_4": offset if 0x10000 <= offset < 0x14000 else None,
        "address_mapping_status": "CONDITIONAL_ON_DPP0_EQUALS_4",
        "count_type": count_type,
        "count_raw_hex": count_raw.hex().upper(),
        "count": count,
        "value_type": spec["value_type"],
        "values_offset": body_offset,
        "end_exclusive": end,
        "raw_hex": raw.hex().upper(),
        "raw_sha256": sha256(raw),
        "values_raw": values,
        "values_min_raw": min(values) if values else None,
        "values_max_raw": max(values) if values else None,
        "strictly_increasing": all(a < b for a, b in zip(values, values[1:])),
    }


def parse_listing(dump_name: str) -> dict[int, dict[str, str]]:
    path = GHIDRA_DIR / dump_name / "listing.tsv"
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        records = csv.DictReader(file, delimiter="\t")
        out: dict[int, dict[str, str]] = {}
        for row in records:
            if not row.get("offset"):
                continue
            out[int(row["offset"], 16)] = row
        return out


def target_from_call(raw: bytes) -> int | None:
    if len(raw) != 4 or raw[0] != 0xDA:
        return None
    return (raw[1] << 16) | raw[2] | (raw[3] << 8)


def crosscheck_call(
    image: bytes,
    listing: dict[int, dict[str, str]],
    call_offset: int,
    expected_call: bytes,
    expected_target: int,
) -> dict[str, Any]:
    row = listing.get(call_offset)
    if row is None:
        return {
            "status": "NO_GHIDRA_ROW",
            "row_hex": None,
            "decode": None,
            "ghidra_target": None,
            "line_bytes_match_input": None,
            "raw_call_bytes_match_expected": image[call_offset : call_offset + 4] == expected_call,
        }
    text_hex = re.sub(r"[^0-9A-Fa-f]", "", row.get("hex", ""))
    line_raw = bytes.fromhex(text_hex) if len(text_hex) % 2 == 0 else b""
    line_matches_input = image[call_offset : call_offset + len(line_raw)] == line_raw
    decode = row.get("decode", "")
    match = re.search(r"\bcalls?\s+0x([0-9a-f]+)", decode, re.IGNORECASE)
    ghidra_target = int(match.group(1), 16) if match else None
    if ghidra_target == expected_target:
        status = "CONFIRMS_TARGET"
    elif decode.strip().lower() == ".byte":
        status = "BYTE_NOT_DECODED_AS_CALL"
    elif not decode:
        status = "EMPTY_DECODE"
    else:
        status = "DOES_NOT_CONFIRM_TARGET"
    return {
        "status": status,
        "row_hex": row.get("hex"),
        "decode": decode,
        "ghidra_target": ghidra_target,
        "line_bytes_match_input": line_matches_input,
        "raw_call_bytes_match_expected": image[call_offset : call_offset + 4] == expected_call,
    }


def value_at(values: list[int], index: int) -> int:
    if index < 0 or index >= len(values):
        raise ValueError(f"Axis index {index} outside {len(values)} values")
    return values[index]


def main() -> int:
    images: dict[str, bytes] = {}
    input_meta: dict[str, dict[str, Any]] = {}
    listings: dict[str, dict[int, dict[str, str]]] = {}

    for name, spec in INPUTS.items():
        path = spec["path"]
        data = path.read_bytes()
        digest = sha256(data)
        if len(data) != 131072:
            raise ValueError(f"{path} is {len(data)} bytes, expected 131072")
        if digest != spec["sha256"]:
            raise ValueError(f"Unexpected SHA-256 for {path}: {digest}")
        images[name] = data
        input_meta[name] = {
            "path": str(path.relative_to(BASE)),
            "length_bytes": len(data),
            "sha256": digest,
        }
        listings[name] = parse_listing(name)

    # Check that the Ghidra final package records full-byte reconstruction for
    # the same images before its listings are used as a secondary decode view.
    verification_path = GHIDRA_DIR / "verification.json"
    verification = json.loads(verification_path.read_text(encoding="utf-8"))
    ghidra_checks: dict[str, Any] = {}
    for item in verification.get("results", []):
        name = item.get("alias")
        if name in images:
            if item.get("sha256") != input_meta[name]["sha256"]:
                raise ValueError(f"Ghidra verification hash mismatch for {name}")
            if item.get("reconstructed_length") != 131072 or not item.get("all_exported_bytes_match"):
                raise ValueError(f"Ghidra full-byte verification failed for {name}")
            ghidra_checks[name] = {
                "reconstructed_length": item.get("reconstructed_length"),
                "sha256": item.get("sha256"),
                "all_exported_bytes_match": item.get("all_exported_bytes_match"),
                "probe_count": len(item.get("probes", {})),
            }
    if set(ghidra_checks) != set(images):
        raise ValueError("Ghidra verification.json does not contain all three source images")

    helper_inventory: dict[str, Any] = {}
    for helper, (start, end, role) in HELPER_RANGES.items():
        raw_by_dump = {name: data[start:end] for name, data in images.items()}
        if len({raw for raw in raw_by_dump.values()}) != 1:
            raise ValueError(f"Helper body {helper:#x} differs among inputs")
        helper_inventory[f"0x{helper:06X}"] = {
            "role_from_static_lookup_analysis": role,
            "start_offset": start,
            "end_exclusive": end,
            "length_bytes": end - start,
            "sha256": sha256(raw_by_dump["own_0"]),
            "raw_hex": raw_by_dump["own_0"].hex().upper(),
            "byte_equal_across_all_inputs": True,
        }

    structures: list[dict[str, Any]] = []
    cell_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []

    for spec in STRUCTURE_SPECS:
        table_offset = spec["table_offset"]
        value_type = spec["value_type"]
        dimensions = spec["dimensions"]
        rank = len(dimensions)
        cell_count = 1
        for n in dimensions:
            cell_count *= n
        cell_size = 2 if value_type == "u16le" else 1
        table_length = cell_count * cell_size
        table_end = table_offset + table_length
        if table_end > 131072:
            raise ValueError(f"Table {spec['id']} extends outside image")

        per_image: dict[str, Any] = {}
        parsed_axes_by_image: dict[str, list[dict[str, Any]]] = {}
        table_values_by_image: dict[str, list[int]] = {}
        table_raw_by_image: dict[str, bytes] = {}
        for name, image in images.items():
            table_raw = image[table_offset:table_end]
            table_values = decode_values(table_raw, value_type)
            if len(table_values) != cell_count:
                raise ValueError(f"Bad number of cells in {spec['id']} for {name}")
            axis_parsed: list[dict[str, Any]] = []
            for i, axis_spec in enumerate(spec["axes"]):
                axis_parsed.append(parse_axis(image, axis_spec, dimensions[i]))
            table_raw_by_image[name] = table_raw
            table_values_by_image[name] = table_values
            parsed_axes_by_image[name] = axis_parsed
            per_image[name] = {
                "table_raw_hex": table_raw.hex().upper(),
                "table_sha256": sha256(table_raw),
                "values_raw": table_values,
                "minimum_raw": min(table_values) if table_values else None,
                "maximum_raw": max(table_values) if table_values else None,
                "axes": axis_parsed,
            }

        reference_raw = table_raw_by_image["own_0"]
        reference_axes = parsed_axes_by_image["own_0"]
        cross_dump = {
            "table_bytes_equal_all_three": all(raw == reference_raw for raw in table_raw_by_image.values()),
            "axis_descriptor_bytes_equal_all_three": all(
                parsed_axes_by_image[name] == reference_axes for name in images
            ),
            "per_image_table_equal_to_own_0": {
                name: table_raw_by_image[name] == reference_raw for name in images
            },
            "per_image_axes_equal_to_own_0": {
                name: parsed_axes_by_image[name] == reference_axes for name in images
            },
        }

        evidence_out: list[dict[str, Any]] = []
        for evidence in spec["caller_evidence"]:
            expected_sequence = bytes.fromhex(evidence["raw_hex_expected"])
            call_bytes = expected_sequence[-4:]
            call_offset = evidence["start_offset"] + len(expected_sequence) - 4
            decoded_target = target_from_call(call_bytes)
            if decoded_target != evidence["helper_target_expected"]:
                raise ValueError(f"Bad expected CALLS encoding in {spec['id']}:{evidence['label']}")
            if expected_sequence[0:2] != b"\xE6\xFC":
                raise ValueError(f"Caller sequence lacks MOV R12,#imm16: {evidence['label']}")
            pointer = expected_sequence[2] | (expected_sequence[3] << 8)
            if pointer != evidence["pointer_expected"]:
                raise ValueError(f"Pointer mismatch in caller sequence {evidence['label']}")
            item: dict[str, Any] = {
                "label": evidence["label"],
                "role": evidence["role"],
                "sequence_start_offset": evidence["start_offset"],
                "call_offset": call_offset,
                "helper_target": evidence["helper_target_expected"],
                "pointer_raw16": evidence["pointer_expected"],
                "input_memory_address_only": evidence["input_memory_address"],
                "expected_raw_sequence_hex": evidence["raw_hex_expected"],
                "per_image": {},
                "execution_status": "UNPROVEN_FROM_STATIC_BYTES_ALONE",
            }
            for name, image in images.items():
                observed = image[evidence["start_offset"] : evidence["start_offset"] + len(expected_sequence)]
                if observed != expected_sequence:
                    raise ValueError(
                        f"Caller evidence changed for {name} {spec['id']} {evidence['label']}: "
                        f"{observed.hex().upper()}"
                    )
                item["per_image"][name] = {
                    "observed_raw_sequence_hex": observed.hex().upper(),
                    "matches_expected": True,
                    "ghidra_listing": crosscheck_call(
                        image,
                        listings[name],
                        call_offset,
                        call_bytes,
                        evidence["helper_target_expected"],
                    ),
                }
            evidence_out.append(item)

        def helper_code_ref(helper: int) -> dict[str, Any]:
            if helper not in HELPER_RANGES:
                raise ValueError(f"Missing raw helper range {helper:#x}")
            start, end, role = HELPER_RANGES[helper]
            return {
                "target": helper,
                "role_from_static_lookup_analysis": role,
                "code_start": start,
                "code_end_exclusive": end,
                "sha256": helper_inventory[f"0x{helper:06X}"]["sha256"],
                "byte_equal_across_all_inputs": True,
            }

        axis_helper_targets = []
        for axis in spec["axes"]:
            if axis["count_type"] == "u16le":
                axis_helper_targets.append(0x1C2B4 if axis["role"].startswith("axis1") else 0x1C302)
            else:
                axis_helper_targets.append(0x1C264 if axis["role"].startswith("axis1") else 0x1C354)
        required_helpers = list(dict.fromkeys(axis_helper_targets + [spec["table_helper"]]))
        # One-dimensional and two-dimensional lookup helpers call these common
        # integer interpolators; include their raw function bytes as evidence.
        if spec["table_helper"] in (0x1C3A8, 0x1C3DE, 0x1C42C):
            required_helpers.extend([0x1C476, 0x1C498] if spec["table_helper"] != 0x1C3A8 else [0x1C476])
        required_helpers = list(dict.fromkeys(required_helpers))

        for index in range(cell_count):
            if rank == 1:
                coordinates = [index]
                row_index: int | None = None
                column_index: int | None = index
            else:
                row_index, column_index = divmod(index, dimensions[1])
                coordinates = [row_index, column_index]
            axis_values = []
            for axis_index, axis in enumerate(reference_axes):
                axis_values.append(value_at(axis["values_raw"], coordinates[axis_index]))
            values = {name: table_values_by_image[name][index] for name in images}
            cell_rows.append(
                {
                    "structure_id": spec["id"],
                    "table_offset_hex": fmt_addr(table_offset),
                    "value_type": value_type,
                    "rank": rank,
                    "dimension_0": dimensions[0],
                    "dimension_1": dimensions[1] if rank > 1 else "",
                    "cell_index_flat": index,
                    "row_index_axis1": "" if row_index is None else row_index,
                    "column_index_axis2": "" if column_index is None else column_index,
                    "axis1_value_raw": axis_values[0] if axis_values else "",
                    "axis2_value_raw": axis_values[1] if len(axis_values) > 1 else "",
                    "own_0_value_raw": values["own_0"],
                    "OK4326_value_raw": values["OK4326"],
                    "AC4329_value_raw": values["AC4329"],
                    "all_three_cell_values_equal": len(set(values.values())) == 1,
                    "semantic_status": "UNPROVEN",
                    "raw_unit": "UNKNOWN",
                }
            )

        struct = {
            "id": spec["id"],
            "table_offset": table_offset,
            "table_end_exclusive": table_end,
            "table_length_bytes": table_length,
            "value_type": value_type,
            "rank": rank,
            "dimensions": dimensions,
            "layout": spec["layout"],
            "layout_evidence": (
                "C166 lookup helper indexes row-major as axis1_index * axis2_count + axis2_index; "
                "for rank-1 structures it uses the axis1 index directly."
                if rank == 2
                else "One-dimensional lookup uses the axis1 index directly."
            ),
            "raw_unit": "UNKNOWN",
            "semantic_status": "UNPROVEN",
            "per_image_raw": per_image,
            "cross_dump": cross_dump,
            "helper_code_evidence": [helper_code_ref(helper) for helper in required_helpers],
            "caller_byte_evidence": evidence_out,
            "logical_pointer_if_DPP0_4": table_offset - 0x10000 if 0x10000 <= table_offset < 0x14000 else None,
            "physical_rom_file_offset_if_DPP0_4": table_offset if 0x10000 <= table_offset < 0x14000 else None,
            "physical_address_status": "CONDITIONAL_ON_DPP0_EQUALS_4; file offset is not a board-level bus measurement",
        }
        structures.append(struct)

        axis_summary = "; ".join(
            f"{axis['role']}={axis['offset']:#07x}:{axis['value_type']} count_header={axis['count_type']}"
            for axis in spec["axes"]
        )
        call_summary = "; ".join(
            f"{e['call_offset']:#07x}->{e['helper_target']:#08x}"
            for e in evidence_out
        )
        summary_rows.append(
            {
                "structure_id": spec["id"],
                "table_offset_hex": fmt_addr(table_offset),
                "table_end_exclusive_hex": fmt_addr(table_end),
                "table_length_bytes": table_length,
                "value_type": value_type,
                "rank": rank,
                "dimensions": "x".join(str(n) for n in dimensions),
                "layout": spec["layout"],
                "axes": axis_summary,
                "table_helper": f"0x{spec['table_helper']:06X}",
                "own_0_table_sha256": per_image["own_0"]["table_sha256"],
                "OK4326_table_sha256": per_image["OK4326"]["table_sha256"],
                "AC4329_table_sha256": per_image["AC4329"]["table_sha256"],
                "table_equal_all_three": cross_dump["table_bytes_equal_all_three"],
                "axes_equal_all_three": cross_dump["axis_descriptor_bytes_equal_all_three"],
                "caller_offsets_and_targets": call_summary,
                "raw_unit": "UNKNOWN",
                "semantic_status": "UNPROVEN",
            }
        )

    result = {
        "report_type": "raw-byte-verified ECU ROM table structures",
        "analysis_date": "2026-10-23",
        "read_only_source_inputs": True,
        "source_images": input_meta,
        "ghidra_final_full_byte_export_checks": ghidra_checks,
        "helper_raw_code_inventory": helper_inventory,
        "structures": structures,
        "validation": {
            "all_source_hashes_match_expected": True,
            "all_source_lengths_are_131072": True,
            "all_axis_counts_and_table_lengths_match_declared_dimensions": True,
            "caller_sequences_match_raw_bytes_in_all_three_images": True,
            "CALLS_encoding_is_parsed_from_raw_bytes": True,
            "semantic_names_or_units_inferred": False,
            "limitations": [
                "Raw table and axis bytes, headers, extents, and listed caller sequences are verified; physical meaning and units remain unproven.",
                "A byte sequence that encodes CALLS at a candidate offset is not by itself proof that control flow executes it; some Ghidra final rows mark these calls as .byte.",
                "Ghidra final listing is a secondary decode cross-check; its DPP data-page context was not injected.",
                "No engine, vehicle, or ECU hardware was used. This output is not an XDF or an engine model.",
            ],
        },
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "verified_structures.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    with (OUTPUT_DIR / "structures_summary.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    with (OUTPUT_DIR / "table_cells_comparison.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(cell_rows[0].keys()))
        writer.writeheader()
        writer.writerows(cell_rows)

    print(f"Wrote {OUTPUT_DIR / 'verified_structures.json'}")
    print(f"Wrote {OUTPUT_DIR / 'structures_summary.csv'} ({len(summary_rows)} structures)")
    print(f"Wrote {OUTPUT_DIR / 'table_cells_comparison.csv'} ({len(cell_rows)} cells)")
    print("All source, structure, and caller-byte checks passed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
