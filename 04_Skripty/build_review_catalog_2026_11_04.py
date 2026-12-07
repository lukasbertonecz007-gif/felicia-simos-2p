"""Combine 12 previously audited objects and the neutral step correction.

Rechecks all table bytes in all images. No firmware is written.
"""
from pathlib import Path
import csv
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "03_Analyzy/RE_2026-11-03"
OUT = ROOT / "03_Analyzy/RE_2026-11-04"


def main():
    catalog = json.loads((OLD / "raw_map_catalog.json").read_text(encoding="utf-8"))
    trim = json.loads((OUT / "discrete_phase_trim.json").read_text(encoding="utf-8"))
    with (OLD / "simplemaps_summary.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=";")
        fields = reader.fieldnames
        rows = list(reader)
    assert len(rows) == 12
    paths = {name: ROOT / entry["path"] for name, entry in trim["image_manifest"].items()}
    images = {name: path.read_bytes() for name, path in paths.items()}
    for name, image in images.items():
        assert len(image) == 0x20000
        assert hashlib.sha256(image).hexdigest().upper() == trim["image_manifest"][name]["sha256"]
    checked = 0
    intervals = []
    for table in catalog["tables"]:
        start, size = table["table_offset"], table["table_length_bytes"]
        intervals.append((start, start+size))
        for name, image in images.items():
            expected = table["per_image"][name]["table_raw_hex"]
            assert image[start:start+size] == bytes.fromhex(expected)
            checked += 1
    raw = images["own_5WP4326"][0x113BA:0x113C2]
    assert raw == bytes([128])*8
    assert all(image[0x113BA:0x113C2] == raw for image in images.values())
    assert not any(a < 0x113C2 and 0x113BA < b for a, b in intervals)
    digest = hashlib.sha256(raw).hexdigest().upper()
    row = {name: "" for name in fields}
    row.update({"table_id": "rom_113ba_discrete_u8_len8", "provenance_set": "discrete_phase_trim_2026-11-04",
                "offset": "0x113BA", "end_exclusive": "0x113C2", "bytes": 8,
                "value_type": "u8", "dimensions": "8", "cells": 8, "axis_count": 1,
                "raw_unit": "offset-binary correction count; 128 neutral",
                "semantic_status": "DISCRETE_NEUTRAL_CORRECTION_VERIFIED; DEGREES_UNRESOLVED",
                "own_sha256": digest, "OK4326_sha256": digest, "AC4329_sha256": digest,
                "changed_cells_own_vs_OK": 0, "changed_cells_own_vs_AC": 0, "changed_cells_OK_vs_AC": 0,
                "axes_equal_all_images": True, "raw_readback_verified_all_images": True,
                "source_role_context_not_unit": "E24E-indexed lower-bin lookup, no interpolation; raw128 -> signed trim0 before E2C5"})
    rows.append(row)
    assert len(rows) == 13 and sum(int(x["cells"]) for x in rows) == 700
    assert sum(int(x["bytes"]) for x in rows) == 964
    for name, path in paths.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest().upper() == trim["image_manifest"][name]["sha256"]
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "review_catalog_13.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter=";")
        writer.writeheader()
        writer.writerows(rows)
    summary = {"date": "2026-11-04", "structures": len(rows), "cells": 700,
               "table_bytes": 964, "image_table_readbacks": checked+3,
               "no_new_overlap": True, "source_hashes_unchanged": True,
               "source_catalogs": ["../RE_2026-11-03/raw_map_catalog.json", "discrete_phase_trim.json"],
               "scope": "Review index of 13 explicitly analysed objects; not a complete tuning definition or firmware image."}
    (OUT / "review_catalog_13.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
