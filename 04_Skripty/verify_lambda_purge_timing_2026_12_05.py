"""Verify three active Simos 2P lambda, purge and monitor calibrations."""

import hashlib
import json

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value
from verify_phase_alternatives_2026_12_04 import slices


OUT = OUTPUT.parent / "RE_2026-12-04" / "lambda_odvetrani_casovani_raw.json"
REF = "OK4326"
OWN = "own_5WP4326"
NEW_TABLES = ("10DE1", "11A10", "11E3C")
RANGES = {
    "t8_compare_software_tick": (0x3A40, 0x3AB4, False),
    "regular_adc_bank_destination": (0x3B30, 0x3B4E, False),
    "stock_lambda_and_purge_options": (0x5DE6, 0x5E5E, False),
    "stock_purge_option_gate": (0x5E72, 0x5E7E, False),
    "evap_window_gates_and_purge_selection": (0x6102, 0x62AE, False),
    "evap_timer_reload_and_short_window": (0x64DA, 0x6522, False),
    "evap_copy_timer_snapshot": (0x6544, 0x6558, False),
    "monitor_samples_to_diagnostic_record": (0x6F8E, 0x700E, False),
    "evap_stop_reset": (0x7326, 0x7336, False),
    "cranking_seeds_monitor_event_and_timer": (0x73B2, 0x73F8, False),
    "evap_initial_countdown": (0x7ABE, 0x7AEA, False),
    "monitor_diagnostic_event_callers": (0x7DD0, 0x7E42, False),
    "monitor_record_counter_helper": (0x7F26, 0x8238, False),
    "normal_start_releases_lambda_sampling": (0x8E00, 0x8E10, False),
    "stabilized_knock_learning_gate": (0xAB00, 0xAB0C, False),
    "lambda_event_and_alternation": (0xB09C, 0xB134, False),
    "purge_and_live_lambda_combined_factors": (0xB1C4, 0xB1FC, False),
    "lambda_readiness_counter": (0xB246, 0xB372, False),
    "monitor_fault_changes_lambda_permission": (0xB51E, 0xB542, False),
    "lambda_ready_bit_consumer": (0xB6B4, 0xB6C6, False),
    "diagnostic_timer_sets_fd00_1": (0xB4B2, 0xB4B6, False),
    "monitor_event_7_producer": (0xC452, 0xC488, False),
    "monitor_map_switch_and_adc_sample": (0xC488, 0xC572, False),
    "regular_adc_scan_configuration": (0xDFA2, 0xDFC4, False),
    "t8_and_cc26_configuration": (0x17436, 0x17476, False),
    "lambda_input_event_producer": (0x174AE, 0x175C0, False),
    "monitor_sample_overvoltage_and_followup": (0x1770C, 0x1775C, False),
    "ten_millisecond_bank_tick": (0x17830, 0x17848, False),
    "hundred_millisecond_bank_tick_and_dispatch": (0x17882, 0x178D6, False),
    "foreground_t8_poll_and_base_timer_call": (0x179C0, 0x179D0, False),
    "diagnostic_ring_event_dispatch": (0x17A30, 0x17A90, False),
    "monitor_timers_and_purge_far_callbacks": (0x185FA, 0x18626, False),
    "engine_and_lambda_event_pointers": (0x18682, 0x186A6, False),
}
ANCHORS = {
    0x3A4C: "F2F0A8F7", 0x3AAA: "5F26", 0x3B34: "F6F0E2FC", 0x5E50: "FF14",
    0x5E56: "F7F8B4E1", 0x5E7C: "AF14",
    0x6108: "8A1402A0", 0x616A: "8A1C0470", 0x629A: "DA001E6A", 0x62A6: "DA00EC65",
    0x64DA: "9A1C1070", 0x64F4: "7E1C", 0x6510: "DA01C4C3", 0x6514: "F6F4FEF6",
    0x6518: "7F1C", 0x651A: "DF1C", 0x6552: "F6F4DAE1", 0x6F8E: "9A003D10",
    0x6FB6: "E16A", 0x6FD0: "4A15246D", 0x6FEE: "E11A", 0x7008: "4A15246D",
    0x73CA: "E4A44FF8", 0x73F4: "F6F4F8F6", 0x7AC6: "F6F2FEF6", 0x7E34: "DA008E6F",
    0x8224: "B98C", 0x8E04: "3F11", 0xAB08: "8A2418D0",
    0xB0B2: "3A1E1EAA", 0xB0C2: "EA003EB2", 0xB0CA: "E6F92AE1", 0xB10E: "DA0046B2",
    0xB1C8: "F2FDB2E1", 0xB2A4: "43FE2501", 0xB2AA: "43FEAB01",
    0xB2F2: "43FEAA01", 0xB2FC: "74F40EFD", 0xB306: "C4481200",
    0xB330: "DA01A8C3", 0xB354: "DA01A8C3", 0xB368: "F2F44602", 0xB4B2: "1F00",
    0xB526: "9A2405D0", 0xB6BE: "9A072850", 0xC452: "E178", 0xC488: "8860",
    0xC48A: "F2F49AF7", 0xC4FE: "DA014AC5", 0xC504: "3D0B", 0xC528: "4FEA",
    0xC54C: "F6F40CF7", 0xC562: "4EEA", 0xDFBE: "E6D0AF02", 0x17438: "E6BA5B00",
    0x1751A: "8A110230", 0x1758E: "F7F882F6",
    0x17598: "E4A43FF8", 0x17726: "4EEA", 0x17840: "DA01AE74", 0x178A0: "D494F6F6",
    0x178B8: "D44AF685", 0x179CA: "DA01EA77", 0x185FA: "52C40000", 0x18606: "DA640000",
    0x18622: "B2B40000", 0x18682: "88C40000", 0x1869E: "9CB00000", 0x186A2: "02610000",
}
CONSTANTS = {
    0x1004E: (1, 128), 0x1004F: (1, 8), 0x10125: (1, 67), 0x1014A: (1, 77),
    0x101A8: (1, 157), 0x101AA: (1, 97), 0x101AB: (1, 104), 0x101AC: (1, 2), 0x101AE: (1, 200),
    0x101DC: (1, 250), 0x101DD: (1, 6), 0x101DE: (1, 40), 0x10230: (2, 700),
    0x10232: (2, 400), 0x10246: (2, 65000), 0x10276: (2, 400), 0x10284: (2, 73),
    0x10286: (2, 73), 0x103A4: (2, 100),
}


def readiness_step(value, raw_signal, decrement):
    """Unlatched 68..104 signal path, including the follow-up sample at zero."""
    if raw_signal <= 67:
        return 65000, False
    if value:
        return max(0, value - decrement), False
    if raw_signal < 97:
        return 0, True
    return 65000, False


def verify_models():
    cases = {}
    for step in (16, 32, 64, 80):
        state = 65000
        samples = 0
        while state:
            state, ready = readiness_step(state, 80, step)
            assert not ready
            samples += 1
        assert samples == (65000 + step - 1) // step
        assert readiness_step(state, 80, step) == (0, True)
        cases[str(step)] = {"countdown_updates": samples,
                            "nominal_ms_to_counter_zero": samples * 20,
                            "nominal_ms_including_next_readiness_check": (samples + 1) * 20}
    assert readiness_step(5, 67, 80) == (65000, False)
    assert readiness_step(5, 97, 80) == (0, False)
    assert readiness_step(0, 97, 80) == (65000, False)
    t8_counts = 1250 * 20
    assert t8_counts == 25000 and 3000 * t8_counts * 4 == 300_000_000
    assert 49 * 2 < 100 and 100 * 2 == 200
    return {"readiness_examples": cases, "purge_timer_unit_t8_counts": t8_counts,
            "purge_nominal_seconds": [70, 40, 300], "monitor_delay_nominal_seconds": 10}


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for label, (start, stop, allow_gap) in RANGES.items():
        data = reference[start:stop]
        assert all(image[start:stop] == data for key, image in images.items() if key != OWN), label
        missing = [address for address, expected in enumerate(data, start) if images[OWN][address] != expected]
        assert bool(missing) == allow_gap, label
        assert all(images[OWN][address] == 0xFF for address in missing), label
        spans[label] = {"range_exclusive": [fmt(start), fmt(stop)],
                        "reference_sha256": hashlib.sha256(data).hexdigest(),
                        "own_missing_ranges_exclusive": slices(missing)}
    for address, expected in ANCHORS.items():
        data = bytes.fromhex(expected)
        assert reference[address:address + len(data)] == data, fmt(address)
    for address, (width, expected) in CONSTANTS.items():
        assert all(raw_value(image, address, width) == expected for image in images.values()), fmt(address)

    inventory = {row["offset"]: row for row in json.loads(
        (OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    tables = {}
    for address in NEW_TABLES:
        row = inventory[address]
        assert row["status"] == "plně ověřeno", address
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        width = 2 if row["encoding"] == "u16le" else 1
        cells = [raw_value(reference, i, width) for i in range(start, stop, width)]
        assert all(image[start:stop] == reference[start:stop] for image in images.values()), address
        axes = {}
        for axis in row["axis_readback"]:
            desc = int(axis["offset"], 16)
            data = bytes.fromhex(axis["raw_by_image"][REF])
            assert all(image[desc:desc + len(data)] == data for image in images.values()), (address, desc)
            axes[axis["offset"]] = data.hex(" ")
        tables[address] = {"cells_identical_all_four": cells, "axis_bytes_identical_all_four": axes}
    assert tables["10DE1"]["cells_identical_all_four"] == [1, 1, 1, 1, 16, 32, 64, 80]
    assert tables["11A10"]["cells_identical_all_four"] == [255] * 36
    assert tables["11E3C"]["cells_identical_all_four"] == [3000] * 8
    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "rom_constants": {fmt(address): value for address, (_, value) in CONSTANTS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "model_cases": verify_models()}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps(report["model_cases"]))


if __name__ == "__main__":
    main()
