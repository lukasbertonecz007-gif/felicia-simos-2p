"""Reproduce the Felicia calibration inventory without writing to ROM images."""
import csv
import hashlib
import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from catalog_lookup_calls_2026_10_22 import parse_disassembly
from extract_straight_line_structures_2026_11_04 import AXIS_HELPERS, VALUE_HELPERS, scan_image
from verify_ac_residual_2026_11_05 import TUN_PATH, TUN_SHA256

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "03_Analyzy"
OUTPUT = ANALYSIS / "RE_2026-12-03"
CATALOG = ANALYSIS / "RE_2026-11-04/combined_lookup_objects.json"
DISASSEMBLY = ANALYSIS / "RE_2026-10-22/disassembly/OK4326.disassembly.txt"
PRIOR_CALLS = (
    ANALYSIS / "RE_2026-10-22/catalog/lookup_call_candidates.csv",
    ANALYSIS / "RE_2026-11-04/discrete_catalog/lookup_call_candidates.csv",
)
FIRST_MAP = 0x10C28
DATA_END = 0x125EA
REVIEW = OUTPUT / "inventar_posouzeni.json"
REVIEW_ANCHORS = {
    0x43A8: "9A1B0750 E6FC9015 DA01A8C3 F7F885E2 0D02 F78F85E2",
    0x43BE: "E6FC9C1E DA01C4C3 F0C4 C2FD85E2 C2F49CF6 0BD4 F2FD0EFE DA01DEC0 F6F4E6E0",
    0x444E: "9A095B10",
    0x4476: "E6FC3708 C2FD4EE2 DA0164C2 E6FC0213 DA01A8C3 F7F886E2",
    0x448E: "9A1B0D50 E6FC6106 C2FD53E2 DA0164C2 E6FC9015 DA01A8C3 F7F885E2 0D02 F78F85E2",
    0x44B0: "F2FCF8E0 C2FD86E2 C2F485E2 0BD4 F2FD0EFE DA01BCC0 F094 F0C9 C2FD9CF6 5C8D DA01DEC0 F0C4 E6FD0008 DA016ABF F094 F2FCF0E0 F0D9 E6FE0008 DA0160C1 F6F4E6E0",
    0x91C2: "E6FCEF08 C2FD72E2 DA0164C2 E6FCF408 C2FD54E2 DA0154C3 E6FC9815 DA01DEC3 C089 5C89 8A0C08A0 F6F980E0",
    0x15660: "E6FC7E06 C2FD53E2 DA0164C2 E6FC750D DA01A8C3 F7F8C7E2 E6FC710D DA01A8C3 F7F8CDE2",
    0x1C0BC: "F04C 1B4D F2F40EFE F2F40CFE DB00",
}


def fmt(offset):
    return f"{offset:05X}"


def load_inputs(catalog):
    images, hashes = {}, {}
    for name, info in catalog["source_manifest"].items():
        blob = (ROOT / info["path"]).read_bytes()
        digest = hashlib.sha256(blob).hexdigest().upper()
        if digest != info["sha256"] or len(blob) != 0x20000:
            raise ValueError(f"{name}: ROM identity differs from catalog")
        images[name] = blob
        hashes[name] = digest
    tun = TUN_PATH.read_bytes()
    if len(tun) != 0x20000 or hashlib.sha256(tun).hexdigest() != TUN_SHA256:
        raise ValueError("50.TUN: archive image identity differs from evidence")
    images["TUN_5WP4352"] = tun
    hashes["TUN_5WP4352"] = TUN_SHA256.upper()
    return images, hashes


def scan_perl(reference, instructions):
    """Adapt Perl's decoded ranges to the existing strict straight-line reader."""
    end = 0
    with tempfile.TemporaryDirectory(prefix="felicia-lookup-") as directory:
        listing = Path(directory) / "reference.tsv"
        with listing.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t")
            writer.writerow(("offset", "hex", "decode", "refs"))
            for item in instructions:
                start, raw = item["offset"], item["raw"]
                if start < end or reference[start:start + len(raw)] != raw:
                    raise ValueError(f"Perl listing disagrees with ROM at {start:05X}")
                if start > end:
                    writer.writerow((fmt(end), reference[end:start].hex(), ".byte", ""))
                decode = " ".join(item["decoded"].lower().split())
                if len(raw) == 4 and raw[0] == 0xDA:
                    target = (raw[1] << 16) | int.from_bytes(raw[2:], "little")
                    decode = f"calls 0x{target:06x}"
                if 0x10000 <= start < DATA_END:
                    decode = ".byte"
                writer.writerow((fmt(start), raw.hex(), decode, ""))
                end = start + len(raw)
            if end < len(reference):
                writer.writerow((fmt(end), reference[end:].hex(), ".byte", ""))
        observations, _ = scan_image("OK4326", reference, listing)
    return observations


def engine_lookup_sites(reference, instructions):
    ghidra = ANALYSIS / "RE_2026-10-22/ghidra_final/OK4326/listing.tsv"
    with ghidra.open(encoding="utf-8", newline="") as stream:
        by_offset = {int(row["offset"], 16): row["hex"].lower() for row in csv.DictReader(stream, delimiter="\t")
                     if row["decode"].lower().startswith("calls ")}
    decoded_perl = {row["offset"] for row in instructions if row["mnemonic"] == "CALLS"}
    pointers = {}
    for path in PRIOR_CALLS:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["dump"] == "OK4326" and row["physical_if_DPP0_4conditional"]:
                    pointers[int(row["call_offset"], 16)] = int(row["physical_if_DPP0_4conditional"], 16)

    sites = {}
    helpers = VALUE_HELPERS | AXIS_HELPERS
    for offset in range(0, len(reference) - 3, 2):
        if 0x10000 <= offset < DATA_END:
            continue
        raw = reference[offset:offset + 4]
        if raw[:2] != b"\xDA\x01":
            continue
        helper = 0x10000 + int.from_bytes(raw[2:], "little")
        if helper not in helpers:
            continue
        family, argument, encoding = helpers[helper]
        sites[offset] = {
            "call": fmt(offset), "opcode": raw.hex().upper(), "helper": fmt(helper),
            "type": "value" if helper in VALUE_HELPERS else "axis", "family": family,
            "argument": argument, "encoding": encoding,
            "perl_instruction": offset in decoded_perl, "ghidra_instruction": by_offset.get(offset) == raw.hex(),
            "pointer_screen": fmt(pointers[offset]) if offset in pointers else "",
        }
    return sites


def original_objects(catalog, images):
    inventory = {}
    for obj in catalog["objects"]:
        address = obj["table_offset"][2:].upper()
        start, stop = int(address, 16), int(obj["end_exclusive"], 16)
        for variant, data in obj["per_image"].items():
            blob = images[variant]
            assert blob[start:stop] == bytes.fromhex(data["raw_hex"])
            for axis in data["axes"]:
                raw = bytes.fromhex(axis["raw_hex"])
                assert blob[axis["offset"]:axis["offset"] + len(raw)] == raw
        inventory[address] = {
            "offset": address, "status": "částečně podloženo", "structure": "katalog doložený kódem",
            "dimensions": "×".join(map(str, obj["dimensions"])),
            "encoding": obj["value_encoding"], "lookup_mode": obj["lookup_mode"],
            "axes": ", ".join(fmt(axis["offset"]) for axis in obj["per_image"]["OK4326"]["axes"]),
            "role": obj["physical_meaning"], "unit_and_formula": obj["output_engineering_unit"],
            "selection_and_corrections": obj.get("selection_conditions", {}),
            "evidence": [item["source"] for item in obj["evidence"]],
            "diff_cells_4326_4329": obj["changed_cells_own_vs_AC"],
            "missing": "Zkontrolovat význam vstupů, spotřebitele a podmínky v dokumentaci pro tuto položku.",
        }
    return inventory


def new_candidates(inventory, sites, observations, images):
    contexts = defaultdict(list)
    for obs in observations:
        address = obs["table_offset_if_DPP0_4"]
        if FIRST_MAP <= address < DATA_END:
            key = fmt(address)
            start, stop = obs["code_context_start"], obs["code_context_end_exclusive"]
            matching_code = [name for name, blob in images.items() if blob[start:stop] == images["OK4326"][start:stop]]
            obs["matching_code"] = matching_code
            contexts[key].append(obs)
            sites[obs["call_offset"]]["strict_context_pointer"] = key
            sites[obs["call_offset"]]["context_matches"] = matching_code

    by_address = defaultdict(list)
    for site in sites.values():
        pointer = site.get("strict_context_pointer") or site["pointer_screen"]
        if site["type"] == "value" and pointer and FIRST_MAP <= int(pointer, 16) < DATA_END:
            by_address[pointer].append(site["call"])

    for address, calls in sorted(by_address.items()):
        if address in inventory:
            continue
        row = inventory[address] = {
            "offset": address, "status": "kandidát k prověření", "structure": "pravděpodobný operand R12",
            "dimensions": "", "encoding": "", "lookup_mode": "", "axes": "", "role": "",
            "unit_and_formula": "", "selection_and_corrections": "", "evidence": [],
            "diff_cells_4326_4329": "", "missing": "Doložit kontext, rozměry, osy a spotřebitele.",
        }
        cases = contexts.get(address, [])
        signatures = {(tuple(case["dimensions"]), case["value_encoding"], case["family"],
                       tuple(fmt(axis["physical_file_offset_if_DPP0_4"]) for axis in case["axes"].values()))
                      for case in cases}
        if len(signatures) == 1:
            dimensions, encoding, family, axes = signatures.pop()
            row.update(status="částečně podloženo", structure="kontext přímého lookupu v lineárním výpisu",
                       dimensions="×".join(map(str, dimensions)), encoding=encoding,
                       lookup_mode=family, axes=", ".join(axes),
                       missing="Ověřit dosažitelnost a důsledně doložit spotřebitele, převod a podmínky větve.")
        elif len(signatures) > 1:
            row["missing"] = "Doložit, zda různé kontexty tvoří pohledy na stejná data."
        row["evidence"] = [f"lookup calls {', '.join(calls)}"]
    return by_address, contexts


def cross_read_parameters(row, images):
    if not row["dimensions"]:
        return
    size = 1 if row["encoding"] == "u8" else 2
    for dimension in row["dimensions"].split("×"):
        size *= int(dimension)
    start = int(row["offset"], 16)
    result = {}
    for name, data in images.items():
        raw = data[start:start + size]
        result[name] = {
            "value_sha256": hashlib.sha256(raw).hexdigest(),
            "value_hex": raw.hex().upper(),
        }
    row["byte_span_exclusive"] = fmt(start + size)
    row["readback_four_images"] = result
    row["matches_OK4326_data"] = [name for name, entry in result.items()
                                  if entry["value_sha256"] == result["OK4326"]["value_sha256"]]


def cross_read_axes(row, catalog_object, cases, images):
    if catalog_object:
        axes = catalog_object["per_image"]["OK4326"]["axes"]
        refs = [(axis["offset"], len(bytes.fromhex(axis["raw_hex"])), axis["encoding"], axis["nodes_raw"])
                for axis in axes]
    elif cases:
        refs = [(axis["physical_file_offset_if_DPP0_4"], len(bytes.fromhex(axis["raw_hex"])),
                 axis["node_encoding"], axis["nodes_raw"]) for axis in cases[0]["axes"].values()]
    elif row.get("axis_widths"):
        refs = []
        reference = images["OK4326"]
        for field, width in zip(row["axes"].split(", "), row["axis_widths"], strict=True):
            start = int(field, 16)
            count = int.from_bytes(reference[start:start + width], "little")
            size = width * (count + 1)
            nodes = [int.from_bytes(reference[i:i + width], "little")
                     for i in range(start + width, start + size, width)]
            refs.append((start, size, "u8" if width == 1 else "u16le", nodes))
    else:
        return
    row["axis_readback"] = [
        {"offset": fmt(start), "format": encoding, "reference_nodes": nodes,
         "raw_by_image": {name: blob[start:start + size].hex().upper() for name, blob in images.items()}}
        for start, size, encoding, nodes in refs
    ]
    dimensions = [int(value) for value in row["dimensions"].split("×")]
    if dimensions != [len(axis["reference_nodes"]) for axis in row["axis_readback"]]:
        raise ValueError(f"{row['offset']}: table shape disagrees with axis counts")


def write_csv(path, rows):
    fields = list(dict.fromkeys(field for row in rows for field in row))
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter=";")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
                             for key, value in row.items()})


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    images, hashes = load_inputs(catalog)
    for offset, raw in REVIEW_ANCHORS.items():
        expected = bytes.fromhex(raw)
        assert all(blob[offset:offset + len(expected)] == expected for blob in images.values()), fmt(offset)
    instructions = parse_disassembly(DISASSEMBLY)
    perl_index = {item["offset"]: index for index, item in enumerate(instructions)}
    reference = images["OK4326"]
    sites = engine_lookup_sites(reference, instructions)
    observations = scan_perl(reference, instructions)
    inventory = original_objects(catalog, images)
    by_address, contexts = new_candidates(inventory, sites, observations, images)
    by_offset = {obj["table_offset"][2:].upper(): obj for obj in catalog["objects"]}
    review = json.loads(REVIEW.read_text(encoding="utf-8")) if REVIEW.is_file() else {}
    if set(review).difference(inventory):
        raise ValueError("A reviewed address is missing from the reproducible inventory")
    for address, row in inventory.items():
        row["calls"] = ", ".join(by_address.get(address, []))
        observed_calls = [
            {"call": call, "following_instructions": [
                f"{item['offset']:05X} {item['raw_hex']} {item['decoded']}"
                for item in instructions[perl_index[int(call, 16)] + 1:perl_index[int(call, 16)] + 5]
            ]}
            for call in by_address.get(address, []) if int(call, 16) in perl_index
        ]
        if observed_calls:
            row["first_consumer_instructions"] = observed_calls
            if not row["role"] or row["role"].startswith("Not assigned automatically"):
                row["role"] = "První instrukce po lookupu: " + observed_calls[0]["following_instructions"][0]
        if address in review:
            evidence = row["evidence"]
            row.update(review[address])
            row["evidence"] = list(dict.fromkeys(evidence + row["evidence"]))
        if row["dimensions"]:
            cross_read_parameters(row, images)
            cross_read_axes(row, by_offset.get(address), contexts.get(address), images)
        else:
            start = int(address, 16)
            row["pointer_probe_only"] = {
                name: blob[start:min(DATA_END, start + 8)].hex().upper()
                for name, blob in images.items()
            }
        if row["status"] == "plně ověřeno":
            assert row["dimensions"] and row["axis_readback"] and row["axis_units"]
            assert row["unit_and_formula"] != "UNPROVEN" and row["selection_and_corrections"]
    rows = [inventory[key] for key in sorted(inventory)]
    spans = [(int(row["offset"], 16), int(row["byte_span_exclusive"], 16))
             for row in rows if "byte_span_exclusive" in row]
    if any(left[1] > right[0] for left, right in zip(spans, spans[1:])):
        raise ValueError("Two table extents overlap; review the structural classification")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUTPUT / "inventar_kalibraci.csv", [
        {key: value for key, value in row.items()
         if key not in {"readback_four_images", "axis_readback", "pointer_probe_only"}}
        for row in rows
    ])
    write_csv(OUTPUT / "volani_lookup.csv", list(sites.values()))
    report = {
        "sha256": hashes, "existing_objects_read_back": len(catalog["objects"]),
        "inventory_candidates_by_address": len(inventory),
        "counts": Counter(row["status"] for row in rows),
        "read_back_values_in_four_images": sum("readback_four_images" in row for row in rows),
        "code_spans_verified_in_all_four": {fmt(offset): raw for offset, raw in REVIEW_ANCHORS.items()},
        "direct_value_opcode_hits": sum(site["type"] == "value" for site in sites.values()),
        "direct_value_calls_recognized_by_decoder": sum(
            site["type"] == "value" and (site["perl_instruction"] or site["ghidra_instruction"])
            for site in sites.values()
        ),
        "sites": list(sites.values()), "strict_call_contexts": dict(contexts), "inventory": rows,
    }
    (OUTPUT / "inventar_kalibraci.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items()
                      if key not in {"sites", "strict_call_contexts", "inventory"}}, ensure_ascii=True))


if __name__ == "__main__":
    main()
