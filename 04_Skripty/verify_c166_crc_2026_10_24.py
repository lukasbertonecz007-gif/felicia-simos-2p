"""Read-only verification of the C166 CRC path found in 5WP4326/4329 images.

The program reads the named local images and writes a JSON result to stdout.
It never edits an input, generates a modified EPROM image, or accesses hardware.
Run from any directory with:
    python 04_Skripty/verify_c166_crc_2026_10_24.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
IMAGE_SIZE = 0x20000
CRC_START = 0x10000
CRC_END_INCLUSIVE = 0x125E9
CRC_SEED_OFFSET = 0x10044
CRC_WORD_OFFSET = 0x125EA
CRC_POLYNOMIAL = 0xA001

INPUTS = {
    "own_5WP4326": Path("01_Originalni_dumpy/AM27C010@PLCC32(0).BIN"),
    "OK4326": Path("02_Stazene_podklady/OKSkodn___S.4326"),
    "AC4329": Path(
        "01_Originalni_dumpy/AM27C010@PLCC32(1.3MPI 50kw)"
        "(klimatizace)(5WP4329 06)(047 906 030 N)(Benzin SIMONS2.3D.BIN"
    ),
    "50TUN_archive_validated": Path(
        "02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/50.TUN"
    ),
}

CODE_RANGE = (0x16A5A, 0x16CA8)
POINTER_TABLE_RANGE = (0x18168, 0x1817C)


def crc_update_like_helper(crc: int, byte: int) -> int:
    """Emulate helper 1:6C76: eight reflected feedback/shift rounds."""
    data = byte
    for _ in range(8):
        feedback = (crc ^ data) & 1
        crc >>= 1
        if feedback:
            crc ^= CRC_POLYNOMIAL
        data >>= 1
    return crc & 0xFFFF


def compute_range_crc(image: bytes, seed: int) -> int:
    crc = seed
    for byte in image[CRC_START : CRC_END_INCLUSIVE + 1]:
        crc = crc_update_like_helper(crc, byte)
    return crc


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    images: dict[str, bytes] = {}
    records: list[dict[str, object]] = []
    for name, relative_path in INPUTS.items():
        path = ROOT / relative_path
        image = path.read_bytes()
        if len(image) != IMAGE_SIZE:
            raise ValueError(f"{relative_path} has {len(image)} bytes, expected {IMAGE_SIZE}")
        images[name] = image

        seed_bytes = image[CRC_SEED_OFFSET : CRC_SEED_OFFSET + 2]
        stored_bytes = image[CRC_WORD_OFFSET : CRC_WORD_OFFSET + 2]
        seed = int.from_bytes(seed_bytes, "little")
        stored = int.from_bytes(stored_bytes, "little")
        computed = compute_range_crc(image, seed)
        records.append(
            {
                "name": name,
                "path": relative_path.as_posix(),
                "length_bytes": len(image),
                "sha256": sha256(image),
                "seed": {
                    "file_offset": f"0x{CRC_SEED_OFFSET:05X}",
                    "raw_hex": seed_bytes.hex(" ").upper(),
                    "value_u16_le": f"0x{seed:04X}",
                },
                "stored_crc": {
                    "file_offset": f"0x{CRC_WORD_OFFSET:05X}",
                    "raw_hex": stored_bytes.hex(" ").upper(),
                    "value_u16_le": f"0x{stored:04X}",
                },
                "computed_crc_u16": f"0x{computed:04X}",
                "matches": computed == stored,
            }
        )

    own = images["own_5WP4326"]
    code_identity = {
        name: {
            "crc_routine_bytes_match_own": image[CODE_RANGE[0] : CODE_RANGE[1]]
            == own[CODE_RANGE[0] : CODE_RANGE[1]],
            "pointer_table_bytes_match_own": image[
                POINTER_TABLE_RANGE[0] : POINTER_TABLE_RANGE[1]
            ]
            == own[POINTER_TABLE_RANGE[0] : POINTER_TABLE_RANGE[1]],
        }
        for name, image in images.items()
        if name in {"OK4326", "AC4329"}
    }

    ff_start, ff_end_exclusive = 0x4100, 0x4140
    own_ff = own[ff_start:ff_end_exclusive]
    report = {
        "schema": "c166_crc_verification_v1",
        "purpose": "Compute-only check of the statically decoded 5WP image CRC path.",
        "algorithm": {
            "name": "C166 reflected CRC-16 update",
            "polynomial_u16": f"0x{CRC_POLYNOMIAL:04X}",
            "per_byte_bits": 8,
            "seed_source": f"LE16(file[0x{CRC_SEED_OFFSET:05X}:0x{CRC_SEED_OFFSET + 2:05X}])",
            "covered_file_range_inclusive": [
                f"0x{CRC_START:05X}",
                f"0x{CRC_END_INCLUSIVE:05X}",
            ],
            "covered_length_bytes": CRC_END_INCLUSIVE - CRC_START + 1,
            "stored_word_offset": f"0x{CRC_WORD_OFFSET:05X}",
            "stored_word_endian": "little",
            "firmware_code_anchors": {
                "caller": "file 0x071BE: CALLS 01:6A5A (guarded by E234 state)",
                "range_scan": "file 0x16A5A-0x16CA7",
                "byte_update_helper": "file 0x16C76-0x16CA7; XOR #0xA001 at 0x16C8C",
                "range_pointer_table": "file 0x18168-0x1817B",
            },
        },
        "image_results": records,
        "own_4326_ff_hole_outside_crc_range": {
            "file_range_inclusive": [f"0x{ff_start:05X}", f"0x{ff_end_exclusive - 1:05X}"],
            "all_bytes_ff": all(byte == 0xFF for byte in own_ff),
            "byte_count": len(own_ff),
            "covered_by_this_crc": False,
            "whole_image_or_first_64k_check_claimed": False,
        },
        "shared_code_identity": code_identity,
        "programmer_byte_sum_own": f"0x{sum(own):08X}",
        "writes_to_inputs": False,
        "hardware_access": False,
    }

    json.dump(report, sys.stdout, indent=2)
    sys.stdout.write("\n")
    if not all(record["matches"] for record in records):
        return 1
    if not all(
        all(checks.values()) for checks in code_identity.values()
    ):
        return 2
    if not report["own_4326_ff_hole_outside_crc_range"]["all_bytes_ff"]:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
