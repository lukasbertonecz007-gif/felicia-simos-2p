"""Read-only extraction of six temperature-indexed idle-target word tables."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-04"


def main():
    manifest = json.loads((OUT / "discrete_phase_trim.json").read_text(encoding="utf-8"))["image_manifest"]
    images = {name: (ROOT / info["path"]).read_bytes() for name,info in manifest.items()}
    ref = images["OK4326"]
    axis = ref[0x10673:0x1067A]
    voltage_axis = ref[0x1071C:0x10723]
    assert axis == bytes.fromhex("06 18 2C 40 5B 75 AB")
    assert voltage_axis == bytes.fromhex("06 6C 6F 74 76 7C 81")
    # Entry sets the same coolant axis in both variant branches.
    probes = {
        0x156FC: "9A0C47F0 E6FC7306 C2FD53E2 DA0164C2",
        0x1575C: "E6FC241E DA01C4C3 F6F4D2E0 E6FC361B DA01C4C3 F6F4D8E0 E6FC301E DA01C4C3 F6F4DAE0 E6FC2A1B DA01C4C3 F6F4DCE0",
        0x1578E: "E6FC7306 C2FD53E2 DA0164C2",
        0x157D2: "E6FCE01D DA01C4C3 F6F4D2E0 F68ED8E0 E6FCEC1D DA01C4C3 F6F4DAE0 F68EDCE0",
        0xA064: "F2F418FD 66F45000",
        0xA082: "F2F4D2E0 F6F4E0E0",
        0xA08C: "F2F4D8E0 F6F4E0E0",
        0xA096: "F2F4DAE0 F6F4E0E0",
        0xA0A0: "F2F4DCE0 F6F4E0E0",
        0xA0C6: "F2F4E0E0 5C24 F6F4E0E0",
        0xA11E: "F2F4DEE0 7C24 F6F4D0E0",
        0x19BFA: "F2F4D0E0 7C54 F7F87BE6",
        0x5DDE: "F3F84C00 F7F8BDE2 F3FA4D00 F7FABEE2",
        0x5E24: "C2F4BEE2 6841 3D04 E00C DA003260 0D03 E01C DA003260",
        0x6032: "F04C 4980 3D06 E7F8FE00 65F8BEE2 FE0C DB00 E118 75F8BEE2 FF0C EF14 6F0F DB00",
        0xA128: "E6FC1C07 C2FD52E2 DA01BAC4 E6FC181E DA013EC5",
        0xA158: "F3F853E2 43F87C01 9D0A",
    }
    checks = []
    tables = []
    specs = [
        (0x11DE0, "FD18.15=0", "E0D2", "FD18 & 0x50 == 0"),
        (0x11DEC, "FD18.15=0", "E0DA", "FD18 & 0x50 == 0x10"),
        (0x11E24, "FD18.15=1", "E0D2", "FD18 & 0x50 == 0"),
        (0x11B36, "FD18.15=1", "E0D8", "FD18 & 0x50 == 0x40"),
        (0x11E30, "FD18.15=1", "E0DA", "FD18 & 0x50 == 0x10"),
        (0x11B2A, "FD18.15=1", "E0DC", "FD18 & 0x50 == 0x50"),
    ]
    for name,image in images.items():
        assert len(image)==0x20000 and hashlib.sha256(image).hexdigest().upper()==manifest[name]["sha256"]
        assert image[0x10673:0x1067A]==axis
        assert image[0x1071C:0x10723]==voltage_axis
        assert image[0x1004D] == 0x80 and image[0x1017C] == 0
        for pc,h in probes.items():
            raw=bytes.fromhex(h)
            assert image[pc:pc+len(raw)]==raw, (name,hex(pc))
            checks.append({"image":name,"offset":f"0x{pc:05X}","raw_hex":raw.hex().upper(),"matches":True})
    for offset,variant,destination,selection in specs:
        per_image={}
        for name,image in images.items():
            raw=image[offset:offset+12]
            vals=[int.from_bytes(raw[i:i+2],"little") for i in range(0,12,2)]
            assert all(0<=x<=8160 for x in vals)
            per_image[name]={"raw_hex":raw.hex().upper(),"sha256":hashlib.sha256(raw).hexdigest().upper(),
                             "values_raw":vals,"axis_raw_hex":axis.hex().upper()}
        assert len({x["raw_hex"] for x in per_image.values()})==1
        tables.append({"table_offset":offset,"table_offset_hex":f"0x{offset:05X}",
                       "value_encoding":"u16le","dimensions":[6],"cell_count":6,
                       "lookup_mode":"interpolating","axis_offset":0x10673,"axis_count":6,
                       "axis_nodes_raw":list(axis[1:]),"axis_display_degC":[x*.75-48 for x in axis[1:]],
                       "axis_input":"E253 coolant-temperature byte","destination":destination,
                       "variant_condition":variant,"selection_condition":selection,
                       "output_unit":"intended idle target RPM before later ramp/limits/modifiers",
                       "per_image":per_image})
    minimum_per_image={}
    for name,image in images.items():
        raw=image[0x11E18:0x11E24]
        minimum_per_image[name]={"raw_hex":raw.hex().upper(),"sha256":hashlib.sha256(raw).hexdigest().upper(),
                                 "values_raw":[int.from_bytes(raw[i:i+2],"little") for i in range(0,12,2)],
                                 "axis_raw_hex":voltage_axis.hex().upper()}
    assert len({x["raw_hex"] for x in minimum_per_image.values()})==1
    tables.append({"table_offset":0x11E18,"table_offset_hex":"0x11E18","value_encoding":"u16le",
                   "dimensions":[6],"cell_count":6,"lookup_mode":"discrete","axis_offset":0x1071C,"axis_count":6,
                   "axis_nodes_raw":list(voltage_axis[1:]),"axis_display_V":[round(x*.1,1) for x in voltage_axis[1:]],
                   "axis_input":"E252 battery-voltage byte","destination":"R9, conditional lower bound for E0D0",
                   "variant_condition":"both paths reach this lookup","selection_condition":"E253 < ROM[1017C] required before writing E0D0",
                   "output_unit":"intended minimum idle RPM; E0D0 assignment disabled by stock temperature threshold zero",
                   "per_image":minimum_per_image})
    # CMPB is unsigned. With a zero threshold, no u8 coolant value passes '<'.
    assert all(not (coolant < 0) for coolant in range(256))
    for name,info in manifest.items():
        assert hashlib.sha256((ROOT/info["path"]).read_bytes()).hexdigest().upper()==info["sha256"]
    doc={"date":"2026-11-04","source_manifest":manifest,"tables":tables,
         "raw_checks_passed":len(checks),"checks":checks,
         "target_chain":"table -> E0D2/D8/DA/DC -> E0E0 -> Q2 ramp E0DE -> E0D0 -> group008 field2 (E0D0>>5)",
         "axis_inheritance":"The first six tables use E253 axis10673 with C264; intermediate value helpers preserve its index/weights. The seventh uses its own voltage axis1071C and discrete helper family.",
         "configuration_default":{"ROM_file_1004D":"0x80 in all three images", "loader":"5DE6 -> E2BE; 5E24 tests bit0 and calls 00:6032 with 0/1", "helper_6032":"zero clears E2BE.0 and FD18.15; nonzero sets both", "default_selected_variant_bit":0, "scope":"When this configuration loader executes with normal DPP0=4; later runtime/diagnostic changes are not excluded."},
         "minimum_voltage_guard":{"ROM_file_1017C":0,"comparison":"unsigned E253 < threshold", "all_256_u8_values_skip_assignment":True, "limit":"Only this writer's E0D0 lower-bound use is shown inactive; table lookup/scratch side effects or other consumers are not globally excluded."},
         "air_conditioning_bit":"FD18.4 is group019 field3 A/C status; FD18.5 is compressor status but is not part of this selector mask.",
         "unknown_bits":["FD18.6: selector's second state bit, physical meaning not assigned", "FD18.15: variant-branch selector, meaning not assigned"],
         "limits":["Normal DPP0=4 mapping is assumed for calibration pointers.",
                   "Tables are base targets. Ramp, low-voltage minimum, other flags and minimum/floor logic can change the final E0D0.",
                   "Do not select a table for a vehicle just from the AC/non-AC name; active variant and state bits matter.",
                   "No modification or running-engine validation was performed."],
         "hardware_access":False,"modified_bin_written":False}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"idle_targets.json").write_text(json.dumps(doc,indent=2),encoding="utf-8")
    print(json.dumps({"tables":len(tables),"cells":sum(x['cell_count'] for x in tables),"raw_checks":len(checks),"all_sources_unchanged":True}))


if __name__=="__main__":
    main()
