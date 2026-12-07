"""Check CRC implementation and coverage using in-memory changes only.

No altered BIN is saved. No hardware or programmer is accessed.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path


SCRIPT = Path(__file__).with_name("verify_c166_crc_2026_10_24.py")
spec = importlib.util.spec_from_file_location("simos_crc", SCRIPT)
assert spec and spec.loader
crc_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crc_module)


def independent_crc(image: bytes) -> int:
    """Equivalent byte-XOR-first form, independent of bit-by-bit data shifting."""
    state = int.from_bytes(image[0x10044:0x10046], "little")
    for byte in image[0x10000:0x125EA]:
        state ^= byte
        for _ in range(8):
            state = (state >> 1) ^ (0xA001 if state & 1 else 0)
    return state & 0xFFFF


def main() -> None:
    rows = []
    source_hashes = {}
    for name, relative in crc_module.INPUTS.items():
        path = crc_module.ROOT / relative
        original = path.read_bytes()
        source_hashes[name] = hashlib.sha256(original).hexdigest()
        assert len(original) == 0x20000
        baseline = independent_crc(original)
        assert baseline == int.from_bytes(original[0x125EA:0x125EC], "little")
        cases = (
            ("original", None, True, True),
            ("flip_main_table_bit", 0x11EAC, False, False),
            ("flip_outside_coverage_4110", 0x04110, True, True),
            ("flip_stored_checkword_bit", 0x125EA, True, False),
        )
        for label, offset, expected_unchanged, expected_match in cases:
            image = bytearray(original)
            if offset is not None:
                image[offset] ^= 1
            state = independent_crc(image)
            seed = int.from_bytes(image[0x10044:0x10046], "little")
            helper_state = crc_module.compute_range_crc(image, seed)
            stored = int.from_bytes(image[0x125EA:0x125EC], "little")
            assert state == helper_state, (name, label, "implementation disagreement")
            assert (state == baseline) == expected_unchanged, (name, label, "scope mismatch")
            assert (state == stored) == expected_match, (name, label, "comparison mismatch")
            rows.append({
                "image": name, "case": label,
                "in_memory_flip_offset": None if offset is None else f"0x{offset:05X}",
                "computed_crc": f"0x{state:04X}", "stored_word": f"0x{stored:04X}",
                "computed_crc_unchanged": state == baseline,
                "matches_stored_word": state == stored,
                "both_implementations_agree": True,
                "expectations_pass": True,
            })
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source_hashes[name]
    print(json.dumps({
        "schema": "simos_crc_scope_checks_v1", "date": "2026-10-24",
        "case_count": len(rows), "all_pass": True,
        "changed_images_saved": False, "hardware_access": False,
        "source_sha256_before_and_after": source_hashes,
        "cases": rows,
        "limit": "Checks CRC arithmetic and selected coverage boundaries; does not prove ECU runtime activation or map engineering units.",
    }, indent=2))


if __name__ == "__main__":
    main()
