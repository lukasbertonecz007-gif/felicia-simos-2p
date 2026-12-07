"""Compare the downloaded 5WP4352-identifying file with known lookup objects.

The name/extension is not treated as proof of a valid tuning recommendation.
"""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"03_Analyzy/RE_2026-11-04"
AUDIT=ROOT/"03_Analyzy/RE_2026-11-05"


def write_three_way_audit(images, cell_offsets, axis_offsets, thresholds):
    standard, ac, tun = (images[name] for name in ("OK4326", "AC4329", "TUN"))
    with (AUDIT / "4326_4329_full_diff.csv").open(encoding="utf-8", newline="") as stream:
        factory_diff = {int(row["file_offset_hex"], 16): row for row in csv.DictReader(stream, delimiter=";")}
    assert factory_diff.keys() == {i for i, (x, y) in enumerate(zip(standard, ac)) if x != y}
    assert tun[:0x10000] == standard[:0x10000] == ac[:0x10000]
    assert tun[0x10060:0x1006A] == b"047906030N"
    assert standard[0x10060:0x1006A] == ac[0x10060:0x1006A] == b" " * 10
    assert standard[0x18043:0x18044] == ac[0x18043:0x18044] == b"5" and tun[0x18043:0x18044] == b"9"
    extra_identity = {*range(0x10060, 0x1006A), 0x18005, 0x18043}
    counts = Counter()
    classifications = {}
    with (AUDIT / "50TUN_three_way_diff.csv").open("w", encoding="utf-8", newline="") as stream:
        rows = csv.writer(stream, delimiter=";")
        rows.writerow(("file_offset_hex", "4326_hex", "4329_hex", "TUN_hex", "three_way_match", "classification", "object_offset_hex"))
        for addr, (x, y, z) in enumerate(zip(standard, ac, tun)):
            if x == y == z:
                continue
            match = "TUN_only" if x == y else "TUN_matches_4326" if x == z else "TUN_matches_4329" if y == z else "all_distinct"
            if addr in factory_diff:
                row = factory_diff[addr]
                category, obj = row["classification"], row["object_offset_hex"]
            elif addr in cell_offsets:
                category, obj = "lookup_cell", cell_offsets[addr]
            elif addr in axis_offsets:
                category, obj = "lookup_axis", axis_offsets[addr]
            elif addr in extra_identity:
                category, obj = "identity_text", ""
            elif f"{addr:05X}" in thresholds:
                category, obj = "scalar", f"{addr:05X}"
            else:
                raise AssertionError(f"Unclassified difference at {addr:05X}")
            counts[match] += 1
            classifications.setdefault(match, Counter())[category] += 1
            rows.writerow((f"{addr:05X}", f"{x:02X}", f"{y:02X}", f"{z:02X}", match, category, obj))
    assert counts == {"TUN_matches_4326": 63, "TUN_matches_4329": 316, "TUN_only": 104, "all_distinct": 4}
    assert classifications["TUN_only"] == {"lookup_cell": 89, "scalar": 3, "identity_text": 12}
    assert classifications["TUN_matches_4329"] == {"counted_copy_list": 298, "inactive_copy_slot": 18}
    return {"difference_union": sum(counts.values()), "match_counts": counts, "classification_by_match": classifications}


def write_fuel_cell_comparison(standard, tun):
    with (OUT / "11EAC_neutral_reference.csv").open(encoding="utf-8", newline="") as source:
        knots = list(csv.DictReader(source, delimiter=";"))
    assert len(knots) == 256
    changes = []
    with (AUDIT / "50TUN_11EAC_neutral_delta.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(("rpm", "absolute_kpa", "standard_counts", "TUN_counts", "delta_counts",
                         "relative_base_percent", "nominal_delta_ms_if_T1_4us"))
        for index, knot in enumerate(knots):
            addr = 0x11EAC + 2 * index
            x, y = (int.from_bytes(data[addr:addr + 2], "little") for data in (standard, tun))
            assert x == int(knot["raw_lookup_at_knot"]) and min(x, y) >= 288
            if x != y:
                row = {"rpm": int(knot["RPM"]), "absolute_kpa": float(knot["absolute_kPa"]),
                       "standard_counts": x, "TUN_counts": y, "delta_counts": y - x,
                       "relative_base_percent": (y - x) * 100 / x,
                       "nominal_delta_ms_if_T1_4us": (y - x) * 0.004}
                changes.append(row)
                writer.writerow((*list(row.values())[:5], f"{row['relative_base_percent']:.4f}",
                                 f"{row['nominal_delta_ms_if_T1_4us']:.3f}"))
    assert len(changes) == 36 and all(row["delta_counts"] > 0 for row in changes)
    return {"changed_cells": len(changes), "rpm_nodes": sorted({row["rpm"] for row in changes}),
            "absolute_kpa_nodes": sorted({row["absolute_kpa"] for row in changes}),
            "smallest_percent_delta": min(changes, key=lambda row: row["relative_base_percent"]),
            "largest_percent_delta": max(changes, key=lambda row: row["relative_base_percent"]),
            "largest_count_delta": max(changes, key=lambda row: row["delta_counts"])}


def main():
    catalog=json.loads((OUT/"combined_lookup_objects.json").read_text(encoding="utf-8"))
    path=ROOT/"02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/50.TUN"
    tun=path.read_bytes();digest=hashlib.sha256(tun).hexdigest()
    assert len(tun)==0x20000 and digest=="268ff44e09c289ed3a6f39ba6a553b568f96aef7ebbee24053702d86d609b762"
    assert tun[0x18000:0x18007]==b"5WP4352"
    rows=[]
    compared_offsets=set()
    cell_offsets={}
    axis_offsets={}
    for obj in catalog["objects"]:
        start=int(obj["table_offset"],16);size=obj["length_bytes"]
        raw=tun[start:start+size];width=1 if obj["value_encoding"]=="u8" else 2
        vals=[int.from_bytes(raw[i:i+width],"little") for i in range(0,size,width)]
        comparisons={}
        for name in ("OK4326","AC4329"):
            original=obj["per_image"][name]["values_raw"]
            changes=[{"index":i,"reference_raw":a,"TUN_raw":b,"delta_raw":b-a}
                     for i,(a,b) in enumerate(zip(original,vals)) if a!=b]
            source_raw=bytes.fromhex(obj["per_image"][name]["raw_hex"])
            comparisons[name]={"changed_cells":len(changes),"changed_bytes":sum(x!=y for x,y in zip(source_raw,raw)),"changes":changes}
        rows.append({"table_offset":obj["table_offset"],"dimensions":obj["dimensions"],
                     "value_encoding":obj["value_encoding"],"comparisons":comparisons})
        compared_offsets.update(range(start,start+size))
        cell_offsets.update((address, f"{start:05X}") for address in range(start, start + size))
        for axis in obj["per_image"]["OK4326"]["axes"]:
            offset=axis["offset"]
            for address in range(offset, offset + len(bytes.fromhex(axis["raw_hex"]))):
                axis_offsets[address]=f"{offset:05X}"
    totals={}
    images={"TUN":tun}
    for name in ("OK4326","AC4329"):
        p=ROOT/catalog["source_manifest"][name]["path"]
        original=p.read_bytes()
        images[name]=original
        assert hashlib.sha256(original).hexdigest().upper()==catalog["source_manifest"][name]["sha256"]
        differences=[i for i,(a,b) in enumerate(zip(original,tun)) if a!=b]
        covered=sum(i in compared_offsets for i in differences)
        totals[name]={"total_byte_differences":len(differences),"changed_bytes_in_catalog_tables":covered,
                      "other_byte_differences":len(differences)-covered,
                      "changed_table_count":sum(row["comparisons"][name]["changed_cells"]>0 for row in rows)}
    thresholds=json.loads((AUDIT/"tun_knock_paths.json").read_text(encoding="utf-8"))["scalars"]
    three_way=write_three_way_audit(images, cell_offsets, axis_offsets, thresholds)
    fuel=write_fuel_cell_comparison(images["OK4326"], tun)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    doc={"date":"2026-11-04","TUN_path":str(path.relative_to(ROOT)),"TUN_sha256":digest,
         "TUN_stored_ID":"5WP4352","catalog_object_count":len(rows),"comparisons":totals,"tables":rows,
         "three_way":three_way,"neutral_11EAC":fuel,"TUN_only_scalars":thresholds,
         "limits":["A filename 50.TUN does not establish tuning provenance or suitability for 5WP4326.",
                   "Changes are raw file differences, not measured power, AFR, emissions or durability.",
                   "Axes are not replaced or transplanted by this script; it reads the existing known object spans.",
                   "Other differences include scalar configuration, address-list metadata, CRC and ID characters."],
         "modified_bin_written":False,"hardware_access":False}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"TUN_lookup_comparison.json").write_text(json.dumps(doc,indent=2),encoding="utf-8")
    print(json.dumps(totals))
    print(json.dumps({"three_way":three_way,"neutral_11EAC":fuel}))


if __name__=="__main__":main()
