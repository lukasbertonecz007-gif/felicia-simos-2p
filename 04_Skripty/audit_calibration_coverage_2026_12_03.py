"""List uncovered calibration bytes and screen for unbound lookup operands."""
import csv
import json
from pathlib import Path

from inventory_calibration_2026_12_03 import CATALOG, DATA_END, FIRST_MAP, OUTPUT, load_inputs


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    images, source_hash = load_inputs(catalog)
    audit = json.loads((OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))
    assert audit["sha256"] == source_hash
    used = set()
    for row in audit["inventory"]:
        if row.get("byte_span_exclusive"):
            used.update(range(int(row["offset"], 16), int(row["byte_span_exclusive"], 16)))
        for axis in row.get("axis_readback", []):
            first = int(axis["offset"], 16)
            size = len(bytes.fromhex(axis["raw_by_image"]["OK4326"]))
            used.update(range(first, first + size))

    gaps = []
    cursor = FIRST_MAP
    while cursor < DATA_END:
        if cursor in used:
            cursor += 1
            continue
        start = cursor
        while cursor < DATA_END and cursor not in used:
            cursor += 1
        slices = {name: data[start:cursor] for name, data in images.items()}
        gaps.append({
            "start": f"{start:05X}", "end_exclusive": f"{cursor:05X}", "bytes": cursor - start,
            "all_zero": all(not any(value) for value in slices.values()),
            "same_in_four": len(set(slices.values())) == 1,
            "OK4326_hex": slices["OK4326"].hex(" ").upper(),
        })

    with (OUTPUT / "nepokryte_useky_kalibrace.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(gaps[0]), delimiter=";")
        writer.writeheader()
        writer.writerows(gaps)

    sites = audit["sites"]
    unbound = [site["call"] for site in sites if not (site["pointer_screen"] or site.get("strict_context_pointer"))]
    print(json.dumps({
        "first": f"{FIRST_MAP:05X}", "end_exclusive": f"{DATA_END:05X}",
        "value_calls": sum(site["type"] == "value" for site in sites),
        "axis_calls": sum(site["type"] == "axis" for site in sites),
        "sites_without_recovered_pointer": unbound,
        "covered_table_or_axis_bytes_in_range": sum(FIRST_MAP <= address < DATA_END for address in used),
        "uncovered_bytes": sum(item["bytes"] for item in gaps),
        "uncovered_nonzero_spans": sum(not item["all_zero"] for item in gaps),
        "uncovered_same_in_four": all(item["same_in_four"] for item in gaps),
    }))


if __name__ == "__main__":
    main()
