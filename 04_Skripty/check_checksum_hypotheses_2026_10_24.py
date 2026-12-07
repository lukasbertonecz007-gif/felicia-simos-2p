#!/usr/bin/env python3
"""Bounded numeric audit of the candidate 16-bit word at ROM offset 0x125EA.

Reads four existing images and writes only the requested JSON and Markdown
artifacts. A numerical match is a candidate, not proof of ECU checksum logic.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any


BASE = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE / "03_Analyzy" / "RE_2026-10-24"
CHECKSUM_OFFSET = 0x125EA
CHECKSUM_SIZE = 2

INPUTS = {
    "own_5WP4326": BASE / "01_Originalni_dumpy" / "AM27C010@PLCC32(0).BIN",
    "OK4326": BASE / "02_Stazene_podklady" / "AM27C010@PLCC32 felicia.BIN",
    "AC4329": BASE
    / "01_Originalni_dumpy"
    / "AM27C010@PLCC32(1.3MPI 50kw)(klimatizace)(5WP4329 06)(047 906 030 N)(Benzin SIMONS2.3D.BIN",
    "50TUN_valid": BASE
    / "02_Stazene_podklady"
    / "felda50mpi_898_7z"
    / "Felda50MPI"
    / "50.TUN",
}

# End offsets are exclusive. The first three ranges naturally stop at the
# checksum field. The whole-ROM range explicitly omits its two bytes.
RANGES = [
    {"id": "rom_10000_to_125ea", "start": 0x10000, "end": 0x125EA, "skip": []},
    {"id": "rom_10060_to_125ea", "start": 0x10060, "end": 0x125EA, "skip": []},
    {"id": "rom_00000_to_125ea", "start": 0x00000, "end": 0x125EA, "skip": []},
    {
        "id": "whole_rom_00000_to_20000_excluding_checksum",
        "start": 0x00000,
        "end": 0x20000,
        "skip": [[0x125EA, 0x125EC]],
    },
]


def crc16(data: bytes, *, poly: int, init: int, refin: bool, refout: bool, xorout: int) -> int:
    """CRC-16 using the normal (MSB-first) polynomial representation."""
    reg = init & 0xFFFF
    if refin:
        reflected_poly = reflect(poly & 0xFFFF, 16)
        for byte in data:
            reg ^= byte
            for _ in range(8):
                reg = ((reg >> 1) ^ reflected_poly) if (reg & 1) else (reg >> 1)
    else:
        for byte in data:
            reg ^= byte << 8
            for _ in range(8):
                reg = (((reg << 1) ^ poly) if (reg & 0x8000) else (reg << 1)) & 0xFFFF
    if refout != refin:
        reg = reflect(reg, 16)
    return (reg ^ xorout) & 0xFFFF


def reflect(value: int, width: int) -> int:
    out = 0
    for bit in range(width):
        if value & (1 << bit):
            out |= 1 << (width - 1 - bit)
    return out


CRC_SPECS: list[dict[str, Any]] = [
    {"name": "CRC-16/ARC (IBM-ARC)", "poly": 0x8005, "init": 0x0000, "refin": True, "refout": True, "xorout": 0x0000},
    {"name": "CRC-16/MODBUS", "poly": 0x8005, "init": 0xFFFF, "refin": True, "refout": True, "xorout": 0x0000},
    {"name": "CRC-16/MAXIM-DOW", "poly": 0x8005, "init": 0x0000, "refin": True, "refout": True, "xorout": 0xFFFF},
    {"name": "CRC-16/USB", "poly": 0x8005, "init": 0xFFFF, "refin": True, "refout": True, "xorout": 0xFFFF},
    {"name": "CRC-16/BUYPASS", "poly": 0x8005, "init": 0x0000, "refin": False, "refout": False, "xorout": 0x0000},
    {"name": "CRC-16/CCITT-FALSE", "poly": 0x1021, "init": 0xFFFF, "refin": False, "refout": False, "xorout": 0x0000},
    {"name": "CRC-16/XMODEM", "poly": 0x1021, "init": 0x0000, "refin": False, "refout": False, "xorout": 0x0000},
    {"name": "CRC-16/KERMIT", "poly": 0x1021, "init": 0x0000, "refin": True, "refout": True, "xorout": 0x0000},
    {"name": "CRC-16/X25 (ISO-HDLC)", "poly": 0x1021, "init": 0xFFFF, "refin": True, "refout": True, "xorout": 0xFFFF},
    {"name": "CRC-16/AUG-CCITT", "poly": 0x1021, "init": 0x1D0F, "refin": False, "refout": False, "xorout": 0x0000},
    {"name": "CRC-16/GENIBUS", "poly": 0x1021, "init": 0xFFFF, "refin": False, "refout": False, "xorout": 0xFFFF},
    {"name": "CRC-16/DNP", "poly": 0x3D65, "init": 0x0000, "refin": True, "refout": True, "xorout": 0xFFFF},
    {"name": "CRC-16/T10-DIF", "poly": 0x8BB7, "init": 0x0000, "refin": False, "refout": False, "xorout": 0x0000},
    {"name": "CRC-16/DECT-X", "poly": 0x0589, "init": 0x0000, "refin": False, "refout": False, "xorout": 0x0000},
]


def sum8(data: bytes) -> int:
    return sum(data) & 0xFF


def sum_words(data: bytes, endian: str) -> list[int]:
    if len(data) % 2:
        raise ValueError("Word checksum range has odd byte length; no implicit padding is allowed")
    return [int.from_bytes(data[i : i + 2], endian) for i in range(0, len(data), 2)]


def ones_complement_add(words: list[int]) -> int:
    total = 0
    for word in words:
        total += word
        total = (total & 0xFFFF) + (total >> 16)
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return total & 0xFFFF


def checksum_algorithms(data: bytes) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}

    s8 = sum8(data)
    out["sum8_mod_256_zero_extend"] = {"value": s8, "width_bits": 8, "family": "sum8", "parameters": {"modulus": 256}}
    out["sum8_ones_complement_zero_extend"] = {"value": (~s8) & 0xFF, "width_bits": 8, "family": "sum8_complement", "parameters": {"base": "sum8_mod_256", "complement": "ones", "modulus": 256}}
    out["sum8_twos_complement_zero_extend"] = {"value": (-s8) & 0xFF, "width_bits": 8, "family": "sum8_complement", "parameters": {"base": "sum8_mod_256", "complement": "twos", "modulus": 256}}

    byte_sum = sum(data)
    out["sum_bytes_mod_65536"] = {"value": byte_sum & 0xFFFF, "width_bits": 16, "family": "sum_bytes", "parameters": {"modulus": 65536}}
    out["sum_bytes_ones_complement_16"] = {"value": (~byte_sum) & 0xFFFF, "width_bits": 16, "family": "sum_bytes_complement", "parameters": {"base": "sum_bytes_mod_65536", "complement": "ones", "modulus": 65536}}
    out["sum_bytes_twos_complement_16"] = {"value": (-byte_sum) & 0xFFFF, "width_bits": 16, "family": "sum_bytes_complement", "parameters": {"base": "sum_bytes_mod_65536", "complement": "twos", "modulus": 65536}}

    for endian in ("little", "big"):
        words = sum_words(data, endian)
        total = sum(words)
        label = "le" if endian == "little" else "be"
        out[f"sum16_{label}_words_mod_65536"] = {"value": total & 0xFFFF, "width_bits": 16, "family": "sum16_words", "parameters": {"word_endian": endian, "modulus": 65536}}
        out[f"sum16_{label}_words_ones_complement"] = {"value": (~total) & 0xFFFF, "width_bits": 16, "family": "sum16_words_complement", "parameters": {"word_endian": endian, "complement": "ones", "modulus": 65536}}
        out[f"sum16_{label}_words_twos_complement"] = {"value": (-total) & 0xFFFF, "width_bits": 16, "family": "sum16_words_complement", "parameters": {"word_endian": endian, "complement": "twos", "modulus": 65536}}
        out[f"sum16_{label}_ones_complement_end_around"] = {"value": (~ones_complement_add(words)) & 0xFFFF, "width_bits": 16, "family": "ones_complement_checksum", "parameters": {"word_endian": endian, "carry": "end-around", "final_complement": "ones"}}

        xor_value = 0
        for word in words:
            xor_value ^= word
        out[f"xor16_{label}_words"] = {"value": xor_value, "width_bits": 16, "family": "xor16_words", "parameters": {"word_endian": endian}}
        out[f"xor16_{label}_words_ones_complement"] = {"value": (~xor_value) & 0xFFFF, "width_bits": 16, "family": "xor16_words_complement", "parameters": {"word_endian": endian, "complement": "ones"}}
        out[f"xor16_{label}_words_twos_complement"] = {"value": (-xor_value) & 0xFFFF, "width_bits": 16, "family": "xor16_words_complement", "parameters": {"word_endian": endian, "complement": "twos"}}

    xor8 = 0
    for byte in data:
        xor8 ^= byte
    out["xor8_zero_extend"] = {"value": xor8, "width_bits": 8, "family": "xor8", "parameters": {}}
    out["xor8_ones_complement_zero_extend"] = {"value": (~xor8) & 0xFF, "width_bits": 8, "family": "xor8_complement", "parameters": {"complement": "ones"}}
    out["xor8_twos_complement_zero_extend"] = {"value": (-xor8) & 0xFF, "width_bits": 8, "family": "xor8_complement", "parameters": {"complement": "twos"}}

    for spec in CRC_SPECS:
        value = crc16(
            data,
            poly=spec["poly"],
            init=spec["init"],
            refin=spec["refin"],
            refout=spec["refout"],
            xorout=spec["xorout"],
        )
        key = "crc16_" + spec["name"].lower().replace("/", "_").replace(" ", "_").replace("(", "").replace(")", "").replace("-", "_")
        out[key] = {
            "value": value,
            "width_bits": 16,
            "family": "crc16",
            "parameters": {k: v for k, v in spec.items() if k != "name"},
            "standard_name": spec["name"],
        }
    return out


def materialize_range(image: bytes, spec: dict[str, Any]) -> bytes:
    start, end = spec["start"], spec["end"]
    if start < 0 or end > len(image) or start >= end:
        raise ValueError(f"Invalid range {spec['id']}: [{start:#x}, {end:#x})")
    included: list[bytes] = []
    cursor = start
    for skip_start, skip_end in sorted(spec["skip"]):
        if skip_start < start or skip_end > end or skip_start < cursor or skip_start >= skip_end:
            raise ValueError(f"Invalid skip range in {spec['id']}")
        included.append(image[cursor:skip_start])
        cursor = skip_end
    included.append(image[cursor:end])
    return b"".join(included)


def fmt16(value: int) -> str:
    return f"0x{value & 0xFFFF:04X}"


def validate_crc_implementations() -> dict[str, str]:
    check_data = b"123456789"
    expected = {
        "CRC-16/ARC (IBM-ARC)": 0xBB3D,
        "CRC-16/MODBUS": 0x4B37,
        "CRC-16/MAXIM-DOW": 0x44C2,
        "CRC-16/USB": 0xB4C8,
        "CRC-16/BUYPASS": 0xFEE8,
        "CRC-16/CCITT-FALSE": 0x29B1,
        "CRC-16/XMODEM": 0x31C3,
        "CRC-16/KERMIT": 0x2189,
        "CRC-16/X25 (ISO-HDLC)": 0x906E,
        "CRC-16/AUG-CCITT": 0xE5CC,
        "CRC-16/GENIBUS": 0xD64E,
        "CRC-16/DNP": 0xEA82,
        "CRC-16/T10-DIF": 0xD0DB,
        "CRC-16/DECT-X": 0x007F,
    }
    results: dict[str, str] = {}
    for spec in CRC_SPECS:
        actual = crc16(
            check_data,
            poly=spec["poly"],
            init=spec["init"],
            refin=spec["refin"],
            refout=spec["refout"],
            xorout=spec["xorout"],
        )
        if actual != expected[spec["name"]]:
            raise AssertionError(f"CRC implementation failed standard check vector for {spec['name']}: {actual:04X}")
        results[spec["name"]] = fmt16(actual)
    return results


def main() -> int:
    crc_checks = validate_crc_implementations()
    images: dict[str, bytes] = {}
    image_meta: dict[str, dict[str, Any]] = {}
    for name, path in INPUTS.items():
        data = path.read_bytes()
        if len(data) != 0x20000:
            raise ValueError(f"{name}: expected a 0x20000-byte ROM, got {len(data):#x}")
        field_bytes = data[CHECKSUM_OFFSET : CHECKSUM_OFFSET + CHECKSUM_SIZE]
        if len(field_bytes) != CHECKSUM_SIZE:
            raise ValueError(f"{name}: candidate field is outside image")
        images[name] = data
        image_meta[name] = {
            "path": str(path.relative_to(BASE)),
            "length_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "field_offset": CHECKSUM_OFFSET,
            "field_bytes_hex": field_bytes.hex(" ").upper(),
            "field_word_little_endian": int.from_bytes(field_bytes, "little"),
            "field_word_little_endian_hex": fmt16(int.from_bytes(field_bytes, "little")),
            "field_word_big_endian": int.from_bytes(field_bytes, "big"),
            "field_word_big_endian_hex": fmt16(int.from_bytes(field_bytes, "big")),
        }

    results: list[dict[str, Any]] = []
    range_meta: list[dict[str, Any]] = []
    for range_spec in RANGES:
        range_inputs: dict[str, bytes] = {}
        range_summary: dict[str, Any] = {
            "id": range_spec["id"],
            "start_inclusive": range_spec["start"],
            "end_exclusive": range_spec["end"],
            "skipped_ranges_exclusive": range_spec["skip"],
            "per_image": {},
        }
        for name, image in images.items():
            data = materialize_range(image, range_spec)
            if len(data) % 2:
                raise ValueError(f"{range_spec['id']} produces odd byte count for word algorithms")
            range_inputs[name] = data
            range_summary["per_image"][name] = {
                "included_byte_count": len(data),
                "sha256_of_concatenated_included_bytes": hashlib.sha256(data).hexdigest(),
            }
        range_meta.append(range_summary)

        computed = {name: checksum_algorithms(data) for name, data in range_inputs.items()}
        algorithm_names = list(computed[next(iter(computed))].keys())
        for algorithm_name in algorithm_names:
            per_image: dict[str, Any] = {}
            matches_le: list[str] = []
            matches_be: list[str] = []
            for name in images:
                item = computed[name][algorithm_name]
                value = item["value"]
                field_le = image_meta[name]["field_word_little_endian"]
                field_be = image_meta[name]["field_word_big_endian"]
                le_match = value == field_le
                be_match = value == field_be
                if le_match:
                    matches_le.append(name)
                if be_match:
                    matches_be.append(name)
                per_image[name] = {
                    "computed_value": value,
                    "computed_hex": (f"0x{value:02X}" if item["width_bits"] == 8 else fmt16(value)),
                    "width_bits": item["width_bits"],
                    "matches_stored_word_as_little_endian": le_match,
                    "matches_stored_word_as_big_endian": be_match,
                }
            unique_sha_le = len({image_meta[name]["sha256"] for name in matches_le})
            unique_sha_be = len({image_meta[name]["sha256"] for name in matches_be})
            record = {
                "range_id": range_spec["id"],
                "algorithm_id": algorithm_name,
                "algorithm_family": computed["own_5WP4326"][algorithm_name]["family"],
                "standard_name": computed["own_5WP4326"][algorithm_name].get("standard_name"),
                "width_bits": computed["own_5WP4326"][algorithm_name]["width_bits"],
                "parameters": computed["own_5WP4326"][algorithm_name]["parameters"],
                "per_image": per_image,
                "little_endian_field_match_count": len(matches_le),
                "little_endian_matching_images": matches_le,
                "little_endian_unique_full_image_hash_count": unique_sha_le,
                "matches_at_least_3_distinct_images_le": unique_sha_le >= 3,
                "big_endian_field_match_count": len(matches_be),
                "big_endian_matching_images": matches_be,
                "big_endian_unique_full_image_hash_count": unique_sha_be,
                "matches_at_least_3_distinct_images_be": unique_sha_be >= 3,
            }
            results.append(record)

    qualifying = [
        {
            "range_id": row["range_id"],
            "algorithm_id": row["algorithm_id"],
            "endian": endian,
            "matching_images": row[f"{endian}_endian_matching_images"],
            "unique_full_image_hash_count": row[f"{endian}_endian_unique_full_image_hash_count"],
            "parameters": row["parameters"],
        }
        for row in results
        for endian in ("little", "big")
        if row[f"matches_at_least_3_distinct_images_{'le' if endian == 'little' else 'be'}"]
    ]
    ranked = sorted(
        results,
        key=lambda row: (
            max(row["little_endian_field_match_count"], row["big_endian_field_match_count"]),
            row["little_endian_unique_full_image_hash_count"] + row["big_endian_unique_full_image_hash_count"],
        ),
        reverse=True,
    )[:20]

    output = {
        "report_type": "bounded numeric checksum hypothesis audit",
        "date": "2026-10-24",
        "candidate_field": {
            "offset": CHECKSUM_OFFSET,
            "size_bytes": CHECKSUM_SIZE,
            "little_endian_decode": "first field byte is least significant",
            "big_endian_decode": "first field byte is most significant",
        },
        "source_images": image_meta,
        "ranges": range_meta,
        "algorithm_coverage": {
            "algorithm_count": len(checksum_algorithms(b"\x00\x01\x02\x03")),
            "range_count": len(RANGES),
            "result_count": len(results),
            "sum_and_complement_variants": [
                "sum8 modulo 256, zero extended",
                "sum8 one's and two's complements, zero extended",
                "sum of bytes modulo 65536 and its one's/two's complements",
                "sum16 little-endian and big-endian words modulo 65536 and one's/two's complements",
                "16-bit one's-complement end-around-carry checksums in both word endiannesses",
            ],
            "xor_variants": ["XOR8 and its one's/two's complements", "XOR16 of LE/BE words and one's/two's complements"],
            "crc16_parameter_sets": CRC_SPECS,
            "no_odd_length_padding": True,
        },
        "crc_implementation_check_vectors_123456789": crc_checks,
        "crc_parameter_reference": {
            "name": "RevEng Catalogue of parametrised CRC algorithms, CRC-16 profiles",
            "url": "https://reveng.sourceforge.io/crc-catalogue/16.htm",
            "scope": "Profile parameters and 123456789 check values; not evidence that the ECU uses any profile.",
        },
        "results": results,
        "candidate_matches_on_at_least_3_distinct_full_image_hashes": qualifying,
        "top_numeric_hits_for_review": ranked,
        "conclusion_status": "NUMERIC_HYPOTHESES_ONLY; firmware routine and exact coverage still require code evidence",
        "limitations": [
            "A checksum that matches numeric values in these images is only a candidate; it does not prove the ECU uses it.",
            "No checksum routine was identified or executed in this task.",
            "Ranges are explicitly half-open; the whole-ROM test concatenates bytes before and after the omitted two-byte candidate field.",
            "No brute-force search over arbitrary start/end addresses, polynomial/init/xor parameters, byte transforms, or field locations was performed.",
            "The images and their local copies were read only; no physical chip or ECU hardware was accessed.",
        ],
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = OUTPUT_DIR / "checksum_hypotheses.json"
    json_path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md: list[str] = [
        "# Numeric audit of checksum candidate 0x125EA",
        "",
        "Date: 24 October 2026. This is a bounded numeric hypothesis test over four local ROM images; it does not verify ECU checksum logic.",
        "",
        "## Observed field and source images",
        "",
        "The candidate field is two bytes at file offset `0x125EA`. Its byte order is tested both ways: little-endian word and big-endian word.",
        "",
        "| Image | Bytes at 0x125EA | LE word | BE word | Length | SHA-256 |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for name, meta in image_meta.items():
        md.append(
            f"| {name} | `{meta['field_bytes_hex']}` | `{meta['field_word_little_endian_hex']}` | "
            f"`{meta['field_word_big_endian_hex']}` | {meta['length_bytes']} | `{meta['sha256']}` |"
        )
    md.extend(
        [
            "",
            "The valid archived `50.TUN` image contains bytes `4B D5`, which decode as LE `0xD54B` (not `0x054B`). The numeric audit uses the bytes present in the file.",
            "",
            "## Ranges and tested operations",
            "",
            "All ranges are `[start, end)`: start included, end excluded. The first three end at `0x125EA`, so they do not include the candidate field. The whole-ROM pass concatenates `[0,0x125EA)` and `[0x125EC,0x20000)`, omitting exactly the two field bytes.",
            "",
            "| Range | Included bytes per image |",
            "|---|---:|",
        ]
    )
    for item in range_meta:
        counts = sorted({v["included_byte_count"] for v in item["per_image"].values()})
        md.append(f"| `{item['id']}` = `[0x{item['start_inclusive']:X},0x{item['end_exclusive']:X})` | {counts[0]} |")
    md.extend(
        [
            "",
            "Tested families: sum8 modulo 256; byte and 16-bit word sums with one's/two's-complement forms; LE/BE 16-bit word sums; end-around-carry one's-complement checksums; XOR8 and LE/BE XOR16 words, including complements; and 14 named CRC-16 parameter sets. CRC code passed each published `123456789` check vector recorded in the JSON. All selected ranges have even byte counts, so no odd-byte padding was needed.",
            "",
            "CRC parameters are explicit in the JSON and follow the normal polynomial representation. For example, `CRC-16/ARC` uses poly `0x8005`, init `0x0000`, reflected input/output, xorout `0x0000`; `CRC-16/CCITT-FALSE` uses poly `0x1021`, init `0xFFFF`, no reflection, xorout `0x0000`; `CRC-16/X25` uses poly `0x1021`, init `0xFFFF`, reflected input/output, xorout `0xFFFF`.",
            "The named CRC profile parameters and `123456789` check values were cross-checked against the [RevEng CRC-16 catalogue](https://reveng.sourceforge.io/crc-catalogue/16.htm); this only validates the numeric implementations used here, not firmware usage.",
            "",
            "## Numeric outcome",
            "",
        ]
    )
    if qualifying:
        md.append(f"{len(qualifying)} range/algorithm/endian combinations matched at least three distinct full-image hashes. They remain numeric candidates only:")
        md.extend(["", "| Range | Algorithm | Field endian | Matching images | Parameters |", "|---|---|---|---|---|"])
        for row in qualifying:
            md.append(
                f"| {row['range_id']} | {row['algorithm_id']} | {row['endian']} | "
                f"{', '.join(row['matching_images'])} | `{json.dumps(row['parameters'], sort_keys=True)}` |"
            )
    else:
        md.append("**No tested algorithm/range matched the stored word on three distinct full-image hashes** in either byte order.")
    md.extend(
        [
            "",
            "Best observed numeric hit counts (included to show partial coincidences, not as validation):",
            "",
            "| Range | Algorithm | LE matches | BE matches |",
            "|---|---|---:|---:|",
        ]
    )
    for row in ranked[:12]:
        md.append(
            f"| {row['range_id']} | {row['algorithm_id']} | {row['little_endian_field_match_count']}/4 | {row['big_endian_field_match_count']}/4 |"
        )
    md.extend(
        [
            "",
            "## Limits",
            "",
            "This search only tests the listed common algorithms and exact ranges. It does not brute-force arbitrary ranges, polynomial values, initial registers, xorouts, reflection combinations, post-transforms, or checksum-field locations. A partial or even multi-image numeric match can be coincidental or arise from shared image regions. Confirmation requires a matching routine in the actual firmware and evidence for its checked bytes, field byte order, and update/validation path.",
            "",
            "The script read local files only and wrote only `checksum_hypotheses.json` and this report. No source image was modified, and no chip or ECU hardware was accessed.",
            "",
            f"Machine-readable results: `{json_path.relative_to(BASE).as_posix()}`.",
        ]
    )
    md_path = OUTPUT_DIR / "checksum_hypotheses.md"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Images: {len(images)}; ranges: {len(RANGES)}; algorithms: {output['algorithm_coverage']['algorithm_count']}")
    print(f"Qualifying numeric candidates on >=3 distinct full-image hashes: {len(qualifying)}")
    print(f"Wrote {json_path}")
    print(f"Wrote {md_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
