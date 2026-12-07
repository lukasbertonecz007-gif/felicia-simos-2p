"""Read back four code-proven lookup objects implicated in the 4326/4329 diff."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-05"

COMMON_CODE = {
    0x444E: "9A095B10E6FC7C0BF2FDF4E0DA01B4C2E6FCE408C2FD53E2DA0154C3E6FC9824DA012CC4F6F4F8E0",
    0x44B0: "F2FCF8E0C2FD86E2C2F485E20BD4F2FD0EFEDA01BCC0F094F0C9C2FD9CF65C8DDA01DEC0F0C4E6FD0008DA016ABFF094F2FCF0E0F0D9E6FE0008DA0160C1F6F4E6E0F2F5F4E046F5FFFFEA201A460851",
    0x7504: "F68EF4E0",
    0x7AA4: "F68EF4E0",
    0x8F1E: "9A0C0FF0E6FC440AF2FD02E0DA01B4C2E6FC6A0EDA01A8C3C0845C84F6F4A2E00D0EE6FC440AF2FD02E0DA01B4C2E6FC640EDA01A8C3C0845C84F6F4A2E0",
    0x8F90: "F0C6F2FDA2E0DA016ABFF064",
    0x155BC: "E6FC7E06C2FD53E2DA0164C2E6FC550DDA01A8C3F7F88BF6C08442F41CFFFD14E6F4E070E6F57200C2F28BF65C52F032BCF3F0A2F0B3DA01D6BDB840C4500200F6F548F794004AF7",
    0x7A06: "8A090210EA00FA7AF3F84EE243F88BF6EA80FA7A",
    0xD28: "F2F3C0F7F2F4C2F70E3542F448F78D06ED0342F34AF78D021F350D022F35AF34",
    0x1C42C: "C2FA70F6C2F16FF61BA1C2F16EF602F10EFE0011001CA8418A060430D4210200DA0198C48A061020F0A4C2F270F600220012A8418A060430D4210200DA0198C4F024F04ADA0176C4DB00",
    0x1C160: "1BCD7BEE5D03F2F41EFF0D02F2F40EFEDB00",
}
REFERENCE_CODE = {0x4500: "F6F5F4E0EA001A46"}

# Table offset, value width, axes in ROM order, meaning, engineering unit.
DEFINITIONS = (
    (0x10D55, 1, ((0x1067E, 1, 4, "E253"),), "Coolant-indexed speed threshold F68B",
     "RPM = raw*32 in E24E domain"),
    (0x10E64, 1, ((0x10A44, 2, 6, "E002"),), "E0A2 throttle request component when FD18.15=0",
     "Internal request component = raw*256"),
    (0x10E6A, 1, ((0x10A44, 2, 6, "E002"),), "E0A2 throttle request component when FD18.15=1",
     "Internal request component = raw*256"),
    (0x12498, 2, ((0x10B7C, 2, 10, "E0F4"), (0x108E4, 1, 10, "E253")),
     "Counter/coolant fuel factor E0F8 in FD12.1=1 branch",
     "Unsigned factor term before subsequent multipliers and additive bias"),
)


def words(raw, width):
    return [int.from_bytes(raw[i:i + width], "little") for i in range(0, len(raw), width)]


def main():
    manifest = json.loads((OUT / "aux_throttle_tables.json").read_text(encoding="utf-8"))["image_manifest"]
    images = {name: (ROOT / item["path"]).read_bytes() for name, item in manifest.items()}
    for name, data in images.items():
        assert len(data) == 131072
        assert hashlib.sha256(data).hexdigest().upper() == manifest[name]["sha256"]
        anchors = COMMON_CODE if name == "own_5WP4326" else {**COMMON_CODE, **REFERENCE_CODE}
        for start, raw in anchors.items():
            expected = bytes.fromhex(raw)
            assert data[start:start + len(expected)] == expected, (name, hex(start))
    assert images["own_5WP4326"][0x4500:0x4508] == b"\xFF" * 8

    tables = []
    for start, width, axes, role, unit in DEFINITIONS:
        cells = 1
        for _, _, count, _ in axes:
            cells *= count
        table = {"table_offset": start, "table_offset_hex": f"0x{start:05X}", "cell_count": cells,
                 "dimensions": [axis[2] for axis in axes], "value_encoding": "u8" if width == 1 else "u16le",
                 "lookup_mode": "interpolating", "role": role, "output_unit": unit, "per_image": {}}
        for name, data in images.items():
            raw = data[start:start + width * cells]
            axis_data = []
            for address, size, count, source in axes:
                axis_raw = data[address:address + size * (1 + count)]
                header, *nodes = words(axis_raw, size)
                assert header == count and len(nodes) == count and nodes == sorted(set(nodes))
                axis_data.append({"offset": address, "encoding": "u8" if size == 1 else "u16le", "count": count,
                                  "nodes_raw": nodes, "raw_hex": axis_raw.hex().upper(), "source": source})
            table["per_image"][name] = {"axes": axis_data, "raw_hex": raw.hex().upper(), "values_raw": words(raw, width)}
        tables.append(table)

    expected_cells = {
        0x10D55: ([22, 22, 22, 22], [22, 22, 22, 17]),
        0x10E64: ([49, 49, 64, 96, 171, 199], [49, 49, 54, 89, 171, 199]),
        0x10E6A: ([12, 27, 45, 76, 133, 153], [12, 27, 45, 76, 133, 153]),
    }
    for table in tables[:3]:
        own, ac = (table["per_image"][name]["values_raw"] for name in ("own_5WP4326", "AC4329"))
        assert (own, ac) == expected_cells[table["table_offset"]]
    fuel = tables[3]["per_image"]
    own, ac = (fuel[name]["values_raw"] for name in ("own_5WP4326", "AC4329"))
    assert own[:96] == ac[:96]
    assert own[96:] == [1898, 1187, 186, 186] and ac[96:] == [1536, 778, 102, 102]
    assert fuel["own_5WP4326"]["axes"][0]["nodes_raw"] == [0, 1, 2, 3, 4, 5, 7, 9, 11, 13]
    assert fuel["AC4329"]["axes"][0]["nodes_raw"] == [0, 1, 2, 3, 4, 5, 7, 9, 11, 20]
    assert fuel["AC4329"]["axes"][1]["nodes_raw"] == [21, 32, 37, 43, 51, 64, 91, 137, 177, 211]
    assert all(t["per_image"]["own_5WP4326"] == t["per_image"]["OK4326"] for t in tables)
    result = {"image_manifest": manifest, "tables": tables, "common_raw_anchors": len(COMMON_CODE),
              "reference_only_raw_anchors": len(REFERENCE_CODE),
              "reference_only_boundary": "E0F4 increment store 4500 is in an FF hole in own 4326.",
              "fuel_layout": "C42C address = 12498 + 2*(E0F4_axis_index*10 + E253_axis_index)."}
    (OUT / "ac_lookup_paths.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{len(tables)} tables, {sum(t['cell_count'] for t in tables)} cells; raw anchors verified")


if __name__ == "__main__":
    main()
