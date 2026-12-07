#!/usr/bin/env python3
"""Read-only byte audit for the 10D35 -> E09A/E094 path.

This checks the three existing ROM images and the existing OK4326 listing files.
It never writes to a BIN, EEPROM, ECU, Ghidra database, or project file.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
IMAGES = {
    "own_5wp4326": ROOT / "AM27C010@PLCC32(nový)(bez klimatizace).BIN",
    "OK4326": ROOT / "02_Stazene_podklady" / "OKSkodn___S.4326",
    "AC4329": ROOT / "01_Originalni_dumpy" / (
        "AM27C010@PLCC32(1.3MPI 50kw)(klimatizace)(5WP4329 06)"
        "(047 906 030 N)(Benzin SIMONS2.3D.BIN"
    ),
}

EXPECTED_TABLES = {
    "own_5wp4326": bytes.fromhex(
        "FF FF FF C0 C0 A0 B3 C0 "
        "FF FF FF C0 C0 6D 7A 80 "
        "FF FF FF 6D 61 51 4D 4D"
    ),
    "OK4326": bytes.fromhex(
        "FF FF FF C0 C0 A0 B3 C0 "
        "FF FF FF C0 C0 6D 7A 80 "
        "FF FF FF 6D 61 51 4D 4D"
    ),
    "AC4329": bytes.fromhex(
        "FF FF FF FF FF FF E0 C0 "
        "FF FF FF ED DA C0 8D 80 "
        "FF FF FF A0 73 5A 4D 4D"
    ),
}

EXPECTED = {
    "length": 0x20000,
    "table_offset": 0x10D35,
    "table_size": 24,
    "pointer_03ce_offset_under_dpp0_4": 0x103CE,
    "pointer_03ce_word": 0x11EC,
    "callsite_93da": bytes.fromhex("F2 FC CE 03"),
    "ranges": {
        "09_chain": (0x90F0, 0x965A),
        "09e4_producer": (0x9E4E, 0x9EB0),
        "e044_driver": (0xD102, 0xD354),
    },
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    blobs: dict[str, bytes] = {}
    result: dict[str, object] = {
        "schema": "idle_gain_10D35_e09a_chain_audit_v1",
        "read_only": True,
        "checks": {},
        "images": {},
    }
    checks: dict[str, object] = result["checks"]  # type: ignore[assignment]
    image_results: dict[str, object] = result["images"]  # type: ignore[assignment]

    for name, path in IMAGES.items():
        data = path.read_bytes()
        blobs[name] = data
        table = data[EXPECTED["table_offset"] : EXPECTED["table_offset"] + EXPECTED["table_size"]]
        ptr = EXPECTED["pointer_03ce_offset_under_dpp0_4"]
        word = int.from_bytes(data[ptr : ptr + 2], "little")
        image_results[name] = {
            "path": str(path),
            "length": len(data),
            "sha256": sha256(data),
            "table_10d35_hex": table.hex(" ").upper(),
            "table_matches_expected": table == EXPECTED_TABLES[name],
            "word_at_103ce_hex": f"0x{word:04X}",
            "word_at_103ce_decimal": word,
            "callsite_93da_hex": data[0x93DA:0x93DE].hex(" ").upper(),
        }

    checks["all_images_128k"] = all(len(b) == EXPECTED["length"] for b in blobs.values())
    checks["10d35_values_match_report"] = all(
        blobs[name][0x10D35 : 0x10D35 + 24] == EXPECTED_TABLES[name]
        for name in blobs
    )
    checks["rom_word_03ce_is_11ec_under_dpp0_4"] = all(
        int.from_bytes(b[0x103CE:0x103D0], "little") == EXPECTED["pointer_03ce_word"]
        for b in blobs.values()
    )
    checks["93da_uses_f2fc_memory_form"] = all(
        b[0x93DA:0x93DE] == EXPECTED["callsite_93da"] for b in blobs.values()
    )

    range_hashes: dict[str, dict[str, str]] = {}
    for range_name, (start, end) in EXPECTED["ranges"].items():
        range_hashes[range_name] = {
            name: sha256(data[start:end]) for name, data in blobs.items()
        }
        checks[f"{range_name}_identical_across_images"] = (
            len(set(range_hashes[range_name].values())) == 1
        )
    result["code_range_sha256"] = range_hashes

    raw_listing = ROOT / "03_Analyzy" / "RE_2026-10-22" / "disassembly" / "OK4326.disassembly.txt"
    ghidra_listing = ROOT / "03_Analyzy" / "RE_2026-10-22" / "ghidra_final" / "OK4326" / "listing.tsv"
    probe_listing = ROOT / "03_Analyzy" / "RE_2026-11-05" / "throttle_probe" / "targeted_listing.tsv"
    raw_text = raw_listing.read_text(encoding="utf-8", errors="replace")
    ghidra_text = ghidra_listing.read_text(encoding="utf-8", errors="replace")
    probe_text = probe_listing.read_text(encoding="utf-8", errors="replace")
    checks["raw_listing_has_10d35_lookup_and_e09a_input"] = all(
        token in raw_text
        for token in (
            "00009408  E6FC350D",
            "00009414  F2FC9AE0",
            "0000941C  F6F49CE0",
            "00009450  F2FC9CE0",
            "00009518  F2FD94E0",
            "00009528  F6F428E0",
        )
    )
    checks["ghidra_listing_has_arithmetic_helper_anchors"] = all(
        token in ghidra_text
        for token in (
            "01BEEC\tF0EC\tmov r14,r12",
            "01BF46\t00CD\tadd r12,r13",
            "01BF6A\t00CD\tadd r12,r13",
            "01C0BC\tF04C\tmov r4,r12",
        )
    )
    checks["probe_has_e028_zero_gate_into_e0bc_then_e0a8_writer"] = all(
        token in probe_text
        for token in (
            "009E0C\t42F8BCE0\tcmp r8,0xe0bc",
            "009E12\tF2F428E0\tmov r4,0xe028",
            "009E18\tF6F8BCE0\tmov 0xe0bc,r8",
            "009E4E\tF2FCBCE0\tmov r12,0xe0bc",
            "009E70\tF6F4A8E0\tmov 0xe0a8,r4",
            "009E7C\tF6F4A8E0\tmov 0xe0a8,r4",
        )
    )
    checks["probe_has_e028_to_e024_to_e044_anchors"] = all(
        token in probe_text
        for token in (
            "009528\tF6F428E0\tmov 0xe028,r4",
            "0095CA\tF2FD24E0\tmov r13,0xe024",
            "00D1D6\tC2F99C01\tmovbz r9,0x19c",
            "00D1E6\t42F424E0\tcmp r4,0xe024",
            "00D1F8\tF6F444E0\tmov 0xe044,r4",
        )
    )

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if all(bool(value) for value in checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
