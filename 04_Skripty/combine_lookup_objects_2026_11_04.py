"""Merge supported lookup views, deduplicating repeated callsite evidence.

Preserves per-image bytes and unknown physical meanings. Writes no firmware.
"""
from pathlib import Path
import csv
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-04"
OLD = ROOT / "03_Analyzy/RE_2026-11-03"


def sha(data):
    return hashlib.sha256(data).hexdigest().upper()


def main():
    core = json.loads((OLD / "raw_map_catalog.json").read_text(encoding="utf-8"))
    extra = json.loads((OUT / "discrete_phase_trim.json").read_text(encoding="utf-8"))
    scan = json.loads((OUT / "straight_line_structures.json").read_text(encoding="utf-8"))
    pulse = json.loads((OUT / "voltage_pulse_tables.json").read_text(encoding="utf-8"))
    idle = json.loads((OUT / "idle_targets.json").read_text(encoding="utf-8"))
    limiter = json.loads((OUT / "limiter_unit_checks.json").read_text(encoding="utf-8"))
    timing = json.loads((OUT / "injection_timer_domain.json").read_text(encoding="utf-8"))
    fuel = json.loads((OUT / "fuel_factor_paths.json").read_text(encoding="utf-8"))
    timers = json.loads((OUT / "software_timers.json").read_text(encoding="utf-8"))
    throttle = json.loads((ROOT / "03_Analyzy/RE_2026-11-05/throttle_controller.json").read_text(encoding="utf-8"))
    phase_pulse = json.loads((ROOT / "03_Analyzy/RE_2026-11-05/phase_pulse_domain.json").read_text(encoding="utf-8"))
    auxiliary = json.loads((ROOT / "03_Analyzy/RE_2026-11-05/aux_throttle_tables.json").read_text(encoding="utf-8"))
    ac_lookup = json.loads((ROOT / "03_Analyzy/RE_2026-11-05/ac_lookup_paths.json").read_text(encoding="utf-8"))
    tun_knock = json.loads((ROOT / "03_Analyzy/RE_2026-11-05/tun_knock_paths.json").read_text(encoding="utf-8"))
    paths = {name: ROOT / info["path"] for name, info in extra["image_manifest"].items()}
    images = {name: path.read_bytes() for name, path in paths.items()}
    for name, image in images.items():
        assert len(image) == 0x20000
        assert sha(image) == extra["image_manifest"][name]["sha256"]
    objects = {}
    readbacks = 0

    def add(start, encoding, dimensions, family, axes_by_image, raw_by_image, evidence):
        nonlocal readbacks
        width = 1 if encoding == "u8" else 2
        cells = 1
        for d in dimensions:
            cells *= d
        size = cells * width
        signatures = []
        data = {}
        for name, image in images.items():
            raw = bytes.fromhex(raw_by_image[name])
            assert len(raw) == size and image[start:start+size] == raw
            readbacks += 1
            axes = [dict(a, raw_hex=bytes.fromhex(a["raw_hex"]).hex().upper())
                    for a in axes_by_image[name]]
            assert len(axes) == len(dimensions)
            signature = []
            for axis, count in zip(axes, dimensions):
                p = axis["offset"]
                a = bytes.fromhex(axis["raw_hex"])
                assert image[p:p+len(a)] == a
                assert axis["count"] == count and len(axis["nodes_raw"]) == count
                axis_width = 1 if axis["encoding"] == "u8" else 2
                assert len(a) == (count + 1) * axis_width
                decoded = [int.from_bytes(a[i:i+axis_width], "little")
                           for i in range(0, len(a), axis_width)]
                assert decoded[0] == count and decoded[1:] == axis["nodes_raw"]
                signature.append((p, axis["encoding"], count))
            signatures.append(tuple(signature))
            values = [int.from_bytes(raw[i:i+width], "little") for i in range(0, size, width)]
            data[name] = {"raw_hex": raw.hex().upper(), "sha256": sha(raw),
                          "values_raw": values, "axes": axes}
        assert all(x == signatures[0] for x in signatures)
        key = (start, encoding, tuple(dimensions), family, signatures[0])
        if key in objects:
            assert objects[key]["per_image"] == data
            objects[key]["evidence"].append(evidence)
            return
        objects[key] = {"table_offset": f"0x{start:05X}", "end_exclusive": f"0x{start+size:05X}",
                        "length_bytes": size, "value_encoding": encoding,
                        "dimensions": dimensions, "cell_count": cells, "lookup_mode": family,
                        "per_image": data, "evidence": [evidence],
                        "physical_meaning": "Not assigned automatically; see linked manual/code reports.",
                        "output_engineering_unit": "UNPROVEN", "address_context": "Conditional on normal DPP0=4"}

    def axis_from_core(a):
        return {"offset": a["count_address"], "encoding": a["node_encoding"],
                "count": a["count"], "nodes_raw": a["values_raw"], "raw_hex": a["raw_hex"]}

    for t in core["tables"]:
        add(t["table_offset"], t["value_encoding"], t["dimensions"], "interpolating",
            {name: [axis_from_core(a) for a in t["per_image"][name]["axes"]] for name in images},
            {name: t["per_image"][name]["table_raw_hex"] for name in images},
            {"source": "../RE_2026-11-03/raw_map_catalog.json", "id": t["id"], "kind": "individually analysed"})

    axes = {}
    for name, image in images.items():
        raw = image[0x1086C:0x10875]
        assert raw == bytes.fromhex("08 00 03 06 10 1B 5E 7D FA")
        axes[name] = [{"offset": 0x1086C, "encoding": "u8", "count": 8,
                       "nodes_raw": list(raw[1:]), "raw_hex": raw.hex().upper()}]
    add(0x113BA, "u8", [8], "discrete", axes,
        {name: image[0x113BA:0x113C2].hex() for name, image in images.items()},
        {"source": "discrete_phase_trim.json", "kind": "neutral discrete correction; 128 -> signed zero"})

    for t in pulse["tables"]:
        axis_data = {name: [{"offset": t["axis_offset"], "encoding": "u8", "count": 8,
                             "nodes_raw": t["axis_nodes_raw"],
                             "raw_hex": t["per_image"][name]["axis_raw_hex"]}] for name in images}
        add(t["table_offset"], "u16le", [8], "interpolating", axis_data,
            {name: t["per_image"][name]["raw_hex"] for name in images},
            {"source": "voltage_pulse_tables.json", "kind": "shared voltage axis inherited across explicitly traced selection branches"})

    for t in idle["tables"]:
        axis_data = {name: [{"offset": t["axis_offset"], "encoding": "u8", "count": 6,
                             "nodes_raw": t["axis_nodes_raw"],
                             "raw_hex": t["per_image"][name]["axis_raw_hex"]}] for name in images}
        add(t["table_offset"], "u16le", [6], t["lookup_mode"], axis_data,
            {name: t["per_image"][name]["raw_hex"] for name in images},
            {"source": "idle_targets.json", "kind": "idle target/floor code path to E0D0, group008 requested-RPM field"})

    for t in limiter["tables"]:
        axis_data = {name: [{"offset": t["axis_offset"], "encoding": "u8", "count": t["axis_count"],
                             "nodes_raw": t["axis_nodes_raw"],
                             "raw_hex": t["per_image"][name]["axis_raw_hex"]}] for name in images}
        add(t["table_offset"], "u8", t["dimensions"], t["lookup_mode"], axis_data,
            {name: t["per_image"][name]["raw_hex"] for name in images},
            {"source": "limiter_unit_checks.json", "kind": "initial RPM threshold selected by traced state flags"})

    for t in fuel["tables"]:
        add(t["table_offset"], "u8", t["dimensions"], "interpolating",
            {name: t["per_image"][name]["axes"] for name in images},
            {name: t["per_image"][name]["raw_hex"] for name in images},
            {"source": "fuel_factor_paths.json", "kind": t["producer_context"]})

    for t in timers["tables"]:
        add(t["table_offset"], "u8", t["dimensions"], t["lookup_mode"],
            {name: t["per_image"][name]["axes"] for name in images},
            {name: t["per_image"][name]["raw_hex"] for name in images},
            {"source": "software_timers.json", "kind": "Discrete RPM-selected throttle qualification threshold"})

    for t in throttle["tables"]:
        add(t["table_offset"], t["value_encoding"], t["dimensions"], "interpolating",
            {name: t["per_image"][name]["axes"] for name in images},
            {name: t["per_image"][name]["raw_hex"] for name in images},
            {"source": "../RE_2026-11-05/throttle_controller.json", "kind": "Explicit PI/PWM controller callsites and ISA register audit"})

    for collection, source, kind in (
        (phase_pulse['tables'], '../RE_2026-11-05/phase_pulse_domain.json', 'Pulse preparation through CC4/CC5 T1 compare paths'),
        (auxiliary['tables'], '../RE_2026-11-05/aux_throttle_tables.json', 'Explicit temperature-variant and RPM/altitude component callsites'),
        (ac_lookup['tables'], '../RE_2026-11-05/ac_lookup_paths.json', 'Fuel counter/coolant factor, RPM threshold and throttle request'),
        (tun_knock['tables'], '../RE_2026-11-05/tun_knock_paths.json', 'Explicit discrete lookup and consumers in knock regulation'),
    ):
        for t in collection:
            add(t['table_offset'], t['value_encoding'], t['dimensions'], t['lookup_mode'],
                {name: t['per_image'][name]['axes'] for name in images},
                {name: t['per_image'][name]['raw_hex'] for name in images},
                {'source': source, 'kind': kind})

    for t in scan["accepted_candidates"]:
        axes = {}
        for name in images:
            current = t["per_image"][name]["axes"]
            axes[name] = [{"offset": a["physical_file_offset_if_DPP0_4"],
                           "encoding": a["node_encoding"], "count": a["count"],
                           "nodes_raw": a["nodes_raw"], "raw_hex": a["raw_hex"]}
                          for slot, a in sorted(current.items())]
        add(t["table_offset_if_DPP0_4"], t["value_encoding"], t["dimensions"],
            "interpolating" if t["helper_family"] == "normal" else "discrete", axes,
            {name: t["per_image"][name]["raw_hex"] for name in images},
            {"source": "straight_line_structures.json", "id": t["candidate_id"],
             "kind": "strict cross-image straight-line code context"})

    entries = sorted(objects.values(), key=lambda x: (int(x["table_offset"],16), x["lookup_mode"]))
    unique_starts = {int(t["table_offset"],16) for t in entries}
    assert len(entries) == 67 and len(unique_starts) == 67
    assert sum(t["cell_count"] for t in entries) == 1487
    assert all(int(a["end_exclusive"],16) <= int(b["table_offset"],16)
               for a,b in zip(entries,entries[1:])), "Overlapping table spans need an explicit view policy"
    idle_by_offset = {t["table_offset_hex"]: t for t in idle["tables"]}
    auxiliary_by_offset = {t['table_offset_hex']: t for t in auxiliary['tables']}
    ac_lookup_by_offset = {t['table_offset_hex']: t for t in ac_lookup['tables']}
    tun_knock_by_offset = {t['table_offset_hex']: t for t in tun_knock['tables']}
    for t in entries:
        own = t["per_image"]["own_5WP4326"]["values_raw"]
        ac = t["per_image"]["AC4329"]["values_raw"]
        t["changed_cells_own_vs_AC"] = sum(x != y for x,y in zip(own,ac))
        if t["table_offset"] == "0x10D35":
            t["physical_meaning"] = "Conditional gain on internal throttle-opening request component E09A, before E094/11E5C target"
            t["selection_conditions"] = {"decoded_path": "FD4C.4=1 and (FD12.0=1 or FD12.1=1); bothFD12 bits0 bypassmatrix", "physical_names_of_mode_bits": "UNASSIGNED", "runtime_state_not_observed": True}
            t["unit_evidence"] = "../RE_2026-11-05/idle_gain_10D35_e09a_chain_2026-11-05.md and throttle_controller.json"
            t["numeric_stage"] = {
                "formula": "E09C=min(65535,4*floor(E09A*v/256)) before later modifiers",
                "lookup_result": "v is the interpolated u8 table result",
                "approximate_gain": "v/64",
                "raw64": "E09A rounded down to a multiple of 4; not an exact identity",
                "physical_input_quantity": "Internal opening request component E09A; includes idle-controller correction, physical magnitude unit remains unassigned",
                "evidence": "gain_10D35_checks.json",
            }
        if t["table_offset"] == "0x10C28":
            t["physical_meaning"] = "Initial RPM threshold by E275 throttle-angle input, before later state modifiers"
            t["output_engineering_unit"] = "RPM = raw*32 before later threshold modifiers"
            t["unit_evidence"] = "limiter_unit_checks.json and rpm_limiter_candidates.md; comparison with diagnosed E24E"
            t["selection_conditions"] = {"state": "FD26.9=1 and FD48.3=1", "physical_mode_name": "UNASSIGNED", "runtime_state_not_observed": True}
        if t["table_offset"] == "0x11052":
            t["physical_meaning"] = timing["voltage_offset_table"]["physical_role"]
            t["output_engineering_unit"] = "T1 timer counts = interpolated raw*8"
            t["unit_evidence"] = "injection_timer_domain.json; direct F746->F742->T1 compare path"
            t["numeric_stage"] = timing["voltage_offset_table"]
        if t["table_offset"] == "0x10C50":
            t["physical_meaning"] = "RPM-indexed additive fuel multiplier term after E0FE ramp settles"
            t["output_engineering_unit"] = "Steady contribution to multiplier = raw/256 (0.390625 percentagepoint/raw)"
            t["unit_evidence"] = "fuel_factor_paths.json; effectiveG includes E0FE>>1 and divisor2048"
            t["selection_conditions"] = {"consumer_branch": "FD12.1=0 and FD2E.1=0", "ramp_target_condition": "FD16.10=1 gives target E0FE=16*v; current E0FE can lag target", "runtime_state_not_observed": True}
        if t["table_offset"] == "0x10CE0":
            t["physical_meaning"] = timers["tables"][0]["meaning"]
            t["output_engineering_unit"] = "Throttle-angle threshold in degrees = raw*0.5; discrete bands"
            t["unit_evidence"] = "software_timers.json plus diagnosed E275 convention"
            t["selection_conditions"] = timers["gate_basic_requirements"]
        if t["table_offset"] == "0x10D31":
            t["physical_meaning"] = "RPM-indexed one-shot software delay ending with FD30.0 set"
            t["output_engineering_unit"] = "Counter ticks=raw*4; tick=2500 T8 counts; nominal ms=raw*40 if T8=4us"
            t["unit_evidence"] = "software_timers.json; indirect counter F6DE[5] and callback185D8->96F4"
            t["selection_conditions"] = {"lookup": "FD12.0=0, FD34.0=1, FD30.0=0, F6E8=0", "cadence_limit": "Timely scheduler flag consumption; jitter/coalescing can delay expiry", "physical_role_of_FD30_0": "UNASSIGNED"}
        if t["table_offset"] == "0x112BA":
            t["physical_meaning"] = "RPM weighting of pressure/altitude-signal contribution from11448"
            t["output_engineering_unit"] = "Q8 weight raw/256; q=floor(v*raw/256)"
            t["unit_evidence"] = "fuel_factor_paths.json; C080 then q<<3 into effectiveG"
        if t["table_offset"] == "0x11448":
            t["physical_meaning"] = "MAP/altitude-signal additive fuel multiplier term, weighted by112BA"
            t["output_engineering_unit"] = "Combined gain contribution=floor(raw*r/256)/256, r from112BA"
            t["unit_evidence"] = "fuel_factor_paths.json; C080 then q<<3 and divisor2048"
            t["selection_conditions"] = {"consumer_branch": "FD12.1=0", "altitude_signal_engineering_scale": "unassigned; diagnosed role E25A", "runtime_state_not_observed": True}
        if t["table_offset"] == "0x11EAC":
            t["physical_meaning"] = "Base injection lookup; exact T1-count identity in explicit neutral reference state"
            t["output_engineering_unit"] = "T1 counts in explicit neutral reference state; seconds require active T1 clock"
            t["unit_evidence"] = "fuel_factor_paths.json plus injection_timer_domain.json"
            t["reference_state"] = fuel["neutral_reference_assumptions"]
            t["selection_conditions"] = {"reference_state": "fuel_factor_paths.json: neutral_reference_assumptions", "runtime_state_not_observed": True}
            t["reference_nominal_ms_if_T1_4us"] = "raw*0.004; base value before later modifiers and voltage term, not measured final injector duration"
        if t["table_offset"] == "0x11E5C":
            t["physical_meaning"] = "Preliminary throttle-angle target E028 from internal opening request E094"
            t["output_engineering_unit"] = "Programmed throttle-angle degrees = raw/512"
            t["unit_evidence"] = "../RE_2026-11-05/throttle_controller.json; E275 and shared calibration/target domain"
            t["selection_conditions"] = {"domain": "Normal calibrated E275 angular convention; E024 can be selected/overridden by mode", "E094_input_magnitude_unit": "UNASSIGNED", "mechanical_angle_not_measured": True}
        if t["table_offset"] == "0x10C2B":
            t["physical_meaning"] = "Battery-voltage gain on signed throttle actuator command"
            t["output_engineering_unit"] = "Dimensionless gain raw/128; current128 is exact identity"
            t["unit_evidence"] = "../RE_2026-11-05/throttle_controller.json; C042 signed multiply"
        if t["table_offset"] in ("0x12478", "0x12488"):
            integral=t["table_offset"]=="0x12478"
            t["physical_meaning"] = "Throttle PI integrator increment" if integral else "Throttle PI proportional command"
            t["output_engineering_unit"] = "Normalized increment percentagepoints/update=(raw-32768)*100/32768" if integral else "Normalized signed command percent=(raw-32768)*100/32768"
            t["unit_evidence"] = "../RE_2026-11-05/throttle_controller.json; P/I then E044 to PWM2"
            t["axis_engineering_unit"] = "Programmed error degrees=(axis_encoded-32768)/256 after separate input rightshifts"
            t["selection_conditions"] = {"stage": "P/I controller state gates must allow D158..D248; fault gate may zero E044", "hardware_quantization": "Normalized command precedes PW2 quantization and output enable", "runtime_state_not_observed": True}
        if t['table_offset'] in ('0x11D88', '0x11D98', '0x11E8C'):
            repeated = t['table_offset'] == '0x11E8C'
            t['physical_meaning'] = 'Repeated-transition interval in phase/ignition scheduling branch' if repeated else 'Battery-dependent base pulse-width term in phase/ignition scheduling branch'
            t['output_engineering_unit'] = 'T1 timer counts; nominal ms=raw*0.004 if T1=4us'
            t['unit_evidence'] = '../RE_2026-11-05/phase_pulse_domain.json; preparation and direct CC4/CC5 T1 compare increments'
            t['selection_conditions'] = {'role': 'Repeated sequence guarded by FD4E.1 and other states' if repeated else '11D98 when E24E<41 and E253<77, otherwise11D88', 'final_timing': 'Later limits, phase clipping and recovery can change the realized pulse', 'physical_coil_not_measured': True}
        if t['table_offset'] in auxiliary_by_offset:
            definition = auxiliary_by_offset[t['table_offset']]
            t['physical_meaning'] = definition['role']
            t['output_engineering_unit'] = definition['output_unit']
            t['unit_evidence'] = '../RE_2026-11-05/aux_throttle_tables.json'
            t['selection_conditions'] = {'variant': definition['variant'], 'selector_or_role': definition['selector'], 'destination': definition['destination'], 'stored_scale': definition['stored_scale'], 'final_request': 'Other components, ramps and nonlinear11E5C remain active', 'runtime_state_not_observed': True}
        if t['table_offset'] in ac_lookup_by_offset:
            definition = ac_lookup_by_offset[t['table_offset']]
            t['physical_meaning'] = definition['role']
            t['output_engineering_unit'] = definition['output_unit']
            t['unit_evidence'] = '../RE_2026-11-05/ac_lookup_paths.json'
        if t['table_offset'] in tun_knock_by_offset:
            definition = tun_knock_by_offset[t['table_offset']]
            t['physical_meaning'] = definition['role']
            t['output_engineering_unit'] = "Internal knock adaptation units"
            t['unit_evidence'] = '../RE_2026-11-05/tun_knock_paths.json'
        if t['table_offset'] == '0x10DC1':
            t['physical_meaning'] = "Knock correction decrement E2DF, applied as -256*raw to internal adaptation"
            t['output_engineering_unit'] = "Internal knock adaptation units"
            t['unit_evidence'] = '../RE_2026-11-05/tun_knock_paths.json'
        if t["table_offset"] in idle_by_offset:
            definition = idle_by_offset[t["table_offset"]]
            t["physical_meaning"] = definition["output_unit"]
            t["output_engineering_unit"] = "RPM before later controller modifiers"
            t["unit_evidence"] = "idle_targets.json plus diagnostic_extended_signals.md group008 field2"
            t["selection_conditions"] = {
                "variant": definition["variant_condition"],
                "state": definition["selection_condition"],
                "stored_loader_default_FD18_15": 0,
                "runtime_state_not_observed": True,
            }
    for name, p in paths.items():
        assert sha(p.read_bytes()) == extra["image_manifest"][name]["sha256"]
    result = {"date": "2026-11-05", "lookup_objects": len(entries), "distinct_table_starts": len(unique_starts),
              "cells_across_distinct_views": sum(t["cell_count"] for t in entries),
              "table_readback_checks_including_duplicate_evidence": readbacks,
              "source_manifest": extra["image_manifest"], "objects": entries,
              "limits": ["Not every lookup object is an engine tuning map; protocol or state tables can be present.",
                         "A shared byte layout is not proof of every runtime branch; complete references and own FF gaps remain distinguished.",
                         "Callsite evidence is deduplicated by address, type, dimensions, lookup mode and axis descriptors.",
                         "No absolute BTDC conversion or measured clock is inferred by this merge."]}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT / "combined_lookup_objects.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    with (OUT / "combined_lookup_objects.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        fields = ["offset", "bytes", "encoding", "dimensions", "cells", "lookup_mode", "axis_offsets", "evidence_records", "changed_cells_own_vs_AC", "physical_output_unit", "selection_conditions"]
        writer = csv.DictWriter(stream,fieldnames=fields,delimiter=";")
        writer.writeheader()
        for t in entries:
            writer.writerow({"offset":t["table_offset"],"bytes":t["length_bytes"],"encoding":t["value_encoding"],
                             "dimensions":"x".join(map(str,t["dimensions"])),"cells":t["cell_count"],
                             "lookup_mode":t["lookup_mode"],"axis_offsets":",".join(f"0x{a['offset']:05X}" for a in t["per_image"]["own_5WP4326"]["axes"]),
                             "evidence_records":len(t["evidence"]),"changed_cells_own_vs_AC":t["changed_cells_own_vs_AC"],
                             "physical_output_unit":t["output_engineering_unit"],
                             "selection_conditions":json.dumps(t.get("selection_conditions",{}),separators=(",",":"))})
    print(json.dumps({k:result[k] for k in ("lookup_objects","distinct_table_starts","cells_across_distinct_views","table_readback_checks_including_duplicate_evidence")}))


if __name__ == "__main__":
    main()
