"""Audit two voltage-indexed u16 tables feeding the phase-output pulse width."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-04"


def main():
    manifest = json.loads((OUT / "discrete_phase_trim.json").read_text(encoding="utf-8"))["image_manifest"]
    images = {name: (ROOT / info["path"]).read_bytes() for name, info in manifest.items()}
    ref = images["OK4326"]
    code = ref[0x7C54:0x7CDE]
    probes = {
        0x7C54: "E6FCEC05 C2FD52E2 DA0164C2 E6FC5210 DA01A8C3",
        0x7C84: "E6FC981D DA01C4C3",
        0x7C9A: "F6F458F7",
        0x7CA0: "E6FC881D DA01C4C3",
        0x7CB6: "F6F458F7",
    }
    axis = ref[0x105EC:0x105F5]
    assert axis == bytes.fromhex("08 31 3F 4D 5C 6B 7A 8A 99")
    callers = (ROOT / "03_Analyzy/RE_2026-11-03/ghidra_aux_probe/helper_callers.tsv").read_text(encoding="utf-8")
    assert "007c88\tunconditional_call\tcalls 0x01c3c4" in callers.lower()
    assert "007ca4\tunconditional_call\tcalls 0x01c3c4" in callers.lower()
    records = []
    for offset, meaning in [(0x11D88, "ordinary branch"), (0x11D98, "low-speed/low-coolant branch")]:
        per_image = {}
        for name, image in images.items():
            assert len(image) == 0x20000
            assert hashlib.sha256(image).hexdigest().upper() == manifest[name]["sha256"]
            assert image[0x101B4] == 41 and image[0x10143] == 77
            assert image[0x7C54:0x7CDE] == code and image[0x105EC:0x105F5] == axis
            for pc, expected in probes.items():
                raw = bytes.fromhex(expected)
                assert image[pc:pc+len(raw)] == raw
            raw = image[offset:offset+16]
            values = [int.from_bytes(raw[i:i+2], "little") for i in range(0,16,2)]
            per_image[name] = {"raw_hex": raw.hex().upper(), "sha256": hashlib.sha256(raw).hexdigest().upper(),
                               "values_raw": values, "axis_raw_hex": axis.hex().upper()}
        assert len({v["raw_hex"] for v in per_image.values()}) == 1
        records.append({"table_offset": offset, "table_offset_hex": f"0x{offset:05X}",
                        "dimensions": [8], "value_encoding": "u16le", "cell_count": 8,
                        "lookup_mode": "interpolating", "axis_offset": 0x105EC,
                        "axis_count": 8, "axis_nodes_raw": list(axis[1:]),
                        "axis_input": "E252, documented battery-voltage byte",
                        "axis_display_V": [round(x*0.1,1) for x in axis[1:]],
                        "branch": meaning, "destination": "F758 after signed F696<<4 correction",
                        "physical_output_unit": "UNPROVEN; internal pulse-width count", "per_image": per_image})
    for name, info in manifest.items():
        assert hashlib.sha256((ROOT/info["path"]).read_bytes()).hexdigest().upper() == info["sha256"]
    result = {"date": "2026-11-04", "source_manifest": manifest, "tables": records,
              "shared_code_window": "0x7C54..0x7CDD", "shared_code_sha256": hashlib.sha256(code).hexdigest().upper(),
              "axis_inheritance_evidence": "7C54 sets voltage axis through C264. C3A8 reads but does not overwrite its index/weights. The 7C70..7CA4 selection branches contain no new axis-helper call or index write before C3C4.",
              "branch_condition": "11D98 selected when E24E<ROM[101B4]=41 and E253<ROM[10143]=77; otherwise 11D88. Diagnostic display conventions imply about 1312 RPM and 9.75 degC thresholds.",
              "downstream": "F758 is used by the CC5 phase/pulse state calculation, with derived F75A/F75C limits. Intended coil-dwell interpretation is plausible, but physical load and ms scale are not asserted by this table audit.",
              "ghidra_evidence": "../RE_2026-11-03/ghidra_aux_probe/helper_callers.tsv confirms calls 7C88 and 7CA4 to C3C4",
              "modified_bin_written": False, "hardware_access": False}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT / "voltage_pulse_tables.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({"tables":len(records), "cells":16, "all_sources_match":True, "source_hashes_unchanged":True}))


if __name__ == "__main__":
    main()
