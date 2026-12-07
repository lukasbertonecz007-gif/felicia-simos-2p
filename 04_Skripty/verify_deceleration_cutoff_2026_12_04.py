"""Verify Simos 2P deceleration mode, its thresholds, and return calculations offline."""

import hashlib
import json
from itertools import product

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value


OWN = "own_5WP4326"
REF = "OK4326"
OUT = OUTPUT.parent / "RE_2026-12-04" / "odpojeni_a_navrat_vstriku_raw.json"
NEW_TABLES = ("10D59", "10E45", "10F14", "10F38", "110F6", "110FE", "11444", "11568", "1156C",
              "11570", "11ADC", "11B12", "11E6C")
TABLES = NEW_TABLES + ("10FA8", "10D31", "125AA", "125BA", "125CA", "125DA")
RANGES = {
    "CC0_CC3_compare_handlers": (0x1F86, 0x23FE),
    "extra_pulse_latch_and_inhibit": (0x2560, 0x2610),
    "return_fuel_final_sum": (0x45F0, 0x4618),
    "return_fuel_curve_selection_and_decay": (0x488E, 0x4A44),
    "extra_pulse_lookup_calculation": (0x4B14, 0x4B88),
    "cold_cutoff_margin_setup": (0x748A, 0x74B6),
    "driving_mode_cutoff_and_recovery": (0x7512, 0x7AFA),
    "actuator_schedule_inhibit": (0x7B6A, 0x7B86),
    "timing_preparation": (0x86B6, 0x873A),
    "timing_target_ramp": (0x8836, 0x8CB2),
    "closed_throttle_idle_transition": (0x9B9E, 0x9CC6),
    "idle_to_decel_rpm_boundary": (0x9F64, 0xA060),
    "idle_transition_timeout": (0xA1E0, 0xA1E4),
    "lambda_suspend_and_return": (0xB4B6, 0xB72C),
    "extra_pulse_request_on_throttle_movement": (0xCA2A, 0xCA5E),
    "pressure_reference_filter": (0xC782, 0xC7AC),
    "deceleration_cycle_caller_and_margin": (0x15160, 0x1521A),
    "timing_increment_and_resume_counter": (0x1529A, 0x15328),
    "coolant_timing_increment": (0x156E0, 0x156FC),
    "road_speed_and_cutoff_thresholds": (0x16998, 0x16A5A),
    "signed_rpm_change_metric": (0x16F2A, 0x17018),
    "cutoff_and_sensor_timer_callbacks": (0x185C8, 0x185DC),
    "rpm_threshold_callback": (0x18626, 0x1862A),
    "driving_mode_callback": (0x186AA, 0x186AE),
    "diagnostic_operating_modes": (0x1A796, 0x1A7BE),
}
ANCHORS = {
    0x1FB6: "8A341E00", 0x203A: "8A342700", 0x20D8: "8A342000",
    0x21F4: "8A341E00", 0x2316: "8A342000", 0x256C: "8A342600", 0x2584: "F6F056F7",
    0x25BC: "8A342600", 0x25D4: "F6F056F7", 0x45F0: "F2FC00E1",
    0x4602: "DA0146BF", 0x48B4: "248F10E1", 0x4896: "8A1B0230",
    0x4B28: "DA0132C5", 0x4B4A: "DA014AC5", 0x4B60: "DA01A8C3", 0x4B74: "F6F444F7",
    0x752A: "F7F887F6", 0x7534: "F7F887F6", 0x753E: "F7F887F6",
    0x7612: "F6F41CE0", 0x7634: "43FA8F01", 0x7662: "0A093F10",
    0x76C0: "8A090240", 0x76D0: "2A0D0B2B", 0x76D4: "4A880B2B",
    0x76DC: "42F4D4E0", 0x76EA: "0052", 0x76F2: "CD55", 0x7716: "2F21",
    0x7724: "8A210200", 0x772C: "0A093F20", 0x7766: "0A093F20",
    0x775A: "F6F510E1", 0x7794: "F6F510E1", 0x77A8: "0A093F04",
    0x7828: "0A093F08", 0x7864: "2F1B", 0x7872: "2A0D0B2B", 0x787A: "6D08",
    0x7884: "43F887F6", 0x7896: "0A093F10", 0x78A8: "0A093F04", 0x78D0: "2F1B",
    0x7B6A: "9A260440", 0x7B76: "0F34", 0x7B82: "0E34",
    0x86D2: "DA01A8C3", 0x86E2: "DA01A8C3", 0x86FE: "DA01DEC3",
    0x8710: "0064", 0x89BA: "F2FDE0E1", 0x89C8: "9D05", 0x89D2: "0F21",
    0x9BDC: "2F17", 0x9C00: "DA01A8C3", 0x9C0C: "F6F4C4E0", 0x9C76: "DA01A8C3",
    0xA052: "F6F4D4E0", 0xB602: "8A090250", 0xB68E: "C4480600", 0xB6AC: "F6F4E4F6",
    0xC7AA: "F6F418E0", 0xCA4E: "DA00144B", 0x151B2: "2E1B", 0x151DA: "DA001275", 0x151F2: "8A091150",
    0x15206: "048F5EF6", 0x152B6: "DA012CC4", 0x152BE: "F6F4E0E1", 0x15322: "048F10E1",
    0x156F0: "DA013EC5", 0x156F4: "F6F4E2E1", 0x16A18: "DA0132C5", 0x16A3C: "DA01DEC3",
    0x16A48: "DA01DEC3", 0x16A52: "F6F40EF7", 0x1700A: "F7F84FE2", 0x185C8: "E0A10000",
    0x185D0: "EAB90000", 0x18626: "E2690100", 0x186AA: "60510100", 0x1A7B8: "E08C",
}


def cutoff_entry(rpm, idle_boundary, angle_closed, threshold, margin, idle_latch, phase_ready, alternate):
    if not angle_closed:
        return "drive"
    if rpm < idle_boundary:
        return "idle"
    if min(255, rpm >> 5) < threshold + margin or idle_latch:
        return "decel_without_cut"
    return "cut" if phase_ready or alternate else "prepare_phase"


def cutoff_exit(rpm, idle_boundary, angle_closed, threshold, history, variant_request, idle_latch):
    if not angle_closed:
        return "drive"
    if not (history or variant_request or idle_latch) and min(255, rpm >> 5) >= threshold:
        return "cut"
    return "idle" if rpm < idle_boundary else "decel_without_cut"


def approach_phase(previous, requested, step):
    if requested > previous:
        return min(requested, previous + step), False
    candidate = max(0, previous - step)
    return max(requested, candidate), candidate < requested


def compare_is_suppressed(synchronized, cutoff, inhibit, limit):
    return (not synchronized) or cutoff or inhibit or limit


def verify_models():
    checks = {}
    for speed, threshold, latch, margin, closed, ready in product(
        (1393, 1394, 1503, 1504, 1951, 1952, 2207, 2208), (47, 63),
        (False, True), (14, 22), (False, True), (False, True),
    ):
        if not closed:
            expected = "drive"
        elif speed < 1394:
            expected = "idle"
        elif latch or speed < 32 * (threshold + margin):
            expected = "decel_without_cut"
        else:
            expected = "cut" if ready else "prepare_phase"
        assert cutoff_entry(speed, 1394, closed, threshold, margin, latch, ready, False) == expected
    checks["entry_boundary_cases"] = 256

    for speed, old, req, idle, closed in product((1393, 1394, 1503, 1504), *((False, True),) * 4):
        if not closed:
            expected = "drive"
        elif speed >= 1504 and not old and not req and not idle:
            expected = "cut"
        else:
            expected = "idle" if speed < 1394 else "decel_without_cut"
        assert cutoff_exit(speed, 1394, closed, 47, old, req, idle) == expected
    checks["exit_boundary_cases"] = 64

    for synchronized, cutoff, inhibit, limit in product((False, True), repeat=4):
        assert compare_is_suppressed(synchronized, cutoff, inhibit, limit) == (
            not (synchronized and not cutoff and not inhibit and not limit))
    checks["compare_gate_cases"] = 16
    assert approach_phase(2000, 1000, 1000) == (1000, False)
    assert approach_phase(1000, 1000, 1000) == (1000, True)
    assert approach_phase(2000, 1000, 1001) == (1000, True)
    assert approach_phase(0, 1000, 1001) == (1000, False)
    assert approach_phase(1000, 0, 1001) == (0, False)
    assert cutoff_entry(2000, 1394, True, 47, 14, False, False, True) == "cut"
    assert cutoff_exit(1504, 1394, True, 47, True, False, False) == "decel_without_cut"
    checks["phase_equal_and_overshoot"] = 5
    checks["alternate_mode_cases"] = 2
    return checks


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for label, (start, stop) in RANGES.items():
        raw = reference[start:stop]
        assert all(image[start:stop] == raw for key, image in images.items() if key != OWN), label
        missing = [fmt(address) for address, expected in enumerate(raw, start) if images[OWN][address] != expected]
        assert all(images[OWN][int(address, 16)] == 0xFF for address in missing), label
        spans[label] = {"range_exclusive": [fmt(start), fmt(stop)], "own_missing_offsets": missing,
                        "reference_sha256": hashlib.sha256(raw).hexdigest()}
    for address, expected in ANCHORS.items():
        raw = bytes.fromhex(expected)
        assert reference[address:address + len(raw)] == raw, fmt(address)

    inventory = {row["offset"]: row for row in json.loads(
        (OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    tables = {}
    for address in TABLES:
        row = inventory[address]
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        width = 2 if row["encoding"] == "u16le" else 1
        values = {key: [raw_value(image, i, width) for i in range(start, stop, width)]
                  for key, image in images.items()}
        assert (len({tuple(cells) for cells in values.values()}) > 1) == (address in {"10D31", "11570"}), address
        axes = {}
        for axis in row["axis_readback"]:
            offset = int(axis["offset"], 16)
            size = len(bytes.fromhex(axis["raw_by_image"][REF]))
            axes[axis["offset"]] = {key: image[offset:offset + size].hex(" ") for key, image in images.items()}
            assert len(set(axes[axis["offset"]].values())) == 1, (address, offset)
        tables[address] = {"cells": values, "axes": axes}
    for address, expected in (("10E45", 0), ("11568", 14), ("1156C", 14), ("11B12", 28)):
        assert set(tables[address]["cells"][REF]) == {expected}, address
    threshold_row_values = (255, 156, 69, 56, 47, 47)
    for address in ("10F14", "10F38"):
        assert tables[address]["cells"][REF] == [value for value in threshold_row_values for _ in range(6)]

    constants = {fmt(address): {key: raw_value(image, address, width) for key, image in images.items()}
                 for address, width in ((0x100DC, 1), (0x100E2, 1), (0x100E5, 1), (0x100EA, 1),
                                       (0x100EB, 1), (0x100EC, 1), (0x10112, 1), (0x10150, 1),
                                       (0x1018E, 1), (0x1018F, 1), (0x101E0, 1), (0x101E1, 1),
                                       (0x101E8, 1), (0x101F0, 1), (0x10204, 2), (0x1020A, 2),
                                       (0x10228, 2), (0x10274, 2), (0x1028E, 2), (0x103C0, 2))}
    assert set(constants["1018F"].values()) == {255}
    assert set(constants["101E8"].values()) == {128}
    for key in images:
        assert not any(raw > constants["1018F"][key] for raw in range(256))
        signed_threshold = ((constants["101E8"][key] + 128) & 255) - 128
        assert not any(raw < signed_threshold for raw in range(-128, 128))
    model_cases = verify_models()
    examples = []
    for speed_pressure, throttle, coolant in product(tables["110FE"]["cells"][REF],
                                                       tables["11444"]["cells"][REF],
                                                       tables["110F6"]["cells"][REF]):
        product_16 = (throttle * coolant) & 0xFFFF
        assert product_16 == throttle * coolant
        result = (product_16 * speed_pressure) >> 8
        assert result == speed_pressure * throttle * coolant // 256
        examples.append(result)
    model_cases["extra_pulse_knot_combinations"] = len(examples)
    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "constants": constants,
              "model_cases": model_cases, "extra_pulse_T1_at_independent_knots": [min(examples), max(examples)],
              "normal_threshold_rpm_by_temperature_knot_32_scale": [raw * 32 for raw in threshold_row_values]}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps(model_cases))


if __name__ == "__main__":
    main()
