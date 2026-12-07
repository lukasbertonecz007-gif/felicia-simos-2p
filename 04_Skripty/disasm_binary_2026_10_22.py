from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "08_Nastroje" / "c166-dis"
COPY_DIR = ROOT / "08_Nastroje" / "RE_2026-10-22" / "c166-dis-binary"
OUTPUT_DIR = ROOT / "03_Analyzy" / "RE_2026-10-22" / "disassembly"
IMAGE_SIZE = 0x20000
IMAGE_LENGTH_ARG = "20000"

INPUTS = [
    {
        "label": "own_0",
        "path": ROOT / "01_Originalni_dumpy" / "AM27C010@PLCC32(0).BIN",
    },
    {
        "label": "OK4326",
        "path": ROOT / "02_Stazene_podklady" / "OKSkodn___S.4326",
    },
    {
        "label": "AC4329",
        "path": next(
            path
            for path in (ROOT / "01_Originalni_dumpy").glob("AM27C010@PLCC32*")
            if "klimatizace" in path.name
        ),
    },
]

SOURCE_NAMES = (
    "c166-dis.pl",
    "c166_is.txt",
    "c166_cc.txt",
    "c166_sfr.txt",
)
OPEN_INPUT_LINE = (
    b'open (IFILE,"<$ARGV[0]") || die ("Can not open input file");'
)
INSTRUCTION_LINE = re.compile(
    rb"^([0-9A-Fa-f]{8}) {2}([0-9A-Fa-f]{4,8})[ \t]+(.*)$"
)
ADDRESS_PREFIX = re.compile(rb"^[0-9A-Fa-f]{8}\s")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def patch_copied_disassembler(source: bytes) -> tuple[bytes, dict[str, Any]]:
    require(
        source.count(OPEN_INPUT_LINE) == 1,
        "Expected exactly one original input-open line in c166-dis.pl",
    )
    require(
        b"binmode(IFILE);" not in source,
        "The upstream source already contains binmode(IFILE); refusing an ambiguous patch",
    )
    position = source.index(OPEN_INPUT_LINE) + len(OPEN_INPUT_LINE)
    if source[position : position + 2] == b"\r\n":
        newline = b"\r\n"
    elif source[position : position + 1] == b"\n":
        newline = b"\n"
    else:
        raise RuntimeError("Could not identify newline after input-open line")
    patched = source[:position] + newline + b"binmode(IFILE);" + source[position:]
    return patched, {
        "file": "c166-dis.pl",
        "operation": "insert one line immediately after the input open",
        "before_line": OPEN_INPUT_LINE.decode("ascii"),
        "inserted_line": "binmode(IFILE);",
        "newline_bytes": "CRLF" if newline == b"\r\n" else "LF",
    }


def parse_and_validate_listing(
    stdout: bytes, source: bytes
) -> dict[str, Any]:
    reconstructed = bytearray(len(source))
    coverage = bytearray(len(source))
    instruction_count = 0
    empty_decode_count = 0
    incomplete_instruction_count = 0
    incomplete_marker_count = 0
    unknown_marker_count = 0
    malformed_address_line_count = 0
    overlap_byte_count = 0
    out_of_range_instruction_count = 0
    address_discontinuities: list[dict[str, int]] = []
    byte_mismatches: list[int] = []
    empty_decode_samples: list[str] = []
    incomplete_samples: list[str] = []
    expected_next_address = 0

    for line_number, line in enumerate(stdout.splitlines(), start=1):
        match = INSTRUCTION_LINE.match(line)
        if match is None:
            if ADDRESS_PREFIX.match(line):
                malformed_address_line_count += 1
            continue

        instruction_count += 1
        address = int(match.group(1), 16)
        encoded_bytes = match.group(2)
        decoded_text = match.group(3).strip()
        instruction_bytes = bytes.fromhex(encoded_bytes.decode("ascii"))

        if address != expected_next_address:
            address_discontinuities.append(
                {
                    "line": line_number,
                    "expected_address": expected_next_address,
                    "actual_address": address,
                }
            )
        expected_next_address = address + len(instruction_bytes)

        if not decoded_text:
            empty_decode_count += 1
            if len(empty_decode_samples) < 20:
                empty_decode_samples.append(f"0x{address:08X}")
        if b"INCOMPLETE" in match.group(3):
            incomplete_instruction_count += 1
            incomplete_marker_count += match.group(3).count(b"INCOMPLETE")
            if len(incomplete_samples) < 20:
                incomplete_samples.append(f"0x{address:08X}")
        if b"UNKNOWN" in match.group(3).upper():
            unknown_marker_count += 1

        end_address = address + len(instruction_bytes)
        if address < 0 or end_address > len(source):
            out_of_range_instruction_count += 1
            continue

        for offset, value in enumerate(instruction_bytes):
            absolute_address = address + offset
            if coverage[absolute_address]:
                overlap_byte_count += 1
            coverage[absolute_address] = 1
            reconstructed[absolute_address] = value
            if value != source[absolute_address]:
                if len(byte_mismatches) < 100:
                    byte_mismatches.append(absolute_address)

    uncovered_byte_count = coverage.count(0)
    actual_mismatch_count = sum(
        reconstructed[index] != source[index]
        for index in range(len(source))
        if coverage[index]
    )
    addresses_match = (
        instruction_count > 0
        and not address_discontinuities
        and malformed_address_line_count == 0
        and overlap_byte_count == 0
        and uncovered_byte_count == 0
        and out_of_range_instruction_count == 0
        and expected_next_address == len(source)
    )
    bytes_match = actual_mismatch_count == 0 and bytes(reconstructed) == source

    return {
        "instruction_record_count": instruction_count,
        "reconstructed_byte_count": int(coverage.count(1)),
        "expected_byte_count": len(source),
        "address_records_are_contiguous_from_zero_to_eof": addresses_match,
        "address_discontinuity_count": len(address_discontinuities),
        "address_discontinuity_samples": address_discontinuities[:20],
        "malformed_address_line_count": malformed_address_line_count,
        "overlap_byte_count": overlap_byte_count,
        "uncovered_byte_count": uncovered_byte_count,
        "out_of_range_instruction_count": out_of_range_instruction_count,
        "byte_mismatch_count": actual_mismatch_count,
        "byte_mismatch_address_samples": [
            f"0x{address:08X}" for address in byte_mismatches
        ],
        "reconstructed_sha256": sha256(bytes(reconstructed)),
        "source_sha256": sha256(source),
        "bytes_match_input_exactly": bytes_match,
        "empty_or_unrecognized_decode_count": empty_decode_count,
        "empty_or_unrecognized_decode_samples": empty_decode_samples,
        "incomplete_instruction_count": incomplete_instruction_count,
        "incomplete_marker_count": incomplete_marker_count,
        "incomplete_instruction_samples": incomplete_samples,
        "explicit_unknown_marker_count": unknown_marker_count,
        "pass": addresses_match and bytes_match,
    }


def main() -> int:
    perl = shutil.which("perl")
    require(perl is not None, "perl.exe was not found on PATH")
    require(SOURCE_DIR.is_dir(), f"Missing source directory: {SOURCE_DIR}")
    require(
        all(path.is_file() for path in (item["path"] for item in INPUTS)),
        "One or more requested EPROM inputs are missing",
    )

    COPY_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    unexpected_copy_files = sorted(
        path.name
        for path in COPY_DIR.iterdir()
        if path.is_file() and path.name not in SOURCE_NAMES
    )
    require(
        not unexpected_copy_files,
        f"Unexpected files already exist in the copied source directory: {unexpected_copy_files}",
    )

    copied_sources: list[dict[str, str]] = []
    patch_record: dict[str, Any] | None = None
    for name in SOURCE_NAMES:
        original_bytes = (SOURCE_DIR / name).read_bytes()
        copied_path = COPY_DIR / name
        if name == "c166-dis.pl":
            copied_bytes, patch_record = patch_copied_disassembler(original_bytes)
        else:
            copied_bytes = original_bytes
        copied_path.write_bytes(copied_bytes)
        copied_sources.append(
            {
                "name": name,
                "source_sha256": sha256(original_bytes),
                "copied_sha256": sha256(copied_bytes),
                "identical_to_source": copied_bytes == original_bytes,
            }
        )

    require(
        (COPY_DIR / "c166_is.txt").read_bytes()
        == (SOURCE_DIR / "c166_is.txt").read_bytes(),
        "Copied opcode table differs from source",
    )
    require(
        (COPY_DIR / "c166_cc.txt").read_bytes()
        == (SOURCE_DIR / "c166_cc.txt").read_bytes(),
        "Copied condition-code table differs from source",
    )
    require(
        (COPY_DIR / "c166_sfr.txt").read_bytes()
        == (SOURCE_DIR / "c166_sfr.txt").read_bytes(),
        "Copied SFR table differs from source",
    )

    try:
        upstream = {
            "remote": subprocess.run(
                ["git", "-C", str(SOURCE_DIR), "remote", "get-url", "origin"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
            ).stdout.decode("utf-8", "replace").strip(),
            "commit": subprocess.run(
                ["git", "-C", str(SOURCE_DIR), "rev-parse", "HEAD"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
            ).stdout.decode("ascii", "replace").strip(),
        }
    except (OSError, subprocess.CalledProcessError):
        upstream = {"remote": None, "commit": None}

    results: list[dict[str, Any]] = []
    overall_pass = True
    perl_environment = os.environ.copy()
    perl_environment["LC_ALL"] = "C"
    perl_environment["LANG"] = "C"
    for item in INPUTS:
        source_path: Path = item["path"]
        source = source_path.read_bytes()
        if len(source) != IMAGE_SIZE:
            raise RuntimeError(
                f"{source_path} is {len(source)} bytes; expected exactly {IMAGE_SIZE}"
            )

        command = [
            perl,
            str(COPY_DIR / "c166-dis.pl"),
            str(source_path),
            "0",
            IMAGE_LENGTH_ARG,
        ]
        completed = subprocess.run(
            command,
            cwd=COPY_DIR,
            env=perl_environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        output_path = OUTPUT_DIR / f"{item['label']}.disassembly.txt"
        output_path.write_bytes(completed.stdout)
        validation = parse_and_validate_listing(completed.stdout, source)
        if completed.returncode != 0:
            validation["pass"] = False
        overall_pass = overall_pass and validation["pass"]

        results.append(
            {
                "label": item["label"],
                "input": str(source_path),
                "input_size": len(source),
                "input_sha256": sha256(source),
                "command": command,
                "process_returncode": completed.returncode,
                "stderr_utf8": completed.stderr.decode("utf-8", "replace"),
                "stdout_path": str(output_path),
                "stdout_size": len(completed.stdout),
                "stdout_sha256": sha256(completed.stdout),
                "validation": validation,
            }
        )

    report = {
        "report_type": "C166 linear disassembly byte/address verification",
        "date": "2026-10-22",
        "tool": {
            **upstream,
            "perl_executable": perl,
            "copied_source_directory": str(COPY_DIR),
            "copied_sources": copied_sources,
            "patch": patch_record,
            "patch_scope": "Only the copied c166-dis.pl was changed; the original repository was read-only.",
        },
        "invocation": {
            "start_address_hex": "0",
            "length_argument_hex": IMAGE_LENGTH_ARG,
            "expected_image_length": IMAGE_SIZE,
            "stdout_capture": "subprocess stdout captured as bytes and written without text decoding",
        },
        "interpretation_limits": [
            "This is a linear disassembly and does not distinguish executable code from tables or other data.",
            "Opcode pattern handling and incomplete operand decoders in c166-dis may produce incorrect instruction meanings even when the emitted byte strings round-trip exactly.",
            "Exact byte/address round-trip validates listing coverage and file offsets, not the semantic correctness of decoded instructions.",
        ],
        "known_decoder_limitations": [
            {
                "id": "cRw_two_bit_register_operand_padding",
                "source_function": "cRw, copied c166-dis.pl lines 92-95",
                "source_expression": '"R".ord(pack("B*", "0000".shift()))',
                "mechanism": "The helper prefixes four zero bits even when called with a two-bit indirect-register field; the packed value can therefore be rendered as a 4x register index.",
                "example": {
                    "address": "0x0001C2CC",
                    "bytes": "48 5B",
                    "current_listing": "CMP R5,[R12]",
                    "candidate_indirect_register": "R3",
                    "independent_cross_check": "pending second-engine confirmation",
                },
                "status": "known decoder limitation; intentionally not patched in this run",
            }
        ],
        "all_images_pass": overall_pass,
        "images": results,
    }

    report_path = OUTPUT_DIR / "disassembly_validation.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({"all_images_pass": overall_pass, "report": str(report_path)}, ensure_ascii=False))
    return 0 if overall_pass else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
