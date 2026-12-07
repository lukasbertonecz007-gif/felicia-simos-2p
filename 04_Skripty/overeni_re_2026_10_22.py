#!/usr/bin/env python3
"""Repeatable, read-only verification of Felicia Simos 2P binary evidence.

The only writes performed by this script are new artifacts under
03_Analyzy/RE_2026-10-22/binary.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import subprocess
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ORIGINALS_DIR = ROOT / "01_Originalni_dumpy"
SOURCES_DIR = ROOT / "02_Stazene_podklady"
ANALYSIS_DIR = ROOT / "03_Analyzy" / "RE_2026-10-22" / "binary"
DISASSEMBLY_PATH = ROOT / "08_Nastroje" / "ac4329_c167_linear_disasm.txt"

ORIGINAL_4326_NAMES = (
    "AM27C010@PLCC32(0).BIN",
    "AM27C010@PLCC32(1).BIN",
    "AM27C010@PLCC32(3).BIN",
)
AC4329_NAME = (
    "AM27C010@PLCC32(1.3MPI 50kw)(klimatizace)(5WP4329 06)"
    "(047 906 030 N)(Benzin SIMONS2.3D.BIN"
)
OK4326_NAME = "OKSkodn___S.4326"
OK4326_DUPLICATE_NAME = "AM27C010@PLCC32 felicia.BIN"
TUNE_PATH = (
    SOURCES_DIR / "felda50mpi_898_7z" / "Felda50MPI" / "50.TUN"
)
ZERO_TUNE_PATH = (
    SOURCES_DIR / "felda50mpi_898_extracted" / "Felda50MPI" / "50.TUN"
)
ARCHIVE_PATH = SOURCES_DIR / "felda50mpi_898.rar"

EXPECTED_SIZE = 0x20000
RPM_AXIS_ADDRESS = 0x1099A
LOAD_AXIS_ADDRESS = 0x107A1
MAP_ADDRESS = 0x11EAC
MAP_ROWS = 16
MAP_COLUMNS = 16
MAP_BYTES = MAP_ROWS * MAP_COLUMNS * 2
MAP_END_EXCLUSIVE = MAP_ADDRESS + MAP_BYTES
CHECKSUM_CANDIDATE_ADDRESS = 0x125EA

# Exact byte sequences carried forward from the earlier analysis scripts.
# They are compared directly with each image; the saved disassembly is not
# used as the source for these signatures.
CODE_SIGNATURES: dict[str, tuple[int, bytes]] = {
    "reset_vector": (0x00000, bytes.fromhex("FA 01 98 7A")),
    "startup_DPP0_DPP1_DPP2": (
        0x17A9E,
        bytes.fromhex("E6 00 04 00 E6 01 05 00 E6 02 06 00"),
    ),
    "select_u16le_axis_at_1099A": (
        0x041A6,
        bytes.fromhex("E6 FC 9A 09"),
    ),
    "select_u8_axis_at_107A1": (
        0x041B6,
        bytes.fromhex("E6 FC A1 07"),
    ),
    "select_table_at_11EAC": (
        0x041D0,
        bytes.fromhex("E6 FC AC 1E"),
    ),
    "call_bilinear_routine_01_C42C": (
        0x041D4,
        bytes.fromhex("DA 01 2C C4"),
    ),
    "limiter_reference_100DB": (
        0x0AEFC,
        bytes.fromhex("F3 F8 DB 00"),
    ),
    "limiter_reference_100E1": (
        0x0AFB6,
        bytes.fromhex("43 F8 E1 00"),
    ),
}
STRUCTURE_SIGNATURES = (
    "reset_vector",
    "startup_DPP0_DPP1_DPP2",
    "select_u16le_axis_at_1099A",
    "select_u8_axis_at_107A1",
    "select_table_at_11EAC",
    "call_bilinear_routine_01_C42C",
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def json_write(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def csv_write(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(header)
        writer.writerows(rows)


def diff_runs(left: bytes, right: bytes) -> tuple[list[int], list[dict[str, Any]]]:
    if len(left) != len(right):
        raise ValueError(f"Cannot compare unequal lengths: {len(left)} vs {len(right)}")
    changed = [index for index, (a, b) in enumerate(zip(left, right)) if a != b]
    runs: list[dict[str, Any]] = []
    if changed:
        start = previous = changed[0]
        for offset in changed[1:]:
            if offset != previous + 1:
                runs.append(
                    {
                        "start": start,
                        "end_inclusive": previous,
                        "length": previous - start + 1,
                    }
                )
                start = offset
            previous = offset
        runs.append(
            {
                "start": start,
                "end_inclusive": previous,
                "length": previous - start + 1,
            }
        )
    for run in runs:
        run["start_hex"] = f"0x{run['start']:05X}"
        run["end_hex"] = f"0x{run['end_inclusive']:05X}"
    return changed, runs


def ff_summary(data: bytes) -> dict[str, Any]:
    runs: list[dict[str, Any]] = []
    start: int | None = None
    for index, value in enumerate(data):
        if value == 0xFF and start is None:
            start = index
        elif value != 0xFF and start is not None:
            length = index - start
            if length >= 16:
                runs.append(
                    {
                        "start": start,
                        "end_inclusive": index - 1,
                        "length": length,
                        "start_hex": f"0x{start:05X}",
                        "end_hex": f"0x{index - 1:05X}",
                    }
                )
            start = None
    if start is not None:
        length = len(data) - start
        if length >= 16:
            runs.append(
                {
                    "start": start,
                    "end_inclusive": len(data) - 1,
                    "length": length,
                    "start_hex": f"0x{start:05X}",
                    "end_hex": f"0x{len(data) - 1:05X}",
                }
            )

    ff_blocks_64 = [
        offset
        for offset in range(0, len(data) - 63, 64)
        if data[offset : offset + 64] == b"\xFF" * 64
    ]
    return {
        "total_ff_bytes": data.count(0xFF),
        "ff_run_count_at_least_16_bytes": len(runs),
        "ff_runs_at_least_16_bytes": runs,
        "fully_ff_aligned_64_byte_blocks": [
            {"start": offset, "start_hex": f"0x{offset:05X}"}
            for offset in ff_blocks_64
        ],
    }


def parse_u16_axis(data: bytes, address: int) -> tuple[int, list[int], list[int]]:
    if address + 2 > len(data):
        raise ValueError(f"u16 axis count outside file at 0x{address:X}")
    count = int.from_bytes(data[address : address + 2], "little")
    start = address + 2
    end = start + count * 2
    if end > len(data):
        raise ValueError(f"u16 axis at 0x{address:X} extends past image end")
    values = [
        int.from_bytes(data[start + 2 * index : start + 2 * index + 2], "little")
        for index in range(count)
    ]
    return count, values, [start, end]


def parse_u8_axis(data: bytes, address: int) -> tuple[int, list[int], list[int]]:
    if address + 1 > len(data):
        raise ValueError(f"u8 axis count outside file at 0x{address:X}")
    count = data[address]
    start = address + 1
    end = start + count
    if end > len(data):
        raise ValueError(f"u8 axis at 0x{address:X} extends past image end")
    return count, list(data[start:end]), [start, end]


def is_strictly_increasing(values: list[int]) -> bool:
    return all(left < right for left, right in zip(values, values[1:]))


def code_signature_report(data: bytes) -> dict[str, dict[str, Any]]:
    report: dict[str, dict[str, Any]] = {}
    for name, (offset, expected) in CODE_SIGNATURES.items():
        actual = data[offset : offset + len(expected)]
        report[name] = {
            "offset": offset,
            "offset_hex": f"0x{offset:05X}",
            "expected_hex": expected.hex(" ").upper(),
            "actual_hex": actual.hex(" ").upper(),
            "match": actual == expected,
        }
    return report


def disasm_reconstruction(disasm_data: bytes, ac_data: bytes) -> dict[str, Any]:
    listing = disasm_data.decode("ascii", errors="replace")
    records: list[tuple[int, bytes, int]] = []
    for line_number, line in enumerate(listing.splitlines(), start=1):
        match = re.match(
            r"^([0-9A-Fa-f]{8})[ \t]+([0-9A-Fa-f]{2,8})[ \t]+", line
        )
        if not match:
            continue
        address = int(match.group(1), 16)
        encoded = match.group(2)
        if len(encoded) % 2:
            continue
        records.append((address, bytes.fromhex(encoded), line_number))
    reconstructed = b"".join(record[1] for record in records)
    normalized_source = ac_data.replace(b"\r\n", b"\n")
    zipped_mismatches = [
        index
        for index, (left, right) in enumerate(zip(reconstructed, ac_data))
        if left != right
    ]
    at_473c = next((row for row in records if row[0] == 0x0473C), None)
    return {
        "listing_path": relative(DISASSEMBLY_PATH),
        "listing_sha256": sha256(disasm_data),
        "parsed_instruction_rows": len(records),
        "reconstructed_byte_length": len(reconstructed),
        "AC4329_binary_length": len(ac_data),
        "AC4329_CRLF_pair_count": ac_data.count(b"\r\n"),
        "reconstructed_equals_AC_after_CRLF_to_LF_normalization": (
            reconstructed == normalized_source
        ),
        "reconstructed_equals_original_AC_bytes": reconstructed == ac_data,
        "mismatch_count_over_common_prefix_vs_original_AC": len(zipped_mismatches),
        "first_mismatch_offsets_vs_original_AC": [
            {"offset": offset, "offset_hex": f"0x{offset:05X}"}
            for offset in zipped_mismatches[:16]
        ],
        "listing_row_at_0x0473C": (
            None
            if at_473c is None
            else {
                "listing_line": at_473c[2],
                "bytes_hex": at_473c[1].hex(" ").upper(),
                "AC4329_actual_bytes_at_same_offset": ac_data[
                    at_473c[0] : at_473c[0] + len(at_473c[1])
                ].hex(" ").upper(),
            }
        ),
    }


def parse_archive_entry_and_test() -> dict[str, Any]:
    executable = shutil.which("7z") or shutil.which("7z.exe")
    fallback = Path(r"C:\Program Files\7-Zip\7z.exe")
    if executable is None and fallback.is_file():
        executable = str(fallback)
    if executable is None:
        return {
            "tool": None,
            "status": "ARCHIVE_TEST_UNAVAILABLE",
            "reason": "7-Zip executable not found",
        }

    listing = subprocess.run(
        [executable, "l", "-slt", str(ARCHIVE_PATH)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    blocks = re.split(r"\r?\n\r?\n", listing.stdout)
    entry: dict[str, str] | None = None
    for block in blocks:
        fields: dict[str, str] = {}
        for line in block.splitlines():
            if " = " in line:
                key, value = line.split(" = ", 1)
                fields[key] = value
        normalized = fields.get("Path", "").replace("/", "\\").lower()
        if normalized.endswith("felda50mpi\\50.tun") and fields.get("Folder") == "-":
            entry = fields
            break

    archive_test = subprocess.run(
        [executable, "t", str(ARCHIVE_PATH)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return {
        "tool": str(Path(executable).resolve()),
        "listing_return_code": listing.returncode,
        "archive_test_return_code": archive_test.returncode,
        "archive_test_reports_everything_ok": (
            archive_test.returncode == 0
            and "Everything is Ok" in archive_test.stdout
        ),
        "archive_test_output_tail": archive_test.stdout.splitlines()[-8:],
        "50_TUN_archive_entry": (
            None
            if entry is None
            else {
                "path": entry.get("Path"),
                "size": int(entry["Size"]) if entry.get("Size", "").isdigit() else None,
                "crc32": entry.get("CRC", "").upper(),
                "method": entry.get("Method"),
            }
        ),
    }


def main() -> None:
    expected_originals = set(ORIGINAL_4326_NAMES) | {AC4329_NAME}
    original_paths = sorted(ORIGINALS_DIR.glob("*.BIN"), key=lambda p: p.name.lower())
    if len(original_paths) != 6:
        raise RuntimeError(
            f"Expected exactly six original dumps, found {len(original_paths)}"
        )
    original_by_name = {path.name: path for path in original_paths}
    if not expected_originals.issubset(original_by_name):
        missing = sorted(expected_originals - set(original_by_name))
        raise RuntimeError(f"Missing expected original EPROM files: {missing}")
    eeprom_paths = [
        path for path in original_paths if path.name not in expected_originals
    ]
    if len(eeprom_paths) != 2:
        raise RuntimeError(f"Expected two remaining EEPROM dumps, found {len(eeprom_paths)}")

    own_path = original_by_name["AM27C010@PLCC32(0).BIN"]
    own_replicate_paths = [
        original_by_name["AM27C010@PLCC32(1).BIN"],
        original_by_name["AM27C010@PLCC32(3).BIN"],
    ]
    ac_path = original_by_name[AC4329_NAME]
    ok_path = SOURCES_DIR / OK4326_NAME
    ok_duplicate_path = SOURCES_DIR / OK4326_DUPLICATE_NAME
    required_paths = [
        *original_paths,
        ok_path,
        ok_duplicate_path,
        TUNE_PATH,
        ZERO_TUNE_PATH,
        ARCHIVE_PATH,
        DISASSEMBLY_PATH,
    ]
    for path in required_paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    # Read every evidence input as bytes and retain its exact starting digest.
    raw_by_path = {path: path.read_bytes() for path in required_paths}
    starting_fingerprints = {
        relative(path): {
            "length_bytes": len(data),
            "sha256": sha256(data),
        }
        for path, data in raw_by_path.items()
    }
    for path in original_paths:
        if len(raw_by_path[path]) not in (EXPECTED_SIZE, 256):
            raise RuntimeError(
                f"Unexpected original dump length: {path.name}: "
                f"{len(raw_by_path[path])}"
            )

    own = raw_by_path[own_path]
    ac = raw_by_path[ac_path]
    ok = raw_by_path[ok_path]
    ok_duplicate = raw_by_path[ok_duplicate_path]
    tune = raw_by_path[TUNE_PATH]
    zero_tune = raw_by_path[ZERO_TUNE_PATH]
    disasm_data = raw_by_path[DISASSEMBLY_PATH]

    if any(
        len(raw_by_path[path]) != EXPECTED_SIZE
        for path in (
            own_path,
            ac_path,
            ok_path,
            ok_duplicate_path,
            TUNE_PATH,
            ZERO_TUNE_PATH,
        )
    ):
        raise RuntimeError("EPROM/reference images must each be exactly 131072 bytes")

    archive_result = parse_archive_entry_and_test()
    tune_crc32 = f"{zlib.crc32(tune) & 0xFFFFFFFF:08X}"
    archive_entry = archive_result.get("50_TUN_archive_entry")
    archive_tune_match = bool(
        archive_result.get("archive_test_reports_everything_ok")
        and archive_entry
        and archive_entry.get("size") == len(tune)
        and archive_entry.get("crc32") == tune_crc32
    )
    archive_result["50_TUN_file_crc32"] = tune_crc32
    archive_result["50_TUN_matches_validated_archive_entry"] = archive_tune_match

    compare_images = {
        "own_5WP4326": own,
        "OK4326": ok,
        "AC4329": ac,
        "50TUN_valid": tune,
    }
    map_analysis: dict[str, dict[str, Any]] = {}
    for name, image in compare_images.items():
        if len(image) != EXPECTED_SIZE:
            raise RuntimeError(f"{name} is not a 128 KiB EPROM image")
        rpm_count, rpm_axis, rpm_bounds = parse_u16_axis(image, RPM_AXIS_ADDRESS)
        load_count, load_axis, load_bounds = parse_u8_axis(image, LOAD_AXIS_ADDRESS)
        map_end = MAP_ADDRESS + MAP_BYTES
        if map_end > len(image):
            raise RuntimeError(f"Main map extends past {name} image end")
        if rpm_count != MAP_ROWS or load_count != MAP_COLUMNS:
            raise RuntimeError(
                f"{name}: expected 16x16 axes, found {rpm_count} and {load_count}"
            )
        values = [
            int.from_bytes(image[offset : offset + 2], "little")
            for offset in range(MAP_ADDRESS, map_end, 2)
        ]
        if len(values) != MAP_ROWS * MAP_COLUMNS:
            raise RuntimeError(f"{name}: decoded map cell count is not 256")
        signatures = code_signature_report(image)
        map_analysis[name] = {
            "length_bytes": len(image),
            "map": {
                "address": MAP_ADDRESS,
                "address_hex": f"0x{MAP_ADDRESS:05X}",
                "end_inclusive": map_end - 1,
                "end_inclusive_hex": f"0x{map_end - 1:05X}",
                "end_exclusive": map_end,
                "rows": MAP_ROWS,
                "columns": MAP_COLUMNS,
                "cell_count": len(values),
                "format": "u16 little-endian",
                "raw_unit": "unknown raw unsigned counts",
                "minimum_raw": min(values),
                "maximum_raw": max(values),
            },
            "axis_0x1099A": {
                "count_address": RPM_AXIS_ADDRESS,
                "count_encoding": "u16 little-endian",
                "count": rpm_count,
                "values_address": rpm_bounds[0],
                "end_exclusive": rpm_bounds[1],
                "values_raw": rpm_axis,
                "minimum_raw": min(rpm_axis),
                "maximum_raw": max(rpm_axis),
                "strictly_increasing": is_strictly_increasing(rpm_axis),
            },
            "axis_0x107A1": {
                "count_address": LOAD_AXIS_ADDRESS,
                "count_encoding": "u8",
                "count": load_count,
                "values_address": load_bounds[0],
                "end_exclusive": load_bounds[1],
                "values_raw": load_axis,
                "minimum_raw": min(load_axis),
                "maximum_raw": max(load_axis),
                "strictly_increasing": is_strictly_increasing(load_axis),
            },
            "map_bounds_inside_image": map_end <= len(image),
            "axis_bounds_inside_image": (
                rpm_bounds[1] <= len(image) and load_bounds[1] <= len(image)
            ),
            "code_signatures": signatures,
            "structure_verified": (
                len(image) == EXPECTED_SIZE
                and map_end <= len(image)
                and rpm_bounds[1] <= len(image)
                and load_bounds[1] <= len(image)
                and rpm_count == MAP_ROWS
                and load_count == MAP_COLUMNS
                and is_strictly_increasing(rpm_axis)
                and is_strictly_increasing(load_axis)
                and all(signatures[key]["match"] for key in STRUCTURE_SIGNATURES)
            ),
        }

    comparisons: dict[str, dict[str, Any]] = {}
    comparison_specs = (
        ("own_5WP4326_vs_OK4326", own, ok),
        ("AC4329_vs_OK4326", ac, ok),
        ("50TUN_valid_vs_OK4326", tune, ok),
    )
    diff_csv_rows: list[list[Any]] = []
    for name, left, right in comparison_specs:
        changed, runs = diff_runs(left, right)
        comparisons[name] = {
            "left_length": len(left),
            "right_length": len(right),
            "different_byte_count": len(changed),
            "identical": not changed,
            "runs": runs,
        }
        for run_index, run in enumerate(runs, start=1):
            diff_csv_rows.append(
                [
                    name,
                    run_index,
                    run["start_hex"],
                    run["end_hex"],
                    run["length"],
                ]
            )

    replicate_checks = {}
    for path in own_replicate_paths:
        replicate = raw_by_path[path]
        changed, runs = diff_runs(own, replicate)
        replicate_checks[path.name] = {
            "length_bytes": len(replicate),
            "sha256": sha256(replicate),
            "different_byte_count_vs_primary_own_dump": len(changed),
            "identical_to_primary_own_dump": not changed,
            "runs": runs,
        }
    own_changed_offsets = [
        index for index, (left, right) in enumerate(zip(own, ok)) if left != right
    ]

    ff_patterns = {
        "own_5WP4326": ff_summary(own),
        "OK4326": ff_summary(ok),
        "AC4329": ff_summary(ac),
        "50TUN_valid": ff_summary(tune),
        "50TUN_zero_copy": ff_summary(zero_tune),
    }

    axis_csv_rows: list[list[Any]] = []
    parsed_axes = {
        name: (
            parse_u16_axis(image, RPM_AXIS_ADDRESS)[1],
            parse_u8_axis(image, LOAD_AXIS_ADDRESS)[1],
        )
        for name, image in compare_images.items()
    }
    for index in range(MAP_ROWS):
        values_for_index = {
            name: (axes[0][index], axes[1][index])
            for name, axes in parsed_axes.items()
        }
        axis_csv_rows.append(
            [
                index,
                *[
                    item
                    for name in compare_images
                    for item in values_for_index[name]
                ],
                len({values[0] for values in values_for_index.values()}) == 1,
                len({values[1] for values in values_for_index.values()}) == 1,
            ]
        )

    map_csv_rows: list[list[Any]] = []
    for row in range(MAP_ROWS):
        for column in range(MAP_COLUMNS):
            record: list[Any] = [
                row,
                column,
                f"0x{MAP_ADDRESS + 2 * (row * MAP_COLUMNS + column):05X}",
            ]
            values_by_name: dict[str, int] = {}
            for name, image in compare_images.items():
                rpm_axis, load_axis = parsed_axes[name]
                offset = MAP_ADDRESS + 2 * (row * MAP_COLUMNS + column)
                value = int.from_bytes(image[offset : offset + 2], "little")
                values_by_name[name] = value
                record.extend([rpm_axis[row], load_axis[column], value])
            record.extend(
                [
                    values_by_name["own_5WP4326"] - values_by_name["OK4326"],
                    values_by_name["AC4329"] - values_by_name["OK4326"],
                    values_by_name["50TUN_valid"] - values_by_name["OK4326"],
                ]
            )
            map_csv_rows.append(record)

    disasm_summary = disasm_reconstruction(disasm_data, ac)
    checksum_observations = {
        name: {
            "candidate_address": CHECKSUM_CANDIDATE_ADDRESS,
            "candidate_address_hex": f"0x{CHECKSUM_CANDIDATE_ADDRESS:05X}",
            "observed_bytes_hex": image[
                CHECKSUM_CANDIDATE_ADDRESS : CHECKSUM_CANDIDATE_ADDRESS + 2
            ].hex(" ").upper(),
            "status": "NEOVĚŘEN",
        }
        for name, image in compare_images.items()
    }

    # Re-read each source after analysis and before writing anything. This
    # detects accidental or concurrent changes to the evidence inputs.
    ending_fingerprints: dict[str, dict[str, Any]] = {}
    for path in required_paths:
        after_data = path.read_bytes()
        ending_fingerprints[relative(path)] = {
            "length_bytes": len(after_data),
            "sha256": sha256(after_data),
        }
    source_integrity = {
        path: {
            "before": starting_fingerprints[path],
            "after": ending_fingerprints[path],
            "unchanged": starting_fingerprints[path] == ending_fingerprints[path],
        }
        for path in starting_fingerprints
    }
    if not all(item["unchanged"] for item in source_integrity.values()):
        raise RuntimeError("An evidence source changed while the verifier was running")

    own_vs_ok_differences_are_ff = all(
        own[offset] == 0xFF for offset in own_changed_offsets
    )
    zero_copy_all_zero = all(value == 0 for value in zero_tune)
    ok_duplicate_matches = ok == ok_duplicate
    structure_status = all(
        map_analysis[name]["structure_verified"] for name in compare_images
    )
    report: dict[str, Any] = {
        "title": "Binární ověření Simos 2P / mapa 0x11EAC",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "target": "vlastní 5WP4326, porovnání s OK4326, AC4329 a validní 50.TUN",
            "map_address": "0x11EAC",
            "map_dimensions": "16x16",
            "map_encoding": "u16 little-endian",
            "map_raw_unit": "unknown raw unsigned counts",
            "output_dir": relative(ANALYSIS_DIR),
            "no_performance_or_engine_emulation": True,
        },
        "input_manifest": [
            {
                "role": (
                    "original_dump"
                    if path in original_paths
                    else "reference_or_validation_input"
                ),
                "path": relative(path),
                **starting_fingerprints[relative(path)],
            }
            for path in required_paths
        ],
        "original_dump_inventory": {
            "count": len(original_paths),
            "files": [
                {
                    "path": relative(path),
                    "length_bytes": len(raw_by_path[path]),
                    "sha256": sha256(raw_by_path[path]),
                    "is_128KiB_EPROM": len(raw_by_path[path]) == EXPECTED_SIZE,
                    "is_256B_EEPROM": len(raw_by_path[path]) == 256,
                }
                for path in original_paths
            ],
            "own_5WP4326_EPROM_replicates": replicate_checks,
        },
        "references": {
            "OK4326_duplicate_name": relative(ok_duplicate_path),
            "OK4326_duplicate_is_byte_identical": ok_duplicate_matches,
            "valid_50_TUN_archive_verification": archive_result,
            "zero_50_TUN_copy": {
                "path": relative(ZERO_TUNE_PATH),
                "all_bytes_zero": zero_copy_all_zero,
                "zero_byte_count": zero_tune.count(0),
            },
        },
        "comparisons_vs_OK4326": comparisons,
        "own_5WP4326_vs_OK4326_all_changed_own_bytes_are_FF": (
            own_vs_ok_differences_are_ff
        ),
        "FF_patterns": ff_patterns,
        "map_structure_by_image": map_analysis,
        "axes_are_identical_across_all_four_images": {
            "u16le_axis_0x1099A": all(
                map_analysis[name]["axis_0x1099A"]["values_raw"]
                == map_analysis["OK4326"]["axis_0x1099A"]["values_raw"]
                for name in compare_images
            ),
            "u8_axis_0x107A1": all(
                map_analysis[name]["axis_0x107A1"]["values_raw"]
                == map_analysis["OK4326"]["axis_0x107A1"]["values_raw"]
                for name in compare_images
            ),
        },
        "code_signatures_direct_from_binary": {
            name: map_analysis[name]["code_signatures"] for name in compare_images
        },
        "old_disassembly_CRLF_reconstruction": disasm_summary,
        "checksum": {
            "status": "NEOVĚŘEN",
            "reason": "není ověřen algoritmus, rozsah výpočtu ani validační příklad",
            "observed_candidate_words": checksum_observations,
        },
        "source_integrity_before_after": {
            "all_inputs_unchanged": all(
                item["unchanged"] for item in source_integrity.values()
            ),
            "files": source_integrity,
        },
        "conclusions_and_limits": {
            "structure_status": (
                "STRUCTURE_VERIFIED" if structure_status else "STRUCTURE_NOT_VERIFIED"
            ),
            "semantics_status": "SEMANTICS_UNPROVEN",
            "same_three_saved_5WP4326_reads_do_not_exclude_systematic_read_error": True,
            "raw_map_unit": "unknown unsigned counts; no kW conversion",
            "checksum_status": "NEOVĚŘEN",
            "engine_emulation_performed": False,
            "power_in_kW_claimed": False,
            "what_binary_evidence_cannot_prove": [
                "bezchybnost fyzického čtení čipu bez nezávislého opakovaného čtení",
                "fyzikální význam a jednotku surových buněk mapy",
                "platnost checksumu bez známého algoritmu a rozsahu",
                "chování auta, bezpečnost kalibrace ani změnu výkonu",
            ],
        },
    }

    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    json_write(ANALYSIS_DIR / "overeni_re_2026_10_22.json", report)
    csv_write(
        ANALYSIS_DIR / "diff_runs_vs_OK4326.csv",
        ["comparison", "run_index", "start_hex", "end_inclusive_hex", "length_bytes"],
        diff_csv_rows,
    )
    axis_header = ["index"]
    for name in compare_images:
        axis_header.extend([f"{name}_axis_1099A_u16le_raw", f"{name}_axis_107A1_u8_raw"])
    axis_header.extend(["axis_1099A_equal_all_four", "axis_107A1_equal_all_four"])
    csv_write(ANALYSIS_DIR / "axes_4way.csv", axis_header, axis_csv_rows)
    map_header = ["row", "column", "EPROM_offset"]
    for name in compare_images:
        map_header.extend(
            [
                f"{name}_axis_1099A_u16le_raw",
                f"{name}_axis_107A1_u8_raw",
                f"{name}_map_u16le_raw",
            ]
        )
    map_header.extend(
        [
            "own_5WP4326_minus_OK4326_raw",
            "AC4329_minus_OK4326_raw",
            "50TUN_valid_minus_OK4326_raw",
        ]
    )
    csv_write(ANALYSIS_DIR / "map_0x11EAC_4way_16x16.csv", map_header, map_csv_rows)

    md_lines = [
        "# Binární ověření ECU Felicia — 22. 10. 2026",
        "",
        "## Výsledek",
        "",
        f"- Struktura hlavní tabulky: **{'STRUCTURE_VERIFIED' if structure_status else 'STRUCTURE_NOT_VERIFIED'}**.",
        "- Význam mapy: **SEMANTICS_UNPROVEN**. Buňky jsou surové hodnoty u16 little-endian; jejich fyzikální jednotka není tímto ověřením určena.",
        "- Kontrolní součet: **NEOVĚŘEN**; algoritmus ani rozsah výpočtu nejsou doloženy.",
        "- Nebyla provedena emulace ECU ani motoru a nejsou uváděny kW.",
        "",
        "## Vstupy a zachování zdrojů",
        "",
        f"Načteno bylo všech {len(original_paths)} původních dumpů binárně. SHA256 a délky všech originálů i referencí jsou v overeni_re_2026_10_22.json. Kontrola hashů před a po analýze: **{'všechny vstupy beze změny' if all(item['unchanged'] for item in source_integrity.values()) else 'změna vstupu'}**.",
        f"Reference OK4326 a další stažená kopie jsou byte-for-byte shodné: **{ok_duplicate_matches}**.",
        f"Validní archivní 50.TUN: velikost {len(tune)} B, CRC32 {tune_crc32}, ověření archivu a shoda s položkou archivu: **{archive_tune_match}**.",
        f"Další kopie 50.TUN: všech {len(zero_tune)} bajtů je nula: **{zero_copy_all_zero}**.",
        "",
        "## Rozdíly proti OK4326",
        "",
        "| Porovnání | Odlišné bajty | Souvislé běhy |",
        "|---|---:|---:|",
    ]
    for name, summary in comparisons.items():
        md_lines.append(
            f"| {name} | {summary['different_byte_count']} | {len(summary['runs'])} |"
        )
    md_lines.extend(
        [
            "",
            f"U tří uložených vlastních EPROM čtení jsou oba další dumpy shodné s primárním: **{all(item['identical_to_primary_own_dump'] for item in replicate_checks.values())}**. Tato shoda ale nevylučuje systematickou chybu čtení, která by se opakovala při všech třech čteních.",
            f"Všechny vlastní bajty lišící se od OK4326 jsou FF: **{own_vs_ok_differences_are_ff}**. Zarovnané 64B bloky vyplněné FF jsou vypsané v JSON.",
            "",
            "## Struktura mapy",
            "",
            "Kódové podpisy resetu, startu, odkazů na obě osy, tabulku 0x11EAC a interpolační rutinu byly porovnány přímo s bajty každého ze čtyř obrazů. Přehled očekávaných a skutečných bajtů je v JSON. Rozměr tabulky je 16×16, uložená oblast 0x11EAC–0x120AB, 256 buněk u16LE. Počty os se čtou jako u16LE z 0x1099A a u8 z 0x107A1; obě osy jsou kontrolovány na délku, hranice obrazu a přísně rostoucí hodnoty.",
            "",
            "Soubor axes_4way.csv obsahuje raw uzly os ve všech čtyřech obrazech. map_0x11EAC_4way_16x16.csv obsahuje pro každou buňku offset, oba raw uzly os a hodnoty čtyř obrazů včetně rozdílů proti OK4326. diff_runs_vs_OK4326.csv uvádí souvislé běhy rozdílů.",
            "",
            "## Starý disassembly",
            "",
            f"Rekonstrukce bajtů ze starého textového disassembly má {disasm_summary['reconstructed_byte_length']} B oproti {disasm_summary['AC4329_binary_length']} B zdrojového AC4329. Po nahrazení CRLF dvojic jediným LF odpovídá rekonstrukce zdroji: **{disasm_summary['reconstructed_equals_AC_after_CRLF_to_LF_normalization']}**; přesnému původnímu binárnímu souboru neodpovídá. Podrobný počet CRLF, rozdílů a první problematické řádky jsou v JSON. Kódové podpisy výše se ověřují z původních binárních bajtů, nikoli z tohoto disassembly.",
            "",
            "## Hranice závěru",
            "",
            "Ověření potvrzuje uloženou strukturu, délky, hashe, rozdíly a přímé bajtové podpisy. Samo o sobě neprokazuje správné přečtení každého fyzického bajtu, význam mapy v řízení motoru, checksum, bezpečnost úpravy ani její výkonový účinek.",
            "",
        ]
    )
    (ANALYSIS_DIR / "report.md").write_text(
        "\n".join(md_lines), encoding="utf-8", newline="\n"
    )
    print(
        json.dumps(
            {
                "output_dir": str(ANALYSIS_DIR.resolve()),
                "structure_status": report["conclusions_and_limits"]["structure_status"],
                "semantics_status": report["conclusions_and_limits"]["semantics_status"],
                "diff_counts": {
                    name: item["different_byte_count"]
                    for name, item in comparisons.items()
                },
                "source_inputs_unchanged": report["source_integrity_before_after"][
                    "all_inputs_unchanged"
                ],
                "archive_tune_validated": archive_tune_match,
                "disasm_crlf_normalization_match": disasm_summary[
                    "reconstructed_equals_AC_after_CRLF_to_LF_normalization"
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
