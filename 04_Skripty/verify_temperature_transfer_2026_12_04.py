"""Verify the documented temperature lookups and their reachable validation bounds."""
import bisect
import hashlib
import json

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT as INVENTORY, load_inputs

OUTPUT = INVENTORY.parent / "RE_2026-12-04"
CODE = (
    (0x1534A, 0x15428, "dd311e4a63e582af05756449c92d7f8576a9fbc7d29fd90dc364565800ed1a21"),
    (0x1542A, 0x154EA, "82f7483899f8c19c63f305da16cc76d254e9851afe9828f1650c69d1c1dc5eb5"),
    (0x1551C, 0x15580, "9f4083f49bb05c1f756f98ca338aec3792fbea2cfe151cd30a241fbbc54b3d3c"),
)
CONSTANTS = {
    0x100F7: "90401BF50D", 0x100FD: "14", 0x1010B: "BF",
    0x1010E: "0DF55B0D", 0x10135: "00",
}


def interpolate(x, nodes, values):
    if x <= nodes[0]:
        return values[0]
    if x >= nodes[-1]:
        return values[-1]
    index = bisect.bisect_right(nodes, x) - 1
    change = values[index + 1] - values[index]
    amount = abs(change) * (x - nodes[index]) // (nodes[index + 1] - nodes[index])
    return values[index] + (-amount if change < 0 else amount)


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images["OK4326"]
    catalog = json.loads((INVENTORY / "inventar_kalibraci.json").read_text(encoding="utf-8"))
    tables = {row["offset"]: row for row in catalog["inventory"]}
    summaries = {}
    for offset in ("10C33", "10E7C", "11AD0"):
        row = tables[offset]
        start, stop = int(offset, 16), int(row["byte_span_exclusive"], 16)
        raw = reference[start:stop]
        axis = row["axis_readback"][0]
        axis_start = int(axis["offset"], 16)
        axis_raw = bytes.fromhex(axis["raw_by_image"]["OK4326"])
        assert all(blob[start:stop] == raw and blob[axis_start:axis_start + len(axis_raw)] == axis_raw
                   for blob in images.values())
        summaries[offset] = {"nodes": axis["reference_nodes"], "values_raw": list(raw)}
    for blob in images.values():
        for start, stop, digest in CODE:
            assert hashlib.sha256(blob[start:stop]).hexdigest() == digest
        for address, encoded in CONSTANTS.items():
            contents = bytes.fromhex(encoded)
            assert blob[address:address + len(contents)] == contents
        assert blob[0x1C476:0x1C496] == bytes.fromhex(
            "F2 F5 6A F6 F2 FB 6C F6 20 24 9D 06 81 20 1B 25 7B BB 22 F4 0E FE DB 00 1B 25 7B BB 02 F4 0E FE"
        )
        assert blob[0x17FF2:0x18000] == bytes.fromhex("F0 4C 00 4D 9A F4 02 80 C2 F4 1E FF DB 00")
    iat = summaries["10C33"]
    coolant = summaries["10E7C"]
    iat_results = [interpolate(x >> 2, iat["nodes"], iat["values_raw"]) for x in range(1024)]
    coolant_results = [interpolate(x, coolant["nodes"], coolant["values_raw"]) for x in range(1024)]
    assert (min(iat_results), max(iat_results)) == (11, 237)
    assert not any(raw > 245 for raw in iat_results)
    assert [i for i, raw in enumerate(coolant_results) if raw > 245] == list(range(30))
    assert coolant_results[26:31] == [251, 250, 248, 247, 245]
    OUTPUT.mkdir(exist_ok=True)
    report = {"source_sha256": source_hashes, "code_checked": CODE, "constants": CONSTANTS, "tables": summaries,
              "modeled_samples": 2048, "iat_max_raw": 237, "coolant_upper_guard_ADC_inputs": [0, 29],
              "coolant_ADC_30_raw": 245}
    (OUTPUT / "teplotni_prevod_raw.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("modeled_samples", "iat_max_raw",
                                                  "coolant_upper_guard_ADC_inputs", "coolant_ADC_30_raw")}))


if __name__ == "__main__":
    main()
