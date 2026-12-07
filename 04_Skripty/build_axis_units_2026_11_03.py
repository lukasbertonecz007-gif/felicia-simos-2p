"""Add evidenced axis labels without changing raw map or firmware bytes."""
from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-03"

# Table-specific input bindings: sharing an axis descriptor alone is not evidence
# that every call of that descriptor has the same physical input.
RPM = ("E002", "rpm", 1, 0, "raw")
RPM32 = ("E24E", "rpm", 32, 0, "raw*32")
MAP = ("E258 (normal branch)", "kPa absolute", 0.5, 0, "raw*0.5")
COOLANT = ("E253", "degC", 0.75, -48, "raw*0.75-48")
IAT = ("E254", "degC", 0.75, -48, "raw*0.75-48")
BATTERY = ("E252", "V", 0.1, 0, "raw*0.1")
RAW = ("E1EE", "raw intermediate", 1, 0, "raw")
DELTAT = ("E28D=abs(E253-E254)", "degC difference", 0.75, 0, "raw*0.75")
ADC8 = ("(F7AE & 0x3FF)>>2", "ADC count after >>2", 1, 0, "raw")
ADC10 = ("F7B0 & 0x3FF", "ADC count, 10 bit", 1, 0, "raw")
BINDINGS = {
    "rom_11eac_u16_16x16": [RPM, MAP],
    "rom_111ba_u8_16x16": [RPM, MAP],
    "rom_10d31_u8_len4": [RPM32],
    "rom_10d35_u8_3x8": [RPM, COOLANT],
    "rom_11570_u8_4x4": [RPM, COOLANT],
    "rom_10c50_u8_len16": [RPM],
    "timer_addend_11052": [BATTERY],
    "coefficient_1104A": [IAT],
    "coefficient_114D4": [RAW, DELTAT],
    "alternate_base_11E9C": [COOLANT],
    "sensor_transfer_10C33": [ADC8],
    "sensor_transfer_10E7C": [ADC10],
}


def main():
    catalog = json.loads((OUT / "raw_map_catalog.json").read_text(encoding="utf-8"))
    diagnostic = json.loads((OUT / "diagnostic_bindings.json").read_text(encoding="utf-8"))
    assert diagnostic["raw_checks_passed"] == 33
    result = []
    csv_rows = []
    for table in catalog["tables"]:
        key = table["id"]
        specs = BINDINGS[key]
        axes = table["per_image"]["own_5WP4326"]["axes"]
        assert len(specs) == len(axes)
        output_axes = []
        for index, (axis, spec) in enumerate(zip(axes, specs), 1):
            signal, unit, scale, offset, formula = spec
            nodes = axis["values_raw"]
            converted = [round(value * scale + offset, 8) for value in nodes]
            row = {"axis_number": index, "descriptor_offset": axis["count_address_hex"],
                   "source_ram_or_expression": signal, "unit": unit, "formula": formula,
                   "raw_nodes": nodes, "display_nodes": converted,
                   "basis": "Raw callsite input plus diagnostic/manual unit binding; ADC/raw rows remain raw."}
            if key == "rom_11eac_u16_16x16" and index == 2:
                row["condition"] = "E258 branch when FD2E.11=0. Other branch uses E01B; E01B is not independently diagnosed here."
            output_axes.append(row)
            csv_rows.append({"table": table["table_offset_hex"], "axis": index,
                             "descriptor": axis["count_address_hex"], "input": signal,
                             "unit": unit, "formula": formula,
                             "raw_nodes": ",".join(map(str, nodes)),
                             "display_nodes": ",".join(map(str, converted))})
        result.append({"id": key, "table_offset": table["table_offset_hex"],
                       "dimensions": table["dimensions"], "value_encoding": table["value_encoding"],
                       "axes": output_axes,
                       "output_unit": "raw; not assigned an absolute time or angle by this axis overlay",
                       "raw_catalog_reference": "raw_map_catalog.json"})
    assert len(result) == 12 and len(csv_rows) == 17
    (OUT / "axis_units.json").write_text(json.dumps({
        "date": "2026-11-03", "scope": "Axis-display definitions from static code and workshop manual",
        "primary_evidence": ["diagnostic_value_chain.md", "diagnostic_bindings.json", "rpm_chain.md", "aux_corrections.md"],
        "table_count": len(result), "axis_count": len(csv_rows), "tables": result,
        "limits": ["An axis physical label does not prove the output role of every table.",
                   "Raw catalog retains its original conservative output-unit labels.",
                   "Temperature and voltage scaling comes from documented decimal-group ranges; no live calibration measurement was performed.",
                   "Standard own lookup code has FF gaps; complete common-reference flow is explicitly distinguished."]
    }, indent=2), encoding="utf-8")
    with (OUT / "axis_units.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)
    print(json.dumps({"tables": len(result), "axes": len(csv_rows), "firmware_writes": False}))


if __name__ == "__main__":
    main()
