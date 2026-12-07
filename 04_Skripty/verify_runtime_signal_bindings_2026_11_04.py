"""Verify diagnostic knock-correction and A/C state bindings, read-only."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-04"
PATHS = {
    "own4326": ROOT / "01_Originalni_dumpy/AM27C010@PLCC32(0).BIN",
    "OK4326": ROOT / "02_Stazene_podklady/OKSkodn___S.4326",
    "AC4329": next((ROOT / "01_Originalni_dumpy").glob("*5WP4329*.BIN")),
}
PROBES = [
    (0x19896, "47F61000 EA209C9A 47F60F00 EA20C09A", "group 016/015 dispatch"),
    (0x19AAC, "F3F6A3F6 F7F67CE6 F3F4A4F6 F7F47DE6", "group 016 fields 3/4 from F6A3/F6A4"),
    (0x19AD0, "F3F6A2F6 F7F67CE6 F3F4A5F6 F7F47DE6", "group 015 fields 3/4 from F6A2/F6A5"),
    (0x16CE8, "F3F2E9E2 F7F2A2F6 F3F8EAE2 F7F8A3F6 F3F8EBE2 F7F8A4F6 F3F8ECE2 F7F8A5F6",
     "snapshot copies E2E9..E2EC to F6A2..F6A5"),
    (0xA326, "E7FA8000 E4ACE9E2", "per-slot initializer writes offset-binary neutral byte 80"),
    (0xACF6, "F3F8C5E2 C08C F3FAE9E2 07FA8000 D0AD DA0126BF C08C F4800100 D08D DA0126BF B180 F7F872F8 F7F8A6F6",
     "first per-slot phase sum includes E2C5 and centered E2E9 then local correction"),
    (0x1987E, "47F61300 EA20EE99", "group 019 dispatch"),
    (0x19A06, "9A0C0440 E118 F7F87CE6 0D02 F78E7CE6 9A0C0550 E118 F7F87DE6 EA00009E F78E7DE6",
     "FD18.4 and FD18.5 map to group 019 fields 3/4 as boolean bytes"),
]


def main():
    checks = []
    inputs = {}
    for name, path in PATHS.items():
        image = path.read_bytes()
        assert len(image) == 0x20000
        before = hashlib.sha256(image).hexdigest()
        for address, expected, role in PROBES:
            raw = bytes.fromhex(expected)
            assert image[address:address+len(raw)] == raw, (name, hex(address))
            checks.append({"source": name, "offset": f"0x{address:05X}",
                           "raw_hex": raw.hex(" ").upper(), "role": role, "matches": True})
        assert hashlib.sha256(path.read_bytes()).hexdigest() == before
        inputs[name] = before
    result = {
        "date": "2026-11-04", "input_sha256_before_and_after": inputs,
        "checks_passed": len(checks), "checks": checks,
        "manual_source": "02_Stazene_podklady/MPI_Simos_2P.pdf, PDF page 29, printed page 01-23",
        "knock_related_corrections": {
            "working_bytes": ["E2E9", "E2EA", "E2EB", "E2EC"],
            "snapshot_bytes": ["F6A2", "F6A3", "F6A4", "F6A5"],
            "group_015_fields_3_4": ["F6A2", "F6A5"],
            "group_016_fields_3_4": ["F6A3", "F6A4"],
            "manual_meaning": "Ignition-angle reduction by knock control, with paired-cylinder ambiguity stated in the manual.",
            "offset_binary_neutral": 128,
            "software_signed_correction": "s8((raw+128)&255) == raw-128",
            "degree_per_count": "UNRESOLVED",
            "relation_to_111BA": "The map-derived E2C5 and these diagnosed ignition-retard corrections meet in the per-slot phase calculation. This identifies an ignition-related correction path; it does not establish absolute BTDC or physical wiring.",
            "condition": "Static path includes the snapshot routine 01:6CA8; runtime invocation was not observed.",
        },
        "air_conditioning_state_bits": {
            "FD18.4": "Group 019 field 3: air-conditioning state, 0 off / 1 on",
            "FD18.5": "Group 019 field 4: A/C compressor state, 0 off / 1 on",
            "bit_address_derivation": "bitoff 0C -> FD00+2*0C = FD18; source bits are 4 and 5",
            "limits": "Diagnostic software meanings; physical ECU input/output pin connections are not inferred.",
        },
        "hardware_access": False, "modified_bin_written": False,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "runtime_signal_bindings.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"checks_passed": len(checks), "images": len(PATHS),
                      "input_hashes_unchanged": True}))


if __name__ == "__main__":
    main()
