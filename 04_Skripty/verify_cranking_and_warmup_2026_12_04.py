"""Read and replay the documented start and warm-up paths of four Simos 2P ROMs."""

import hashlib
import json
from itertools import product

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value


OWN = "own_5WP4326"
REF = "OK4326"
OUT = OUTPUT.parent / "RE_2026-12-04" / "start_a_zahrivani_raw.json"
NEW_TABLES = ("10E2D", "1100E", "1101E", "11026", "1141A", "11A34", "11B1A",
              "12560", "12570", "125A0")
TABLES = NEW_TABLES + ("10D55", "11052", "11302", "11590", "11D88", "11D98", "11DE0",
                       "11E8C", "11E9C", "12498")
RANGES = {
    "first_injection_scheduling": (0x0CB8, 0x0D22),
    "rpm_gate_and_interval_calculation": (0x0D28, 0x0EBC),
    "first_CC3_pulse": (0x1FB6, 0x1FF6),
    "first_CC0_pulse": (0x21F4, 0x2234),
    "CC3_delayed_pulse_start": (0x2000, 0x2036),
    "CC0_delayed_pulse_start": (0x223E, 0x2274),
    "CC6_CC7_timing": (0x2450, 0x254A),
    "temperature_based_cranking_width": (0x4354, 0x440A),
    "cranking_refresh_enqueue": (0x440A, 0x4442),
    "injection_phase_lookup": (0x4752, 0x482C),
    "temperature_reference_timeout": (0x4A54, 0x4A5C),
    "initial_warm_start_flags": (0x722A, 0x7270),
    "startup_temperature_and_counters": (0x735C, 0x7512),
    "cranking_exit_and_afterstart_timers": (0x7A06, 0x7ABE),
    "voltage_and_repeat_spark": (0x7C54, 0x7D30),
    "initial_cranking_event_enqueue": (0x8D12, 0x8D4A),
    "initial_cranking_caller": (0x8D8C, 0x8D96),
    "idle_request_assembly": (0x93A6, 0x93D6),
    "idle_initial_state_selection": (0x9B6C, 0x9B9E),
    "idle_integrator_selection": (0x9CFC, 0x9D80),
    "idle_command_output": (0x9E46, 0x9EB0),
    "idle_proportional_lookup": (0x9E1E, 0x9E46),
    "idle_rpm_error": (0x9F64, 0xA060),
    "idle_rpm_target": (0xA060, 0xA1C4),
    "positive_throttle_change_threshold": (0xC950, 0xCA5E),
    "saved_start_temperature_restore": (0xD86C, 0xD894),
    "start_threshold_and_idle_initializer": (0x15584, 0x15604),
    "temperature_compensation_tables": (0x15812, 0x15900),
    "phase_correction_helper": (0x17FF2, 0x18000),
    "temp_dispatch_table": (0x18222, 0x1822C),
    "warm_start_and_refresh_callbacks": (0x185F6, 0x18654),
}
ANCHORS = {
    0x0CC8: "F2F33EF7", 0x0CD4: "F7F76CF8", 0x0D0A: "4864", 0x0D32: "42F448F7",
    0x0D50: "46F37440", 0x0E36: "7B33", 0x0E46: "F6F550F7", 0x0E64: "F6F454F7",
    0x1FC6: "F2F23EF7", 0x1FD2: "02F252FE", 0x200E: "02F24CF7", 0x2204: "F2F23EF7",
    0x2210: "02F252FE", 0x2458: "02F24CF7", 0x438C: "ED02", 0x4392: "9A1B0350",
    0x43A8: "9A1B0750", 0x43C2: "DA01C4C3", 0x43D6: "DA01DEC0", 0x4404: "F6F43EF7",
    0x4796: "DA01DEC3", 0x47CC: "DA01A8C3", 0x47DC: "F7F868F8", 0x47EE: "DA01DEC3",
    0x47F6: "D2FD83E2", 0x47FA: "DA01F27F", 0x4806: "DA0126BF", 0x481E: "F7FC67F8",
    0x4A54: "F78F8AE2", 0x7258: "7F1B", 0x7368: "F7F88AE2", 0x737C: "0A093F02",
    0x750A: "F78E8FE2", 0x750E: "7E1B", 0x7A12: "43F88BF6", 0x7A1E: "0A093F08",
    0x7A32: "0A093F04", 0x7A54: "43F85301", 0x7AAC: "F6F422F7", 0x7ABC: "1F27",
    0x8D20: "E4A42FF8", 0x8D92: "DA005443", 0x93A6: "F2FCA8E0", 0x9B7E: "F6F4BCE0", 0x9B8A: "F6F4B2E0",
    0x9D3E: "DA01C4C3", 0x9D6A: "DA01C4C3", 0x9E36: "DA01A8C3", 0x9E42: "F6F4B8E0",
    0x9E70: "F6F4A8E0", 0x9E7C: "F6F4A8E0", 0xA038: "F6F40CE0", 0xA124: "F6F4D0E0", 0xCA0A: "DA014AC5",
    0xCA14: "DA0126BF", 0xCA30: "2F19", 0xD888: "F7FA8AE2", 0x155B8: "F6F4CAE0",
    0x155D0: "F7F88BF6", 0x15600: "94004AF7", 0x15832: "F7F883E2", 0x158F0: "F7F882E2",
    0x17FF6: "9AF40280", 0x185F6: "2C7B0000", 0x18616: "0A440000", 0x18650: "544A0000",
    0x1866A: "4A8D0000", 0x186C6: "54430000",
}


def clamp(value, lower, upper):
    return max(lower, min(upper, value))


def signed_byte(byte):
    return ((byte + 128) & 255) - 128


def preload_is_enabled(temperature, reference, counter, early_state):
    hot_restart = reference < 255 and temperature >= max(0, reference - 4)
    updated_counter = min(counter + 1, 255)
    return not hot_restart and (updated_counter > 26 or not early_state)


def phase_command(lookup, cooler_shift, common_shift):
    partial = (lookup + signed_byte(cooler_shift)) & 0xFFFF
    partial = 255 if partial & 256 else partial & 255
    return clamp(partial + signed_byte(common_shift), 0, 30)


def compare_offset(interval, phase_input):
    quotient, remainder = divmod(interval * phase_input, 30)
    assert quotient <= 65535
    return quotient + ((remainder << 1) >> 16)


def verify_models():
    checks = {}
    for tc, saved, counter, active in product(range(256), range(256),
                                             (0, 24, 25, 26, 27, 254, 255), (False, True)):
        expected = saved == 255 or tc < max(0, saved - 4)
        if active and counter < 26:
            expected = False
        assert preload_is_enabled(tc, saved, counter, active) == expected
    checks["first_pulse_gates"] = 256 * 256 * 7 * 2

    for cell, trim in product(range(256), repeat=2):
        assert phase_command(cell, 0, trim) == clamp(cell + signed_byte(trim), 0, 30)
    assert phase_command(10, 0xF5, 0) == 30
    checks["neutral_temperature_trim"] = 256 * 256

    for interval, phase in product(range(0x4074), range(61)):
        assert compare_offset(interval, phase) == interval * phase // 30
    checks["short_period_compare"] = 0x4074 * 61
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
        assert (len({tuple(cells) for cells in values.values()}) > 1) == (address in {"10D55", "12498"}), address
        axes = {}
        for axis in row["axis_readback"]:
            offset = int(axis["offset"], 16)
            size = len(bytes.fromhex(axis["raw_by_image"][REF]))
            axes[axis["offset"]] = {key: image[offset:offset + size].hex(" ") for key, image in images.items()}
        tables[address] = {"cells": values, "axes": axes}
    for address, expected in (("1100E", 1), ("1101E", 0), ("11026", 10), ("1141A", 60)):
        assert set(tables[address]["cells"][REF]) == {expected}, address
    assert [signed_byte(cell) for cell in tables["125A0"]["cells"][REF]] == [-4, 0, 2, 4, 6, 7]
    assert [cell - 32768 for cell in tables["11B1A"]["cells"][REF]] == [
        21627, 14418, 9830, 4588, 2621, 1311, 1311, 1311]
    constants = {fmt(address): {key: raw_value(image, address, width) for key, image in images.items()}
                 for address, width in ((0x10096, 1), (0x1009B, 1), (0x100E6, 1), (0x100F7, 1),
                                       (0x1010A, 1), (0x10113, 1), (0x1011A, 1), (0x10153, 1),
                                       (0x1017C, 1), (0x101A3, 1), (0x101A4, 1), (0x10208, 2),
                                       (0x10242, 2), (0x1028E, 2), (0x103CC, 2))}
    voltage_term = 8 * tables["11052"]["cells"][REF][6]
    examples = {str(temp): {"base": count, "width_T1_before_voltage": count * 255 * 128 // 32768,
                            "voltage_T1": voltage_term,
                            "F73E_T1_if_gate_passes": count * 255 * 128 // 32768 + voltage_term}
                for temp, count in zip((-30, -15, 0), tables["11E9C"]["cells"][REF][:3])}
    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "constants": constants,
              "model_cases": verify_models(), "synthetic_13_8V": examples}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps({"models": report["model_cases"], "examples": examples}))


if __name__ == "__main__":
    main()
