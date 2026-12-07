"""Verify Simos 2P MAP conversion, part-load correction paths and calibration readbacks."""

import hashlib
import json
from itertools import product

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import fmt, raw_value


OWN = "own_5WP4326"
REF = "OK4326"
OUT = OUTPUT.parent / "RE_2026-12-04" / "castecne_zatizeni_raw.json"
NEW_TABLES = ("10C43", "10CA0", "10E8C", "10F68", "1130A", "11342", "113C6", "11E4C",
              "123D8", "123E8", "123F8")
TABLES = NEW_TABLES + ("11A10", "111BA", "11EAC")
RANGES = {
    "capture_request_and_first_pressure_bucket": (0x07B0, 0x07D4),
    "capture_request_and_second_pressure_bucket": (0x094E, 0x0974),
    "ADC_channel_injection_transfer": (0x0C6C, 0x0CB8),
    "pressure_sample_accumulation": (0x3A4C, 0x3A76),
    "regular_ADC_scan_destination": (0x3B30, 0x3B4E),
    "purge_compare_channel": (0x3FA2, 0x3FEA),
    "base_fuel_pressure_axis": (0x41A6, 0x41EA),
    "base_spark_pressure_axis": (0x4244, 0x4266),
    "fuel_gain_consumer": (0x45B4, 0x45EE),
    "purge_ramp_axis_producer": (0x4752, 0x4766),
    "purge_configuration_byte": (0x5DF6, 0x5DFE),
    "purge_configuration_flag": (0x5E72, 0x5E7E),
    "purge_command_initialization": (0x60A4, 0x60F2),
    "purge_gates_and_state_calculation": (0x6102, 0x646E),
    "purge_voltage_gain_and_compare_interval": (0x646E, 0x64C6),
    "purge_lookup_and_valve_factor": (0x6522, 0x6572),
    "purge_fuel_correction_scaling_and_slew": (0x65EC, 0x66C6),
    "purge_correction_reference_snapshot": (0x6712, 0x671A),
    "purge_valve_request_ramps": (0x6760, 0x6812),
    "purge_valve_request_weighted_ramp": (0x6AC2, 0x6B12),
    "pressure_and_rpm_refresh_callers": (0x7B22, 0x7B2C),
    "biased_spark_multiplication": (0x8328, 0x833A),
    "spark_mode_dispatch": (0x83A0, 0x83B2),
    "modifier_of_part_load_spark": (0x84A8, 0x8506),
    "weighted_correction_in_knock_limit": (0xAA3A, 0xAA5A),
    "purge_correction_in_lambda_dose": (0xB1C4, 0xB224),
    "lambda_and_purge_saturated_sum": (0xB92C, 0xB964),
    "pressure_difference_producer": (0xC574, 0xC5FA),
    "MAP_monitor_and_substitution": (0xC5FA, 0xC6E4),
    "normal_ADC_initialization": (0xDFA2, 0xDFC4),
    "MAP_uses_and_callback_order": (0x151DA, 0x151F2),
    "spark_temperature_weight_update": (0x1568C, 0x156BC),
    "MAP_raw_conversion_and_reading_windows": (0x16D40, 0x16E3C),
    "initial_MAP_refresh_call": (0x175C4, 0x175CC),
    "ADC_channel_injection_pointer_table": (0x18080, 0x18088),
    "temperature_weight_mode_table": (0x18222, 0x1822C),
    "MAP_diagnostic_slot": (0x194CC, 0x194D4),
    "unsigned_division_and_ratio_helpers": (0x1C148, 0x1C172),
}
ANCHORS = {
    0x07C2: "0F36", 0x0960: "0E36", 0x0C74: "F2F1A0F0", 0x0C7C: "B810", 0x0CA6: "F6F0A0F0",
    0x3A4C: "F2F0A8F7", 0x3A5A: "04F080F7", 0x3A6A: "04F084F7", 0x3B34: "F6F0E2FC",
    0x3FAA: "F2F1BAF6", 0x3FB2: "04F182FE", 0x41BA: "C2FD58E2", 0x41C8: "C2FD1BE0",
    0x41D4: "DA012CC4", 0x4254: "C2FD58E2", 0x4260: "DA01DEC3", 0x45BC: "D4D71A00",
    0x4762: "F6F420E1", 0x5DF6: "F3F44F00", 0x5E7C: "AF14", 0x6108: "8A1402A0",
    0x60B4: "DA01A8C3", 0x60D2: "C08D", 0x611C: "F3F853E2", 0x6126: "F2F468FD",
    0x615A: "F7F8B9E2", 0x6166: "F7F8BAE2", 0x6232: "DA012CC4", 0x6236: "F6F4D6E1",
    0x6286: "42F4FC01", 0x62A6: "DA00EC65", 0x637A: "43F8B7E2", 0x638C: "DA0132C1",
    0x6482: "DA01A8C3", 0x6498: "DA01A8C3", 0x64A0: "D08D", 0x64BA: "F606BAF6",
    0x6532: "C2FD5BE2", 0x653E: "DA01DEC3", 0x656C: "DA01BCC0", 0x6614: "DA0160C1",
    0x6716: "F6F4D8E1",
    0x665E: "DA01C4C3", 0x6696: "DA01C4C3", 0x6780: "DA01C4C3", 0x67AA: "DA01C4C3",
    0x67CA: "DA01C4C3", 0x680A: "DA012CC4", 0x6ADC: "DA01C4C3", 0x6AF4: "DA01C4C3",
    0x7B26: "DA01986D", 0x832C: "1BCD", 0x84B6: "9A0B2250", 0x84DA: "DA01DEC3",
    0x84E6: "8A190A10", 0x84EE: "C2FDC8E2", 0x84FC: "0064", 0xAA46: "C2FDC8E2", 0xB1C8: "F2FDB2E1",
    0xB1CC: "DA002CB9", 0xB1D0: "C4491C00", 0xB1F8: "C4491A00",
    0xC61A: "C2FED601", 0xC6B0: "FD15", 0xC6CE: "DA01DEC3", 0xC6D6: "F7F858E2",
    0xC6E0: "F7F858E2", 0xDFBA: "E6CD6B00", 0xDFBE: "E6D0AF02", 0x151E2: "DA0096C6",
    0x151E6: "DA0074C5", 0x151EA: "DA001041", 0x156B4: "DA01DEC3", 0x156B8: "F7F8C8E2",
    0x16D44: "66FCFF03", 0x16D54: "5B55", 0x16D72: "F7F858E2", 0x16DAE: "42F49402",
    0x16DD8: "DA0148C1", 0x16E18: "DA0148C1", 0x16E22: "E6F54801", 0x16E34: "F7F859E2",
    0x175C8: "DA01406D", 0x18080: "005088F700508AF7", 0x194CC: "F3F858E2", 0x194D0: "F7F87DE6",
    0x18222: "9C556056FC5612583A59",
    0x1C150: "7BEE", 0x1C154: "F2F41EFF", 0x1C160: "1BCD",
}


def pressure_adc_byte(count):
    return (count << 6) // 328 + 18


def pressure_source(raw_pressure, fault_low, fault_high, cranking, replacement):
    return replacement if fault_low or fault_high or (cranking and raw_pressure > 210) else raw_pressure


def select_pressure_count(first, second, bank_average, selector):
    if abs(first - second) <= 49:
        return bank_average
    return second if selector & 1 else first


def clamp(value, lower, upper):
    return max(lower, min(upper, value))


def estimate_purge_target(bias, load, learned_load):
    assert learned_load > 0
    correction = min(20480, abs(bias - 32768) * load // learned_load)
    return 32768 + (-correction if bias < 32768 else correction)


def approach_purge_target(previous, target, step, upper):
    if previous < target:
        return min(upper, min(target, previous + step))
    if previous > target:
        return max(0x3000, max(target, previous - step))
    return target


def verify_models():
    for adc in range(1024):
        raw_byte = (((adc << 6) & 0xFFFF) // 328 + 18) & 0xFF
        assert pressure_adc_byte(adc) == raw_byte == 18 + 8 * adc // 41
    for raw, low, high, starting in product((0, 18, 209, 210, 211, 217, 255), *((False, True),) * 3):
        expected = 73
        if not (low or high) and (not starting or raw <= 210):
            expected = raw
        assert pressure_source(raw, low, high, starting, 73) == expected

    assert select_pressure_count(512, 561, 540, 0) == 540
    assert select_pressure_count(512, 561, 540, 1) == 540
    assert select_pressure_count(512, 562, 540, 0) == 512
    assert select_pressure_count(512, 562, 540, 1) == 562
    assert select_pressure_count(562, 512, 540, 0) == 562
    assert select_pressure_count(562, 512, 540, 1) == 512
    assert (((0xFFFF << 6) & 0xFFFF) // 328 + 18) == 217

    for base, trim in product(range(256), repeat=2):
        # 8328 retains the product low word before unbiasing and taking its high byte.
        assert (((base - 128) * trim + 32768) & 0xFFFF) >> 8 == 128 + (base - 128) * trim // 256
        software_interval = (clamp(base + trim - 128, 0, 255) << 8) * 12500 >> 16
        assert software_interval == 12500 * clamp(base + trim - 128, 0, 255) // 256

    assert estimate_purge_target(0x7800, 0x4000, 0x4000) == 0x7800
    assert estimate_purge_target(0x7800, 0x8000, 0x4000) == 0x7000
    assert approach_purge_target(0x8000, 0x7000, 0x0400, 0xD000) == 0x7C00
    assert approach_purge_target(0x7C00, 0x7000, 0x1000, 0xD000) == 0x7000
    assert approach_purge_target(0x7000, 0x7800, 0x0400, 0xD000) == 0x7400
    assert approach_purge_target(0x3200, 0x2200, 0x1000, 0xD000) == 0x3000
    return {"adc_integer_bins": 1024, "sample_selection_and_overflow": 7,
            "fallback_edges": 56, "byte_math_and_compare": 65536,
            "target_and_slew_cases": 6}


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for label, (start, stop) in RANGES.items():
        raw = reference[start:stop]
        assert all(image[start:stop] == raw for key, image in images.items() if key != OWN), label
        missing = [fmt(address) for address, expected in enumerate(raw, start) if images[OWN][address] != expected]
        assert all(images[OWN][int(address, 16)] == 0xFF for address in missing), label
        expected_missing = [fmt(address) for address in range(0x3FC0, 0x3FEA)] if label == "purge_compare_channel" else []
        assert missing == expected_missing, label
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
        if address in NEW_TABLES:
            assert row["status"] == "plně ověřeno", address
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        width = 2 if row["encoding"] == "u16le" else 1
        values = {key: [raw_value(image, i, width) for i in range(start, stop, width)]
                  for key, image in images.items()}
        assert (len({tuple(cells) for cells in values.values()}) > 1) == (address == "11EAC"), address
        axes = {}
        for axis in row["axis_readback"]:
            offset = int(axis["offset"], 16)
            size = len(bytes.fromhex(axis["raw_by_image"][REF]))
            axes[axis["offset"]] = {key: image[offset:offset + size].hex(" ") for key, image in images.items()}
            assert len(set(axes[axis["offset"]].values())) == 1, (address, offset)
        tables[address] = {"cells": values, "axes": axes}
    assert set(tables["10E8C"]["cells"][REF]) == {131}
    assert (min(tables["10F68"]["cells"][REF]), max(tables["10F68"]["cells"][REF])) == (45, 198)
    constants = {fmt(address): {key: raw_value(image, address, width) for key, image in images.items()}
                 for address, width in ((0x1004F, 1), (0x100FE, 1), (0x100FF, 1), (0x10114, 1),
                                       (0x10190, 1), (0x1019A, 1), (0x1019B, 1), (0x1019F, 1),
                                       (0x101DA, 1), (0x101FC, 2), (0x10294, 2), (0x103D8, 2))}
    for address, expected in ((0x1004F, 8), (0x10114, 131), (0x10190, 196), (0x101DA, 210),
                              (0x101FC, 2621), (0x10294, 49), (0x103D8, 0)):
        assert set(constants[fmt(address)].values()) == {expected}, fmt(address)
    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "tables_promoted": NEW_TABLES, "tables": tables, "constants": constants,
              "model_cases": verify_models(),
              "MAP_examples_kPa": {str(adc): pressure_adc_byte(adc) / 2 for adc in (0, 256, 512, 768, 1023)}}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} calibration objects.")
    print(json.dumps({"models": report["model_cases"], "MAP_examples_kPa": report["MAP_examples_kPa"]}))


if __name__ == "__main__":
    main()
