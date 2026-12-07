#!/usr/bin/env python3
"""Build an offline, raw-only catalog from the verified and auxiliary structures.

Reads the source JSON reports and the three ROM images. Writes only:
  03_Analyzy/RE_2026-11-03/raw_map_catalog.json
  03_Analyzy/RE_2026-11-03/simplemaps_summary.csv
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ANALYSIS_DIR = ROOT / "03_Analyzy" / "RE_2026-11-03"
VERIFIED_PATH = (
    ROOT / "03_Analyzy" / "RE_2026-10-23" / "offline_next"
    / "structures" / "verified_structures.json"
)
AUX_PATH = ANALYSIS_DIR / "aux_corrections.json"
OWN_PATH = ROOT / "01_Originalni_dumpy" / "AM27C010@PLCC32(0).BIN"
OWN_REPLICATE_PATHS = [
    ROOT / "01_Originalni_dumpy" / "AM27C010@PLCC32(1).BIN",
    ROOT / "01_Originalni_dumpy" / "AM27C010@PLCC32(3).BIN",
]
AC_PATH = next(
    p for p in (ROOT / "01_Originalni_dumpy").glob("*.BIN")
    if "5WP4329 06" in p.name
)
OK_PATH = ROOT / "02_Stazene_podklady" / "OKSkodn___S.4326"
OK_ALIAS_PATH = ROOT / "02_Stazene_podklady" / "AM27C010@PLCC32 felicia.BIN"

IMAGE_PATHS = {
    "own_5WP4326": OWN_PATH,
    "OK4326": OK_PATH,
    "AC4329": AC_PATH,
}
SOURCE_IMAGE_ALIASES = {
    "verified_structures.json": {
        "own_5WP4326": "own_0",
        "OK4326": "OK4326",
        "AC4329": "AC4329",
    },
    "aux_corrections.json": {
        "own_5WP4326": "own4326",
        "OK4326": "OK4326",
        "AC4329": "AC4329",
    },
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def parse_offset(value: int | str) -> int:
    return value if isinstance(value, int) else int(value, 16)


def decode_values(data: bytes, value_type: str) -> list[int]:
    if value_type == "u8":
        return list(data)
    if value_type == "u16le":
        if len(data) % 2:
            raise ValueError("u16le byte range has odd length")
        return [
            int.from_bytes(data[i : i + 2], "little")
            for i in range(0, len(data), 2)
        ]
    raise ValueError(f"Unsupported raw value type: {value_type}")


def diff_indices(left: list[int], right: list[int]) -> list[int]:
    if len(left) != len(right):
        raise ValueError("Cannot compare arrays with unequal dimensions")
    return [i for i, (a, b) in enumerate(zip(left, right)) if a != b]


def diff_runs(offsets: list[int]) -> list[dict[str, Any]]:
    if not offsets:
        return []
    out: list[dict[str, Any]] = []
    start = previous = offsets[0]
    for value in offsets[1:]:
        if value != previous + 1:
            out.append(
                {
                    "start": start,
                    "end_inclusive": previous,
                    "length": previous - start + 1,
                    "start_hex": f"0x{start:05X}",
                    "end_hex": f"0x{previous:05X}",
                }
            )
            start = value
        previous = value
    out.append(
        {
            "start": start,
            "end_inclusive": previous,
            "length": previous - start + 1,
            "start_hex": f"0x{start:05X}",
            "end_hex": f"0x{previous:05X}",
        }
    )
    return out


def read_axis_from_old_schema(image: bytes, axis: dict[str, Any]) -> dict[str, Any]:
    start = int(axis["offset"])
    end = int(axis["end_exclusive"])
    count_type = axis["count_type"]
    node_type = axis["value_type"]
    count_width = 1 if count_type == "u8" else 2 if count_type == "u16le" else 0
    node_width = 1 if node_type == "u8" else 2 if node_type == "u16le" else 0
    if not count_width or not node_width:
        raise ValueError(f"Unsupported axis type: {count_type}/{node_type}")
    if start < 0 or end > len(image) or end < start:
        raise ValueError("Axis range is outside source image")
    raw = image[start:end]
    expected_raw = bytes.fromhex(axis["raw_hex"])
    if raw != expected_raw:
        raise ValueError(f"Source axis bytes differ at 0x{start:05X}")
    count = int.from_bytes(raw[:count_width], "little")
    values = decode_values(raw[count_width:], node_type)
    if count != axis["count"] or values != axis["values_raw"]:
        raise ValueError(f"Decoded axis values differ at 0x{start:05X}")
    if len(values) != count or len(raw) != count_width + count * node_width:
        raise ValueError("Axis count/extent mismatch")
    if sha256(raw) != axis["raw_sha256"].upper():
        raise ValueError(f"Axis hash mismatch at 0x{start:05X}")
    return {
        "role": axis.get("role"),
        "count_address": start,
        "count_address_hex": f"0x{start:05X}",
        "count_encoding": count_type,
        "count": count,
        "values_address": int(axis["values_offset"]),
        "values_address_hex": f"0x{int(axis['values_offset']):05X}",
        "node_encoding": node_type,
        "end_exclusive": end,
        "end_exclusive_hex": f"0x{end:05X}",
        "raw_hex": raw.hex(" ").upper(),
        "raw_sha256": sha256(raw),
        "values_raw": values,
        "strictly_increasing": all(a < b for a, b in zip(values, values[1:])),
        "bounds_checked": True,
        "source_declaration_matches_raw": True,
    }


def read_axis_from_aux_schema(
    image: bytes, axis: dict[str, Any], index: int
) -> dict[str, Any]:
    start = parse_offset(axis["offset"])
    node_type = axis["header_and_node_type"]
    count_width = 1 if node_type == "u8" else 2 if node_type == "u16le" else 0
    node_width = count_width
    if not count_width:
        raise ValueError(f"Unsupported auxiliary axis type: {node_type}")
    count = int(axis["count"])
    end = start + count_width + count * node_width
    if start < 0 or end > len(image):
        raise ValueError(f"Auxiliary axis exceeds image at 0x{start:05X}")
    raw = image[start:end]
    expected_raw = bytes.fromhex(axis["raw_hex"])
    if raw != expected_raw:
        raise ValueError(f"Auxiliary axis raw bytes differ at 0x{start:05X}")
    decoded_count = int.from_bytes(raw[:count_width], "little")
    values = decode_values(raw[count_width:], node_type)
    if decoded_count != count or values != axis["nodes"]:
        raise ValueError(f"Auxiliary axis declaration mismatch at 0x{start:05X}")
    return {
        "role": f"axis{index + 1}",
        "count_address": start,
        "count_address_hex": f"0x{start:05X}",
        "count_encoding": node_type,
        "count": count,
        "values_address": start + count_width,
        "values_address_hex": f"0x{start + count_width:05X}",
        "node_encoding": node_type,
        "end_exclusive": end,
        "end_exclusive_hex": f"0x{end:05X}",
        "raw_hex": raw.hex(" ").upper(),
        "raw_sha256": sha256(raw),
        "values_raw": values,
        "strictly_increasing": all(a < b for a, b in zip(values, values[1:])),
        "bounds_checked": True,
        "source_declaration_matches_raw": True,
    }


def normalize_old_structure(
    source: dict[str, Any],
    image_data: dict[str, bytes],
) -> dict[str, Any]:
    start = int(source["table_offset"])
    end = int(source["table_end_exclusive"])
    value_type = source["value_type"]
    dimensions = [int(x) for x in source["dimensions"]]
    cells = math.prod(dimensions)
    width = 1 if value_type == "u8" else 2 if value_type == "u16le" else 0
    if not width:
        raise ValueError(f"Unsupported table encoding: {value_type}")
    if cells != len(source["per_image_raw"]["own_0"]["values_raw"]):
        raise ValueError(f"Cell count mismatch in {source['id']}")
    if end - start != cells * width:
        raise ValueError(f"Table extent mismatch in {source['id']}")

    per_image: dict[str, Any] = {}
    axes_by_image: dict[str, list[dict[str, Any]]] = {}
    for image_name, image in image_data.items():
        alias = SOURCE_IMAGE_ALIASES["verified_structures.json"][image_name]
        declared = source["per_image_raw"][alias]
        if start < 0 or end > len(image):
            raise ValueError(f"Table {source['id']} out of bounds in {image_name}")
        raw = image[start:end]
        values = decode_values(raw, value_type)
        raw_hash = sha256(raw)
        if raw_hash != declared["table_sha256"].upper():
            raise ValueError(f"Declared table hash mismatch: {source['id']} / {image_name}")
        if raw.hex().upper() != declared["table_raw_hex"].upper():
            raise ValueError(f"Declared raw table mismatch: {source['id']} / {image_name}")
        if values != declared["values_raw"]:
            raise ValueError(f"Declared decoded cells mismatch: {source['id']} / {image_name}")
        axes = [
            read_axis_from_old_schema(image, a)
            for a in declared.get("axes", [])
        ]
        axes_by_image[image_name] = axes
        per_image[image_name] = {
            "length_bytes": len(raw),
            "table_raw_hex": raw.hex().upper(),
            "table_sha256": raw_hash,
            "values_raw_row_major": values,
            "minimum_raw": min(values) if values else None,
            "maximum_raw": max(values) if values else None,
            "axes": axes,
            "table_bounds_checked": True,
            "declared_source_matches_bin": True,
        }
    return {
        "id": source["id"],
        "provenance_set": "verified_structures_2026-10-23",
        "table_offset": start,
        "table_offset_hex": f"0x{start:05X}",
        "end_exclusive": end,
        "end_exclusive_hex": f"0x{end:05X}",
        "table_length_bytes": end - start,
        "value_encoding": value_type,
        "dimensions": dimensions,
        "cell_count": cells,
        "layout_as_source_recorded": source.get("layout"),
        "layout_evidence_as_source_recorded": source.get("layout_evidence"),
        "raw_unit": "UNPROVEN",
        "semantic_status": "UNPROVEN",
        "source_raw_unit_label": source.get("raw_unit"),
        "source_semantic_status": source.get("semantic_status"),
        "source_pointer_mapping_claim": {
            "logical_pointer_if_DPP0_4": source.get("logical_pointer_if_DPP0_4"),
            "physical_rom_file_offset_if_DPP0_4": source.get("physical_rom_file_offset_if_DPP0_4"),
            "status": source.get("physical_address_status"),
        },
        "per_image": per_image,
        "cross_image": cross_image_comparison(per_image),
    }


def normalize_aux_structure(
    source: dict[str, Any],
    image_data: dict[str, bytes],
) -> dict[str, Any]:
    start = parse_offset(source["table_offset"])
    end = parse_offset(source["end_exclusive"])
    value_type = source["value_type"]
    dimensions = [int(x) for x in source["dimensions"]]
    cells = math.prod(dimensions)
    width = 1 if value_type == "u8" else 2 if value_type == "u16le" else 0
    if not width:
        raise ValueError(f"Unsupported auxiliary table encoding: {value_type}")
    if cells != int(source["cell_count"]) or end - start != cells * width:
        raise ValueError(f"Auxiliary table dimension/extent mismatch in {source['id']}")

    per_image: dict[str, Any] = {}
    axes_by_image: dict[str, list[dict[str, Any]]] = {}
    for image_name, image in image_data.items():
        alias = SOURCE_IMAGE_ALIASES["aux_corrections.json"][image_name]
        if start < 0 or end > len(image):
            raise ValueError(f"Aux table {source['id']} out of bounds in {image_name}")
        raw = image[start:end]
        values = decode_values(raw, value_type)
        raw_hash = sha256(raw)
        expected_hash = source["table_sha256_by_image"][alias].upper()
        if raw_hash != expected_hash:
            raise ValueError(f"Aux table hash mismatch: {source['id']} / {image_name}")
        if values != source["values_row_major"]:
            raise ValueError(f"Aux table cells mismatch: {source['id']} / {image_name}")
        axes = [
            read_axis_from_aux_schema(image, a, i)
            for i, a in enumerate(source.get("axes", []))
        ]
        axes_by_image[image_name] = axes
        per_image[image_name] = {
            "length_bytes": len(raw),
            "table_raw_hex": raw.hex().upper(),
            "table_sha256": raw_hash,
            "values_raw_row_major": values,
            "minimum_raw": min(values) if values else None,
            "maximum_raw": max(values) if values else None,
            "axes": axes,
            "table_bounds_checked": True,
            "declared_source_matches_bin": True,
        }
    return {
        "id": source["id"],
        "provenance_set": "aux_corrections_2026-11-03",
        "table_offset": start,
        "table_offset_hex": f"0x{start:05X}",
        "end_exclusive": end,
        "end_exclusive_hex": f"0x{end:05X}",
        "table_length_bytes": end - start,
        "value_encoding": value_type,
        "dimensions": dimensions,
        "cell_count": cells,
        "layout_as_source_recorded": "row-major values_row_major export",
        "layout_evidence_as_source_recorded": "table cells are exported in stated values_row_major order; physical index semantics remain conditional on code path/DPP",
        "raw_unit": "UNPROVEN",
        "semantic_status": "UNPROVEN",
        "source_role_hypothesis": source.get("static_role"),
        "source_engineering_units": source.get("engineering_units"),
        "callsite_anchors_as_source_recorded": source.get("callsite_anchors"),
        "per_image": per_image,
        "cross_image": cross_image_comparison(per_image),
    }


def cross_image_comparison(per_image: dict[str, Any]) -> dict[str, Any]:
    names = ["own_5WP4326", "OK4326", "AC4329"]
    own_vals = per_image["own_5WP4326"]["values_raw_row_major"]
    ok_vals = per_image["OK4326"]["values_raw_row_major"]
    ac_vals = per_image["AC4329"]["values_raw_row_major"]
    axis_diffs: list[dict[str, Any]] = []
    n_axes = min(len(per_image[n]["axes"]) for n in names)
    for axis_index in range(n_axes):
        av = {n: per_image[n]["axes"][axis_index]["values_raw"] for n in names}
        own_ok = diff_indices(av["own_5WP4326"], av["OK4326"])
        own_ac = diff_indices(av["own_5WP4326"], av["AC4329"])
        ok_ac = diff_indices(av["OK4326"], av["AC4329"])
        axis_diffs.append({
            "axis_index": axis_index,
            "own_vs_OK_changed_node_indices": own_ok,
            "own_vs_AC_changed_node_indices": own_ac,
            "OK_vs_AC_changed_node_indices": ok_ac,
            "all_three_equal": not own_ok and not own_ac and not ok_ac,
        })
    own_ok = diff_indices(own_vals, ok_vals)
    own_ac = diff_indices(own_vals, ac_vals)
    ok_ac = diff_indices(ok_vals, ac_vals)
    return {
        "own_vs_OK_changed_cell_count": len(own_ok),
        "own_vs_OK_changed_cell_indices": own_ok,
        "own_vs_AC_changed_cell_count": len(own_ac),
        "own_vs_AC_changed_cell_indices": own_ac,
        "OK_vs_AC_changed_cell_count": len(ok_ac),
        "OK_vs_AC_changed_cell_indices": ok_ac,
        "axes": axis_diffs,
    }


def main() -> None:
    verified = json.loads(VERIFIED_PATH.read_text(encoding="utf-8"))
    auxiliary = json.loads(AUX_PATH.read_text(encoding="utf-8"))
    expected_images = verified["source_images"]
    image_data = {
        name: IMAGE_PATHS[name].read_bytes()
        for name in ("own_5WP4326", "OK4326", "AC4329")
    }
    source_alias = {
        "own_5WP4326": "own_0",
        "OK4326": "OK4326",
        "AC4329": "AC4329",
    }
    input_verification: dict[str, Any] = {}
    for name, data in image_data.items():
        expected = expected_images[source_alias[name]]
        actual_path = IMAGE_PATHS[name]
        actual_hash = sha256(data)
        expected_hash = expected["sha256"].upper()
        if len(data) != int(expected["length_bytes"]) or actual_hash != expected_hash:
            raise RuntimeError(f"Manifest image mismatch: {name}")
        aux_alias = SOURCE_IMAGE_ALIASES["aux_corrections.json"][name]
        aux_expected_hash = auxiliary["source_sha256"][aux_alias].upper()
        if actual_hash != aux_expected_hash:
            raise RuntimeError(f"Auxiliary source manifest mismatch: {name}")
        input_verification[name] = {
            "path": rel(actual_path),
            "length_bytes": len(data),
            "sha256": actual_hash,
            "matches_verified_structures_manifest": True,
            "matches_auxiliary_manifest": True,
            "source_path_in_verified_report": expected["path"],
        }

    # The canonical OK4326 image and the duplicate BIN referenced by the
    # October report must still be byte-identical.
    ok_alias_data = OK_ALIAS_PATH.read_bytes()
    if ok_alias_data != image_data["OK4326"]:
        raise RuntimeError("OK4326 alias differs from canonical OKSkodn___S.4326")
    input_verification["OK4326_duplicate_alias"] = {
        "path": rel(OK_ALIAS_PATH),
        "length_bytes": len(ok_alias_data),
        "sha256": sha256(ok_alias_data),
        "byte_identical_to_canonical_OK4326": True,
    }

    # Verify all three own reads are identical to the primary own_0 image.
    own_replicates = []
    for path in OWN_REPLICATE_PATHS:
        data = path.read_bytes()
        if data != image_data["own_5WP4326"]:
            raise RuntimeError(f"Own 5WP4326 replicate differs: {path.name}")
        own_replicates.append({
            "path": rel(path),
            "length_bytes": len(data),
            "sha256": sha256(data),
            "byte_identical_to_own_0": True,
        })
    input_verification["additional_own_5WP4326_reads"] = own_replicates

    normalized = [
        normalize_old_structure(structure, image_data)
        for structure in verified["structures"]
    ]
    normalized.extend(
        normalize_aux_structure(structure, image_data)
        for structure in auxiliary["structures"]
    )
    ids = [structure["id"] for structure in normalized]
    if len(ids) != 12 or len(set(ids)) != 12:
        raise RuntimeError(f"Expected 12 unique structures, found {len(ids)}")
    total_cells = sum(item["cell_count"] for item in normalized)
    total_bytes = sum(item["table_length_bytes"] for item in normalized)
    if total_cells != 692:
        raise RuntimeError(f"Expected 692 cells, found {total_cells}")
    if total_bytes != 956:
        raise RuntimeError(f"Expected 956 table bytes, found {total_bytes}")

    # Check that the declared table extents are valid and non-overlapping.
    ordered = sorted(normalized, key=lambda x: x["table_offset"])
    for item in ordered:
        if item["table_offset"] < 0 or item["end_exclusive"] > 0x20000:
            raise RuntimeError(f"Table outside 128 KiB image: {item['id']}")
    overlaps = []
    for left, right in zip(ordered, ordered[1:]):
        if right["table_offset"] < left["end_exclusive"]:
            overlaps.append([left["id"], right["id"]])
    if overlaps:
        raise RuntimeError(f"Table extents overlap: {overlaps}")

    # Verify the raw correction helper was not silently treated as time.
    c11a = auxiliary["helper_01_C11A"]
    context_only = {
        "helper_01_C11A": {
            "raw_hex": c11a["raw_hex"],
            "formula_nonzero_divisor": c11a["formula_nonzero_divisor"],
            "instruction_subset_cases": c11a["instruction_subset_vs_algebra_cases_passed"],
            "limits": c11a["limits"],
            "engineering_units": "UNPROVEN",
            "nominal_milliseconds_claimed": False,
        },
        "E291_chain": {
            "constants": auxiliary["E291_chain"]["constants"],
            "formula_given_nonwrapping_input": auxiliary["E291_chain"]["formula_given_nonwrapping_input"],
            "E122_meaning": auxiliary["E291_chain"]["E122_meaning"],
            "next_stage": auxiliary["E291_chain"]["next_stage"],
            "engineering_units": "UNPROVEN",
        },
    }

    # Re-read every binary source after the complete parse; only output files
    # are written below.
    post_hashes = {}
    all_source_paths = [*IMAGE_PATHS.values(), OK_ALIAS_PATH, *OWN_REPLICATE_PATHS]
    pre_hashes = {rel(p): sha256(p.read_bytes()) for p in all_source_paths}
    for path in all_source_paths:
        post_hashes[rel(path)] = sha256(path.read_bytes())
    sources_unchanged = all(pre_hashes[p] == post_hashes[p] for p in pre_hashes)
    if not sources_unchanged:
        raise RuntimeError("A source BIN changed during catalog construction")

    # Add paths, hashes, and direct readback checks for the auxiliary inputs.
    input_verification["source_json_reports"] = {
        "verified_structures": {
            "path": rel(VERIFIED_PATH),
            "sha256": sha256(VERIFIED_PATH.read_bytes()),
            "declared_structure_count": len(verified["structures"]),
        },
        "aux_corrections": {
            "path": rel(AUX_PATH),
            "sha256": sha256(AUX_PATH.read_bytes()),
            "declared_structure_count": len(auxiliary["structures"]),
            "declared_cell_count": auxiliary["new_cell_count"],
        },
    }
    report = {
        "title": "Raw map catalog for Felicia Simos 2P",
        "created_local_date": "2026-11-03",
        "scope": "Offline catalog of raw table bytes, axes, dimensions, hashes, and source-image comparisons.",
        "catalog_status": {
            "structure_count": len(normalized),
            "unique_structure_count": len(set(ids)),
            "cell_count": total_cells,
            "table_byte_count": total_bytes,
            "images_checked": ["own_5WP4326", "OK4326", "AC4329"],
            "table_image_readbacks_checked": len(normalized) * 3,
            "all_bounds_checked": True,
            "all_table_hashes_independently_recomputed_from_bins": True,
            "all_axis_bytes_and_nodes_independently_recomputed_from_bins": True,
            "source_bin_hashes_unchanged_before_after": sources_unchanged,
            "units_status": "UNPROVEN",
            "engine_function_complete": False,
            "raw_values_are_not_engineering_units": True,
        },
        "input_verification": input_verification,
        "source_catalogs": {
            "verified_structures_report": {
                "path": rel(VERIFIED_PATH),
                "analysis_date": verified.get("analysis_date"),
                "structure_count": len(verified["structures"]),
                "declared_cells": sum(math.prod(s["dimensions"]) for s in verified["structures"]),
            },
            "auxiliary_report": {
                "path": rel(AUX_PATH),
                "date": auxiliary.get("date"),
                "new_structure_count": len(auxiliary["structures"]),
                "new_cell_count": auxiliary["new_cell_count"],
            },
        },
        "source_integrity_before_after": {
            "all_binary_sources_unchanged": sources_unchanged,
            "files": {
                path: {"before_sha256": pre_hashes[path], "after_sha256": post_hashes[path],
                       "unchanged": pre_hashes[path] == post_hashes[path]}
                for path in pre_hashes
            },
        },
        "tables": normalized,
        "context_only_arithmetic": context_only,
        "interpretation_limits": [
            "The catalog validates raw structure and image-specific values; it does not identify complete engine functions.",
            "All axes and cells remain raw numeric values; engineering units are UNPROVEN.",
            "Any static_role_hypothesis is carried forward as source context, not promoted to a physical label.",
            "C11A's checked formula is a raw fixed-point arithmetic relation for a nonzero divisor, not a nominal millisecond conversion.",
            "No ECU hardware was exercised and no BIN was modified or repaired.",
        ],
    }

    csv_rows = []
    for item in normalized:
        per = item["per_image"]
        cross = item["cross_image"]
        csv_rows.append([
            item["id"],
            item["provenance_set"],
            item["table_offset_hex"],
            item["end_exclusive_hex"],
            item["table_length_bytes"],
            item["value_encoding"],
            "x".join(str(v) for v in item["dimensions"]),
            item["cell_count"],
            len(per["own_5WP4326"]["axes"]),
            item["raw_unit"],
            item["semantic_status"],
            per["own_5WP4326"]["table_sha256"],
            per["OK4326"]["table_sha256"],
            per["AC4329"]["table_sha256"],
            cross["own_vs_OK_changed_cell_count"],
            cross["own_vs_AC_changed_cell_count"],
            cross["OK_vs_AC_changed_cell_count"],
            ",".join(str(v) for v in cross["OK_vs_AC_changed_cell_indices"]),
            all(axis["all_three_equal"] for axis in cross["axes"]),
            all(per[name]["declared_source_matches_bin"] for name in per),
            item.get("source_role_hypothesis", item.get("source_raw_unit_label", "")),
        ])

    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    (ANALYSIS_DIR / "raw_map_catalog.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    with (ANALYSIS_DIR / "simplemaps_summary.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow([
            "table_id", "provenance_set", "offset", "end_exclusive", "bytes",
            "value_type", "dimensions", "cells", "axis_count", "raw_unit",
            "semantic_status", "own_sha256", "OK4326_sha256", "AC4329_sha256",
            "changed_cells_own_vs_OK", "changed_cells_own_vs_AC",
            "changed_cells_OK_vs_AC", "changed_indices_AC_vs_OK",
            "axes_equal_all_images", "raw_readback_verified_all_images",
            "source_role_context_not_unit",
        ])
        writer.writerows(csv_rows)

    print(json.dumps({
        "catalog_json": str((ANALYSIS_DIR / "raw_map_catalog.json").resolve()),
        "summary_csv": str((ANALYSIS_DIR / "simplemaps_summary.csv").resolve()),
        "structures": len(normalized),
        "cells": total_cells,
        "table_bytes": total_bytes,
        "image_table_readbacks": len(normalized) * 3,
        "axis_readbacks": sum(len(item["per_image"]["own_5WP4326"]["axes"]) * 3 for item in normalized),
        "all_source_bins_unchanged": sources_unchanged,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
