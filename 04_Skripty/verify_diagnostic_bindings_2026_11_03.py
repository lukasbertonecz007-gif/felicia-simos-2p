"""Verify selected raw diagnostic-builder instructions in all three BINs.

Interpretation uses the visually reviewed workshop manual, pages 01-20/01-21.
This checks file bytes and documents nominal units; it does not access a K-Line.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-03"
SOURCES = {
    "own4326": ROOT / "01_Originalni_dumpy/AM27C010@PLCC32(0).BIN",
    "OK4326": ROOT / "02_Stazene_podklady/OKSkodn___S.4326",
    "AC4329": next((ROOT / "01_Originalni_dumpy").glob("*5WP4329*.BIN")),
}
PROBES = [
    (0x190F0, "47F81100 EA20A694 47F81200 EA20A694", "commands 11/12 -> decimal snapshot builder 1:94A6"),
    (0x19100, "47F82800 EA204095 47F82900 EA204095", "commands 28/29 -> numbered-group handler 1:9540"),
    (0x198EA, "4965 EA20749C", "group 5 -> 1:9C74"),
    (0x198F0, "4964 EA20989C", "group 4 -> 1:9C98"),
    (0x19C74, "F3F84EE2 F7F87AE6 F3FA52E2 F7FA7BE6 F3F653E2 F7F67CE6 F3F454E2 F7F47DE6 EA00009E",
     "group 005: E24E,E252,E253,E254 -> four buffer bytes; shared finalizer"),
    (0x194A6, "E1D8 F7F877E6 E7FAF400 F7FA79E6", "snapshot length 13, title F4"),
    (0x194B4, "F3F654E2 F7F67AE6 F3F452E2 F7F47BE6 F3F253E2 F7F27CE6 F3F858E2 F7F87DE6",
     "group 000 fields 1..4: E254,E252,E253,E258"),
    (0x1951E, "F2F4E8E0 7C84 F7F882E6 F3F64EE2 F7F683E6", "group 000 fields 9/10: E0E8>>8, E24E"),
    (0x19CA8, "DA01A8B9 F7F87CE6", "group 004 field 3 calls 01:B9A8, not 00:B9A8"),
    (0x1B9A8, "F2FCE8E0 E6F41900 F6FC0EFE 5B44 F2FC0EFE 46FCFF00 9D02 F04C DB00 E7F8FF00 DB00",
     "injection readout helper divides E0E8 by 25, clamps output to FF"),
    (0x1702C, "F2F4B6F7 7C24 F7F852E2", "E252 from averaged ADC buffer F7B6 >> 2"),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    rows = []
    hashes = {}
    for name, path in SOURCES.items():
        image = path.read_bytes()
        assert len(image) == 0x20000
        hashes[name] = sha(image)
        for offset, expected, purpose in PROBES:
            raw = bytes.fromhex(expected)
            actual = image[offset:offset+len(raw)]
            if actual != raw:
                raise AssertionError(f"{name} 0x{offset:X}: actual {actual.hex()} != {raw.hex()}")
            rows.append({"source": name, "offset": f"0x{offset:05X}",
                         "length": len(raw), "raw_hex": raw.hex(" ").upper(),
                         "purpose": purpose, "matches": True})
        assert sha(path.read_bytes()) == hashes[name]
    signals = [
        {"ram": "E24E", "role": "engine speed, quantized diagnostic byte", "unit": "rpm",
         "linear_formula": "raw*32", "group005_field": 1, "group000_field": 10,
         "limit": "E002>>5 with saturation; above the saturation threshold this byte is not an exact speed."},
        {"ram": "E002", "role": "engine speed input to the lookup axes", "unit": "rpm",
         "linear_formula": "raw", "evidence": "E24E is E002>>5 in the normal range; diagnostic speed mapping and RPM divide chain."},
        {"ram": "E252", "role": "battery voltage", "unit": "V", "linear_formula": "raw*0.1",
         "group005_field": 2, "group000_field": 2,
         "manual_range": "128..144 -> 12.8..14.4 V"},
        {"ram": "E253", "role": "coolant temperature", "unit": "degC", "linear_formula": "raw*0.75-48",
         "group005_field": 3, "group000_field": 3,
         "manual_range": "170..218 -> approximately 80..115 degC", "scale_note": "Same documented raw-temperature convention as IAT; coolant endpoints in manual are rounded."},
        {"ram": "E254", "role": "intake air temperature", "unit": "degC", "linear_formula": "raw*0.75-48",
         "group005_field": 4, "group000_field": 1,
         "manual_range": "84..144 -> 15..60 degC"},
        {"ram": "E258", "role": "absolute intake manifold pressure", "unit": "kPa",
         "linear_formula": "raw*0.5", "group000_field": 4,
         "manual_range": "60..110 -> 0.030..0.055 MPa"},
        {"ram": "E0E8", "role": "injection duration diagnostic source", "unit": "internal duration count",
         "group000_field": 9, "group000_raw_formula": "raw_word>>8",
         "group004_field": 3, "group004_raw_formula": "min(255,floor(raw_word/25))",
         "manual_group000_scale_approx_ms_per_byte": 1.02,
         "nominal_inference_ms_per_internal_count": 0.004,
         "scale_status": "NOMINAL_INFERENCE, not measured CPU clock",
         "reason": "256 internal counts correspond to about 1.02 ms in the manual, consistent with 1.024 ms; T1 is configured fCPU/64, so the corresponding nominal CPU clock is 16 MHz."},
    ]
    result = {
        "schema": "simos_diagnostic_binding_evidence_v1", "date": "2026-11-03",
        "source_sha256_before_and_after": hashes, "raw_checks_passed": len(rows), "checks": rows,
        "primary_local_manual": "02_Stazene_podklady/MPI_Simos_2P.pdf",
        "manual_pdf_pages": [26, 27], "manual_printed_pages": ["01-20", "01-21"],
        "important_group000_order": "1 IAT, 2 battery, 3 coolant, 4 MAP, 5 lambda voltage, 6 additive correction, 7 lambda state, 8 throttle, 9 injection, 10 speed",
        "signals": signals,
        "main_map_axis_binding": {"table": "0x11EAC", "row_input": "E002: rpm", "column_input_normal_branch": "E258: 0.5 kPa/count", "fallback_column_input": "E01B under FD2E.11, not independently bound here", "role": "base of injection-duration calculation in common reference program", "own_table_bytes_match_reference": True},
        "other_map_axis_binding": {"table": "0x111BA", "row_input": "E002: rpm", "column_input": "E258: 0.5 kPa/count", "output_angle_scale": "UNRESOLVED"},
        "limits": ["Static code and workshop-manual correlation; no live diagnostic trace was supplied.",
                   "Manual calibration scale is distinguished from measured electrical timing.",
                   "DPP0=4 and DPP2=6 are the stated boot-context assumptions for ROM data.",
                   "All diagnostic instruction probes above are present identically in own/OK/AC; main lookup producer has FF gaps in own, studied in the complete shared reference.",
                   "Generic E7 three-byte-value parser is not substituted for the F4 format actually present here."],
        "hardware_access": False, "modified_bin_written": False,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "diagnostic_bindings.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"raw_instruction_probes": len(PROBES), "images": len(SOURCES),
                      "checks_passed": len(rows), "source_hashes_unchanged": True}))


if __name__ == "__main__":
    main()
