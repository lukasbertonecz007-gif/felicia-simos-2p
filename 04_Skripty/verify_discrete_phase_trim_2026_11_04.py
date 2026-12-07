#!/usr/bin/env python3
"""Read-only raw-byte and neutral-offset check for the 0x113BA u8 table.

The script reads the three EPROM images and existing Ghidra final listings.
It writes only the discrete_phase_trim JSON/Markdown under 03_Analyzy/RE-2026-11-04.
It does not change any BIN or add this candidate to the earlier 12-table catalog.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "03_Analyzy" / "RE_2026-11-04"
OUT_JSON = OUT_DIR / "discrete_phase_trim.json"
OUT_MD = OUT_DIR / "discrete_phase_trim.md"
OWN_PATH = ROOT / "01_Originalni_dumpy" / "AM27C010@PLCC32(0).BIN"
OK_PATH = ROOT / "02_Stazene_podklady" / "OKSkodn___S.4326"
AC_PATH = next(
    p for p in (ROOT / "01_Originalni_dumpy").glob("*.BIN")
    if "5WP4329 06" in p.name
)
GHIDRA_DIRS = {
    "own_5WP4326": ROOT / "03_Analyzy" / "RE_2026-10-22" / "ghidra_final" / "own_0",
    "OK4326": ROOT / "03_Analyzy" / "RE_2026-10-22" / "ghidra_final" / "OK4326",
    "AC4329": ROOT / "03_Analyzy" / "RE_2026-10-22" / "ghidra_final" / "AC4329",
}

EXPECTED_IMAGE_SHA256 = {
    "own_5WP4326": "67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06",
    "OK4326": "C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7",
    "AC4329": "5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056",
}

AXIS_OFFSET = 0x1086C
AXIS_NODES_OFFSET = 0x1086D
AXIS_RAW = bytes.fromhex("08 00 03 06 10 1B 5E 7D FA")
AXIS_NODES = [0, 3, 6, 16, 27, 94, 125, 250]
TABLE_OFFSET = 0x113BA
TABLE_END = 0x113C2
TABLE_RAW = bytes.fromhex("80 80 80 80 80 80 80 80")

RAW_REGIONS = [
    {
        "id": "caller_8C80_8CB0",
        "start": 0x8C80,
        "end": 0x8CB0,
        "hex": (
            "E6 FC 6C 08 C2 FD 4E E2 DA 01 BA C4 E6 FC BA 13 "
            "DA 01 32 C5 F7 F8 C3 E2 F0 49 7C 84 C0 8C F3 F8 "
            "C3 E2 07 F8 80 00 D0 8D DA 01 26 BF F7 F8 C5 E2"
        ),
    },
    {
        "id": "helper_C4BA_1C4BA_1C4E0",
        "start": 0x1C4BA,
        "end": 0x1C4E0,
        "hex": (
            "F0 3C 99 43 E1 05 00 32 F0 5D F7 F4 6F F6 28 31 "
            "49 AB 9D 05 29 41 3D FB F7 F4 6F F6 DB 00 29 41 "
            "F7 F4 6F F6 DB 00"
        ),
    },
    {
        "id": "helper_C532_1C532_1C53E",
        "start": 0x1C532,
        "end": 0x1C53E,
        "hex": "C2 F1 6F F6 00 1C E1 09 A9 81 DB 00",
    },
    {
        "id": "helper_BF26_1BF26_1BF46",
        "start": 0x1BF26,
        "end": 0x1BF46,
        "hex": (
            "F0 4C 00 4D 8A FD 05 70 9A F4 09 80 C2 F4 1E FF "
            "0D 06 9A F4 03 F0 F2 F4 1C FF 0D 01 C0 84 DB 00"
        ),
    },
]

GHIDRA_DECODE_PROBES = {
    0x8C88: ("DA01BAC4", "calls 0x01c4ba"),
    0x8C90: ("DA0132C5", "calls 0x01c532"),
    0x8CA8: ("DA0126BF", "calls 0x01bf26"),
    0x1C4CA: ("49AB", "cmpb RL5,[r3]"),
    0x1C532: ("C2F16FF6", "movbz r1,0xf66f"),
    0x1C53A: ("A981", "movb RL4,[r1]"),
}

U16_MASK = 0xFFFF


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def lower_bin_index(input_value: int, nodes: list[int]) -> int:
    """Model C4BA: scan nodes backwards and return the clamped lower index."""
    if not nodes:
        raise ValueError("Axis has no nodes")
    remaining = len(nodes)
    for node in reversed(nodes):
        if input_value >= node:
            return remaining - 1
        remaining -= 1
    return 0


def signed8(value: int) -> int:
    value &= 0xFF
    return value - 0x100 if value & 0x80 else value


def bf26_saturated_byte_add(base_byte: int, signed_offset: int) -> int:
    """Model only the raw BF26 path for byte base and signed byte offset."""
    if not -128 <= signed_offset <= 127:
        raise ValueError("BF26 test input is outside signed-byte range")
    total = (base_byte + signed_offset) & U16_MASK
    if signed_offset < 0:
        return 0 if total & 0x8000 else total & 0xFF
    return 0xFF if total & 0x0100 else total & 0xFF


def read_listing_probe(image_name: str, offset: int) -> dict[str, Any]:
    path = GHIDRA_DIRS[image_name] / "listing.tsv"
    target = f"{offset:06X}"
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if row.get("offset", "").upper() == target:
                expected_hex, expected_decode = GHIDRA_DECODE_PROBES[offset]
                actual_hex = row.get("hex", "").upper()
                actual_decode = row.get("decode", "")
                return {
                    "listing_path": rel(path),
                    "offset": target,
                    "hex": actual_hex,
                    "decode": actual_decode,
                    "raw_hex_matches": actual_hex == expected_hex,
                    "decode_matches_expected": actual_decode.casefold()
                    == expected_decode.casefold(),
                    "expected_hex": expected_hex,
                    "expected_decode": expected_decode,
                }
    return {
        "listing_path": rel(path),
        "offset": target,
        "row_found": False,
        "raw_hex_matches": False,
        "decode_matches_expected": False,
    }


def main() -> None:
    image_paths = {
        "own_5WP4326": OWN_PATH,
        "OK4326": OK_PATH,
        "AC4329": AC_PATH,
    }
    images = {name: path.read_bytes() for name, path in image_paths.items()}
    input_manifest = {}
    for name, image in images.items():
        if len(image) != 0x20000:
            raise RuntimeError(f"{name}: expected 131072-byte EPROM")
        digest = sha256(image)
        if digest != EXPECTED_IMAGE_SHA256[name]:
            raise RuntimeError(f"{name}: unexpected source SHA-256")
        input_manifest[name] = {
            "path": rel(image_paths[name]),
            "length_bytes": len(image),
            "sha256": digest,
        }

    region_checks: dict[str, Any] = {}
    for region in RAW_REGIONS:
        start, end = region["start"], region["end"]
        expected = bytes.fromhex(region["hex"])
        if end - start != len(expected):
            raise RuntimeError(f"{region['id']}: declared raw length mismatch")
        per_image = {}
        for name, image in images.items():
            raw = image[start:end]
            per_image[name] = {
                "raw_hex": raw.hex(" ").upper(),
                "sha256": sha256(raw),
                "matches_raw_manifest": raw == expected,
            }
            if raw != expected:
                raise RuntimeError(f"{name}: {region['id']} differs from expected bytes")
        region_checks[region["id"]] = {
            "start": start,
            "start_hex": f"0x{start:05X}",
            "end_exclusive": end,
            "end_exclusive_hex": f"0x{end:05X}",
            "length_bytes": len(expected),
            "expected_raw_hex": expected.hex(" ").upper(),
            "byte_identical_all_three": len({x["sha256"] for x in per_image.values()}) == 1,
            "per_image": per_image,
        }

    axis_raw = {}
    table_raw = {}
    for name, image in images.items():
        raw_axis = image[AXIS_OFFSET : AXIS_OFFSET + len(AXIS_RAW)]
        if raw_axis != AXIS_RAW:
            raise RuntimeError(f"{name}: axis header/nodes differ")
        count = raw_axis[0]
        nodes = list(raw_axis[1:])
        if count != 8 or nodes != AXIS_NODES:
            raise RuntimeError(f"{name}: axis count/nodes differ")
        if not all(a < b for a, b in zip(nodes, nodes[1:])):
            raise RuntimeError(f"{name}: raw axis is not strictly increasing")
        raw_table = image[TABLE_OFFSET:TABLE_END]
        if raw_table != TABLE_RAW:
            raise RuntimeError(f"{name}: table bytes differ from eight neutral values")
        axis_raw[name] = {
            "offset": AXIS_OFFSET,
            "offset_hex": f"0x{AXIS_OFFSET:05X}",
            "encoding": "u8 count + 8 u8 raw nodes",
            "end_exclusive": AXIS_OFFSET + len(AXIS_RAW),
            "raw_hex": raw_axis.hex(" ").upper(),
            "sha256": sha256(raw_axis),
            "count": count,
            "nodes_raw": nodes,
            "nodes_times_32_if_E24E_is_RPM_div_32": [x * 32 for x in nodes],
            "strictly_increasing": True,
            "bounds_checked": True,
        }
        table_raw[name] = {
            "offset": TABLE_OFFSET,
            "offset_hex": f"0x{TABLE_OFFSET:05X}",
            "end_exclusive": TABLE_END,
            "end_exclusive_hex": f"0x{TABLE_END:05X}",
            "length_bytes": TABLE_END - TABLE_OFFSET,
            "encoding": "u8",
            "raw_hex": raw_table.hex(" ").upper(),
            "sha256": sha256(raw_table),
            "values_raw": list(raw_table),
            "minimum_raw": min(raw_table),
            "maximum_raw": max(raw_table),
            "bounds_checked": True,
        }

    # Use the actual reverse scan behavior of C4BA: first candidate at the
    # upper end, decrementing the index until input >= node. C532 then reads
    # table[index] with no interpolation.
    input_cases = []
    bin_counts = {str(i): 0 for i in range(8)}
    lookup_values = set()
    for e24e in range(256):
        index = lower_bin_index(e24e, AXIS_NODES)
        value = TABLE_RAW[index]
        bin_counts[str(index)] += 1
        lookup_values.add(value)
        input_cases.append({
            "E24E_input": e24e,
            "C4BA_lower_bin_index": index,
            "C532_raw_table_value": value,
        })
    if lookup_values != {0x80}:
        raise RuntimeError("The 256 byte inputs did not all produce raw 0x80")

    # The caller adds 0x80 to the table byte, sign-extends it, then calls BF26.
    # Sweep every E24E and every possible base byte to confirm neutral behavior.
    neutral_cases = 0
    neutral_mismatches = []
    trim_u8_values = set()
    trim_signed_values = set()
    for case in input_cases:
        correction_byte = (case["C532_raw_table_value"] + 0x80) & 0xFF
        trim = signed8(correction_byte)
        trim_u8_values.add(correction_byte)
        trim_signed_values.add(trim)
        for base in range(256):
            result = bf26_saturated_byte_add(base, trim)
            neutral_cases += 1
            if result != base and len(neutral_mismatches) < 16:
                neutral_mismatches.append({
                    "E24E": case["E24E_input"],
                    "base_byte": base,
                    "trim_byte": correction_byte,
                    "trim_signed": trim,
                    "result": result,
                })
    if neutral_mismatches:
        raise RuntimeError("Neutral trim failed to pass through base byte")

    # Cross-check selected decoded rows against Ghidra final listing for all
    # images. The decoded listing is secondary; raw BIN bytes remain primary.
    ghidra_probes = {}
    for image_name in images:
        per_image = {}
        for offset in GHIDRA_DECODE_PROBES:
            probe = read_listing_probe(image_name, offset)
            per_image[f"0x{offset:05X}"] = probe
        ghidra_probes[image_name] = per_image
    ghidra_decode_ok = all(
        probe.get("raw_hex_matches", False) and probe.get("decode_matches_expected", False)
        for per_image in ghidra_probes.values()
        for probe in per_image.values()
    )

    # Re-read source images and confirm no input changed during the audit.
    after = {
        name: {"length_bytes": len(path.read_bytes()), "sha256": sha256(path.read_bytes())}
        for name, path in image_paths.items()
    }
    source_unchanged = all(
        after[name]["length_bytes"] == input_manifest[name]["length_bytes"]
        and after[name]["sha256"] == input_manifest[name]["sha256"]
        for name in image_paths
    )
    if not source_unchanged:
        raise RuntimeError("A source image changed during this read-only audit")

    axis_display_note = (
        "Multiplication by 32 is included only as a conditional display reference "
        "if E24E is the RPM/32 byte established in the separate RPM chain."
    )
    report = {
        "title": "Discrete u8 correction candidate at 0x113BA",
        "date": "2026-11-04",
        "scope": "Offline raw-byte identity, lower-bin lookup model, and neutral-offset arithmetic only.",
        "image_manifest": input_manifest,
        "raw_data": {
            "axis_descriptor": {
                "offset": AXIS_OFFSET,
                "offset_hex": f"0x{AXIS_OFFSET:05X}",
                "raw_encoding": "u8 count followed by u8 nodes",
                "expected_count": 8,
                "expected_nodes_raw": AXIS_NODES,
                "conditional_display_nodes": [x * 32 for x in AXIS_NODES],
                "display_note": axis_display_note,
                "per_image": axis_raw,
                "byte_identical_all_three": len({v["sha256"] for v in axis_raw.values()}) == 1,
            },
            "table": {
                "offset": TABLE_OFFSET,
                "offset_hex": f"0x{TABLE_OFFSET:05X}",
                "end_exclusive": TABLE_END,
                "dimensions": [8],
                "cell_count": 8,
                "value_encoding": "u8",
                "raw_values": [128] * 8,
                "raw_unit": "UNPROVEN",
                "physical_output_unit": "UNPROVEN",
                "interpretation": "All bytes are 0x80; exact code below maps 0x80 to signed offset zero.",
                "per_image": table_raw,
                "byte_identical_all_three": len({v["sha256"] for v in table_raw.values()}) == 1,
            },
            "code_regions": region_checks,
            "ghidra_final_decode_crosschecks": {
                "all_expected_rows_match_raw_bytes_and_decode": ghidra_decode_ok,
                "per_image": ghidra_probes,
                "interpretation": "Cross-check only; direct BIN slices are primary evidence.",
            },
        },
        "lookup_and_trim_arithmetic": {
            "C4BA_behavior_from_raw": "Reverse scan to the greatest axis node <= E24E; endpoint index is clamped to 0..7. This is a discrete lower-bin lookup, not interpolation.",
            "C532_behavior_from_raw": "Read one u8 table byte at table_base + F66F.",
            "callsites": {
                "axis_pointer_load": {"offset": "0x08C80", "bytes": "E6 FC 6C 08", "argument": "0x086C"},
                "axis_lookup_call": {"offset": "0x08C88", "bytes": "DA 01 BA C4", "target": "01:C4BA"},
                "table_pointer_load": {"offset": "0x08C8C", "bytes": "E6 FC BA 13", "argument": "0x13BA"},
                "table_lookup_call": {"offset": "0x08C90", "bytes": "DA 01 32 C5", "target": "01:C532"},
                "save_E2C3": {"offset": "0x08C94", "bytes": "F7 F8 C3 E2"},
                "bias_add": {"offset": "0x08CA2", "bytes": "07 F8 80 00", "operation": "ADDB RL4,#0x80"},
                "signed_extend": {"offset": "0x08CA6", "bytes": "D0 8D", "operation": "MOVBS R13,RL4"},
                "saturating_add_helper_call": {"offset": "0x08CA8", "bytes": "DA 01 26 BF", "target": "01:BF26"},
                "save_E2C5": {"offset": "0x08CAC", "bytes": "F7 F8 C5 E2"},
            },
            "E2C3_from_table": 0x80,
            "bias_added_u8": (0x80 + 0x80) & 0xFF,
            "signed_trim_after_MOVBS": 0,
            "tested_E24E_values": 256,
            "lower_bin_counts_for_byte_inputs": bin_counts,
            "table_values_reached": sorted(lookup_values),
            "base_byte_values_swept": 256,
            "neutral_pass_through_cases": neutral_cases,
            "neutral_output_mismatches": neutral_mismatches,
            "neutral_pass_through_verified": neutral_cases == 256 * 256 and not neutral_mismatches,
            "sample_boundary_cases": [
                {"E24E": x, "index": lower_bin_index(x, AXIS_NODES),
                 "table_value": TABLE_RAW[lower_bin_index(x, AXIS_NODES)],
                 "trim_u8": (TABLE_RAW[lower_bin_index(x, AXIS_NODES)] + 0x80) & 0xFF}
                for x in (0, 2, 3, 95, 96, 191, 192, 255)
            ],
        },
        "provenance": {
            "all_three_raw_images_share_axis_table_and_code_regions": True,
            "all_source_hashes_unchanged_after_audit": source_unchanged,
            "script_recomputes_all_raw_hashes_and_tests_bounds": True,
        },
        "semantic_status": "UNPROVEN",
        "engineering_units": "UNPROVEN",
        "degree_assignment": False,
        "timer_period_or_crank_angle_assignment": False,
        "hardware_or_ECU_run": False,
        "related_context_only": {
            "C11A_nonzero_divisor_formula": "min(255, floor(256*u16(R12)/u16(R13)))",
            "C11A_physical_unit": "UNPROVEN",
            "C11A_nominal_milliseconds_claim": False,
            "note": "C11A is a separate helper; it is not used to assign physical units to this table.",
        },
        "limits": [
            "This verifies a discrete raw lookup and its centered-zero arithmetic effect, not a physical phase angle.",
            "Only the 256 byte values E24E are tested; no ECU or timer execution is simulated.",
            "Axis display values multiplied by 32 are conditional on the separate E24E RPM/32 evidence.",
        ],
        "sources": [
            {
                "title": "Infineon C166 Family Instruction Set Manual V2.0",
                "url": "https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf",
                "relevant_sections": "CMPB unsigned compare; MOVBZ; MOVBS; ADD/ADDB; CALLS/RETS; C166 instruction encodings",
            },
            {
                "title": "Siemens/Infineon C167 Derivatives User's Manual",
                "url": "https://community.infineon.com/gfawx74859/attachments/gfawx74859/LegacyMicrocontrollers/6434/1/2594108.pdf",
                "relevant_section": "C167 data and SFR address mapping",
            },
        ],
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "discrete_phase_trim.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    md = [
        "# Diskrétní korekční tabulka 0x113BA",
        "",
        "Doloženo přímo z raw bajtů ve vlastním 5WP4326, OK4326 a AC4329:",
        "",
        "- Osa na 0x1086C: u8 count 8, raw uzly [0, 3, 6, 16, 27, 94, 125, 250].",
        "- Podmíněný RPM/32 display uzlů: [0, 96, 192, 512, 864, 3008, 4000, 8000]; jde o podmíněné zobrazení, ne jednotku vystupní tabulky.",
        "- Tabulka na 0x113BA je 8×u8 a všech osm hodnot je 0x80.",
        "- C4BA prohledává osu zpětně a vrací clamped lower-bin index; C532 načte příslušný bajt bez interpolace.",
        "",
        "Pro každý z 256 možných vstupů E24E vrátí lookup hodnotu 0x80. Následující ADDB #0x80 vytvoří bajt 0, MOVBS jej sign-extenduje jako 0. BF26 proto pro všech 256 možných base bajtů vrací původní hodnotu. Prošlo 65 536 kombinací E24E × base-byte bez neshody.",
        "",
        "Neutrální kódování 0x80 → signed offset 0 je zde ověřené. **Fyzikální význam, stupně klikové hřídele, timerový čas i jednotka výstupu zůstávají UNPROVEN.**",
        "",
        "Raw bajty, hashe všech tří obrázků, helper slice checks, Ghidra raw-decode cross-checks a testovací detaily jsou v discrete_phase_trim.json. Skript verify_discrete_phase_trim_2026_11_04.py report reprodukuje. Vstupní BINy nebyly změněny.",
        "",
    ]
    (OUT_DIR / "discrete_phase_trim.md").write_text(
        "\n".join(md), encoding="utf-8", newline="\n"
    )
    print(
        json.dumps(
            {
                "table_cells": 8,
                "axis_nodes": len(AXIS_NODES),
                "E24E_values": len(input_cases),
                "neutral_pass_through_cases": neutral_cases,
                "mismatches": len(neutral_mismatches),
                "raw_identity_all_three": report["raw_data"]["table"]["byte_identical_all_three"],
                "source_images_unchanged": source_unchanged,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
