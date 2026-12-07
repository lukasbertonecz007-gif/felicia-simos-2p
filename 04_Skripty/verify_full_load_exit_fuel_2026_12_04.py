"""Reproduce the full-load exit and conditional fuel calculations from four ROM images."""

import hashlib
import json
from dataclasses import dataclass
from itertools import product

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs
from verify_full_load_lambda_2026_12_04 import axis_words, cab8_path, discrete, fmt, raw_value
from verify_transient_e102_2026_12_04 import interpolate, read_axis, read_cells


OWN = "own_5WP4326"
REF = "OK4326"
OUT = OUTPUT.parent / "RE_2026-12-04" / "plne_zatizeni_navrat_davka_raw.json"
TABLES = (
    "10CF0", "10CF8", "10D00", "10D6B", "10E4C", "11072", "110B2",
    "112C2", "11AF2", "1214C", "12468", "12498", "12580",
)
RANGES = {
    "CC3_regular_compare": (0x2036, 0x208C),
    "CC0_regular_compare": (0x2274, 0x22CA),
    "CC26_time_base": (0x3A40, 0x3B58),
    "fuel_base_and_load_ramp": (0x4110, 0x42D2),
    "fuel_postprocessing": (0x4442, 0x4752),
    "fuel_gain_selection": (0x484A, 0x487E),
    "pressure_gain_producers": (0x4C78, 0x4D98),
    "gain_configuration_rom_read": (0x5DF6, 0x5DFE),
    "gain_configuration_selection": (0x5E72, 0x5EB8),
    "starting_coolant_snapshot": (0x73F8, 0x742E),
    "start_counter_reset": (0x74F6, 0x7512),
    "start_gain_timers_setup": (0x7A46, 0x7ABC),
    "start_gain_timers_primary_callback": (0x42F8, 0x4306),
    "start_gain_timers_secondary_callback": (0x4A44, 0x4A4C),
    "rpm_error_producer": (0x9F64, 0xA060),
    "learned_additive_producer": (0xBDF4, 0xBEC8),
    "throttle_sample_qualifier": (0xC840, 0xC888),
    "alternate_MAP_source": (0xC756, 0xC782),
    "mode_selection_and_timer_callbacks": (0xCAB8, 0xCC1E),
    "closed_throttle_hysteresis": (0xCDD2, 0xCE06),
    "closed_throttle_mode_selection": (0xD042, 0xD0AA),
    "fuel_events_enqueue": (0x15038, 0x15098),
    "fuel_event_caller": (0x15160, 0x151F2),
    "full_load_additive_before_regulation_gates": (0xB4B6, 0xB4D4),
    "full_load_regulation_gate": (0xB5F6, 0xB60A),
    "lambda_gain_update_and_warm_branch": (0xB12E, 0xB13A),
    "warm_gain_sources": (0xB1C2, 0xB1FE),
    "normal_final_scale_source": (0x5F74, 0x5F84),
    "normal_off_idle_mode_selection": (0x7A1A, 0x7A24),
    "voltage_compensation_producer": (0x7C54, 0x7C70),
    "voltage_compensation_event_enqueue": (0x1751A, 0x1752C),
    "voltage_compensation_event_pointer": (0x18686, 0x1868A),
    "open_throttle_map_fallback_clear": (0xD0A2, 0xD0AA),
    "post_start_slew_coefficient": (0x15614, 0x1562C),
    "temperature_gain_updates": (0x15812, 0x158AE),
    "E000_increment": (0x1766A, 0x17682),
    "start_gain_timer_bank": (0x17882, 0x178D6),
    "slow_timers_scan": (0x178D6, 0x1792A),
    "event_callback_table": (0x186AA, 0x186B6),
    "cpu_scale_helper": (0x1C096, 0x1C0BA),
}
ANCHORS = {
    0x204A: "F2F242F7", 0x2068: "02F252FE", 0x2074: "46F3FF7F",
    0x2288: "F2F242F7", 0x22A6: "02F252FE", 0x22B2: "46F3FF7F",
    0x4118: "8A1B0200", 0x41B2: "8A1707B0", 0x41D8: "F6F4EEE0",
    0x4266: "9A0B0DA0", 0x444E: "9A095B10", 0x4500: "F6F5F4E0",
    0x456C: "9A171910", 0x4584: "DA01A8C3", 0x45A6: "F2FDFEE0",
    0x45BC: "D4D71A00", 0x45CA: "D4D71400", 0x45E8: "DA0160C1",
    0x461E: "42F42602", 0x46B2: "F6F442F7", 0x46D2: "F6F424E1",
    0x46EE: "42F4BA03", 0x471C: "F6F442F7", 0x4742: "F6F442F7",
    0x484A: "9A1B0760", 0x4860: "9A0B0740", 0x4C90: "9A141530",
    0x4CC2: "DA01DEC3", 0x4D1C: "8A091E20", 0x4D80: "DA01DEC3",
    0x42FA: "F68EFAF6", 0x4A44: "6E1B", 0x7504: "F68EF4E0",
    0x7A78: "F6F402F7", 0x7A98: "F6F4FAF6", 0x7AB8: "F68E00E0",
    0x9F76: "22F502E0", 0xA038: "F6F40CE0", 0xC772: "F6F41AE0",
    0xC844: "4F11", 0xCB32: "F6F526F7", 0xCB48: "F6F426F7",
    0xCB56: "F68E26F7", 0xCB60: "AE0B", 0xCC08: "AF0B",
    0xCC10: "74F42EE1", 0xCDE8: "0F1A", 0xCE02: "0E1A",
    0x151B4: "9A111540", 0x151DE: "4E11", 0x151EA: "DA001041",
    0x15628: "F6F426E1", 0x1584A: "F7F887E2", 0x158AA: "F6F4FCE0",
    0x1767E: "F6F400E0", 0x178AE: "C494F6F6", 0x17902: "C49418F7",
    0x185FE: "444A0000", 0x1860E: "F8420000", 0x1864C: "0CCC0000", 0x18658: "FCCB0000",
    0x186AA: "60510100", 0x186B2: "42440000", 0x186CE: "40C80000",
    0x5F7C: "F3F89B00F7F89CF6", 0x7A1E: "0A093F080A0B0703",
    0x7C60: "E6FC5210DA01A8C3C0845C34F6F446F7",
    0xB4C4: "DA00F4BD", 0xB5FE: "8A0B04A0", 0xB138: "3D44", 0xB1D0: "C4491C00",
    0xB1F8: "C4491A00", 0xD0A6: "BE17", 0x17522: "E188", 0x18686: "547C0000",
}


@dataclass
class FullLoad:
    pending: int = 0
    hold: int = 0
    latch: int = 0
    active: bool = False
    sensor_limit_request: bool = False

    def qualify(self, branch):
        if branch in ("CB50", "CB60"):
            self.active = False
            self.hold = 0
        if branch == "CB50":
            self.pending = self.latch = 0
        if branch == "CB2A" and self.latch != 12:
            self.pending, self.latch = 110, 12
        if branch == "CB3C" and self.latch == 0:
            self.pending, self.latch = 1, 11

    def bank_tick(self):
        # F720 index 4 is processed before F726 index 7.
        if self.hold:
            self.hold -= 1
            self.sensor_limit_request |= self.hold == 0
        if self.pending:
            self.pending -= 1
            if self.pending == 0:
                if not self.active:
                    self.hold = 255
                self.active = True


def sat_u16(value):
    return min(65535, max(0, value))


def sat_s16(value):
    return min(32767, max(-32768, value))


def signed_scale(value, factor, divisor):
    return (-1 if value < 0 else 1) * (abs(value) * factor // divisor)


def normal_fuel(base, e291, learned, live, air_term, additive, setup,
                history, pressure_term, ramp, alternative, transient, start_term,
                f69c, voltage, minimum, previous=0, smoothing=0):
    e0f0 = sat_u16(base * e291 // 128)
    e146 = sat_u16(live + air_term - 32768)
    e144 = (learned >> 4) + (e146 >> 4)
    e0ec = sat_u16(sat_u16(setup // 2 + history) + 8 * pressure_term)
    e0ec = sat_u16(e0ec + (ramp // 2 if alternative is None else 8 * (alternative - 128)))
    before_gain = sat_u16(sat_u16(e0f0 * e144 // 4096) + additive)
    e0e6 = sat_u16(before_gain * e0ec // 2048)
    e0e6 = sat_u16(e0e6 + sat_s16(transient + start_term))
    e0e6 = max(minimum, sat_u16(e0e6 * f69c // 128))
    e0e8 = sat_u16(e0e6 + signed_scale(sat_s16(e0e6 - previous), smoothing, 256))
    return {"E0F0": e0f0, "E144": e144, "before_gain": before_gain, "G": e0ec,
            "E0E6": e0e6, "E0E8": e0e8, "F742_before_E124": sat_u16(e0e8 + voltage)}


def slew_compare(target, stored, step, threshold, enabled):
    if not enabled or stored == 0 or abs(target - stored) <= threshold:
        return target, 0
    if stored > target:
        candidate = sat_u16(stored - step)
        return (candidate, candidate) if candidate >= target else (target, 0)
    candidate = sat_u16(stored + step)
    return (candidate, candidate) if candidate <= target else (target, 0)


def steady_full_load_example(rom):
    rpm, angle, pressure, reference_pressure = 4000, 160, 184, 184
    coolant, intake, voltage = 171, 104, 138
    learned, additive_state, neutral = 0x8800, 0x805E, 0x8000
    run_counter = 10000
    rpm_bin = rpm >> 5

    def curve(address, axis, axis_width, value):
        nodes = read_axis(rom, axis, axis_width)
        return interpolate(value, nodes, read_cells(rom, address, len(nodes), 1, 1))

    def grid(address, axis_x, axis_x_width, axis_y, cell_width, x, y):
        nodes_x = read_axis(rom, axis_x, axis_x_width)
        nodes_y = read_axis(rom, axis_y, 1)
        columns = len(nodes_y)
        cells = read_cells(rom, address, columns, len(nodes_x), cell_width)
        rows = [interpolate(y, nodes_y, cells[i:i + columns]) for i in range(0, len(cells), columns)]
        return interpolate(x, nodes_x, rows)

    state = FullLoad()
    branch = cab8_path(rom, rpm, angle, coolant, run_counter, False, False)
    state.qualify(branch)
    assert branch == "CB3C" and state.pending == 1
    state.bank_tick()
    assert state.active
    load_cell = curve(0x0C50, 0x099A, 2, rpm)
    target = load_cell * 16
    model_ramp = [0]
    ramp_step = raw_value(rom, 0x10278, 2)
    assert ramp_step == 82
    while model_ramp[-1] < target:
        model_ramp.append(min(target, model_ramp[-1] + ramp_step))

    base = grid(0x1EAC, 0x099A, 2, 0x07A1, 2, rpm, pressure)
    temp_weight = curve(0x104A, 0x07B2, 1, intake)
    pressure_cell = grid(0x1448, 0x08A8, 1, 0x08B1, 1, reference_pressure, pressure)
    pressure_weight = curve(0x12BA, 0x082E, 1, rpm_bin)
    pressure_term = pressure_cell * pressure_weight // 256
    voltage_cell = curve(0x1052, 0x05EC, 1, voltage)
    f746 = voltage_cell << 3
    rpm_reference = raw_value(rom, 0x10210, 2)
    additive = signed_scale(additive_state - neutral, rpm_reference, rpm)
    assert coolant >= rom[0x10116] and rpm >= rpm_reference and additive == 32

    def intake_gain(previous):
        e1ee = previous * rpm_bin // 256
        temp_cell = grid(0x14D4, 0x0B58, 2, 0x08C3, 1, e1ee, abs(coolant - intake))
        e122 = intake + temp_cell * (temp_weight + 128) // 256 + rom[0x101A5]
        e291 = min(255, 256 * (rom[0x10193] + 364) // (2 * (e122 + 364)))
        return {"E1EE": e1ee, "v114D4": temp_cell, "E122": e122, "E291": e291}

    scale = intake_gain(base)["E291"]
    gain = intake_gain(base * scale // 128)
    assert gain["E291"] == scale == 117
    pulse = normal_fuel(base, scale, learned, neutral, neutral, additive, 4096,
                        0, pressure_term, target, None, 0, 0, rom[0x1009B],
                        f746, raw_value(rom, 0x10226, 2), smoothing=rom[0x10194])
    assert pulse["E0F0"] * rpm_bin // 256 == gain["E1EE"]
    assert pressure_term == 0 and f746 == 144 and pulse["E144"] == 4224
    t1 = 0xFF00
    counts = pulse["F742_before_E124"]
    # FD12.2 is clear, and no F756 addition is enabled in the compare branch.
    return {
        "inputs": {"rpm": rpm, "E275": angle, "E258": pressure, "E25A": reference_pressure, "E000": run_counter,
                   "E253": coolant, "E254": intake, "E252": voltage,
                   "E13A": additive_state, "E142": learned, "E130": neutral, "E1B2": neutral,
                   "E0F2": 0, "E100": 0, "E10C": 0, "E0EC_setup": 4096, "F69C": rom[0x1009B]},
        "mode": {"FD12.1": 0, "FD12.2": 0, "FD16&7": 3, "FD2E.1": 0, "FD2E.11": 0,
                 "FD34.0": 0, "FD36.15": 0, "FD36.6": 0, "FD16.4": 0,
                 "lambda_adaptation_object": "E12A", "F756_add_enabled": False},
        "CAB8_branch": branch, "v10C50": load_cell, "E0FE_ramp": model_ramp, "E0EE": base,
        "v1104A": temp_weight, **gain, "v11448": pressure_cell, "v112BA": pressure_weight,
        "E13E": additive, "v11052": voltage_cell, "F746": f746, **pulse,
        "F742_final_model": counts, "nominal_us_if_T1_4us": counts * 4,
        "sample_T1_read": f"{t1:04X}", "computed_compare": f"{(t1 + counts) & 0xFFFF:04X}",
    }


def verify_models(rom):
    remaining = []
    for branch, count in (("CB3C", 1), ("CB2A", 110)):
        for phase in range(1, 201):
            state = FullLoad()
            state.qualify(branch)
            for tick_number in range(1, count + 1):
                state.bank_tick()
                assert state.active == (tick_number == count)
            assert state.hold == 255 and state.pending == 0
            remaining.append(phase + 200 * (count - 1))

    state = FullLoad()
    state.qualify("CB3C")
    state.qualify("CB2A")
    state.qualify("CB3C")
    assert (state.pending, state.latch) == (110, 12)
    state.qualify("CB50")
    state.bank_tick()
    assert state == FullLoad()
    state.qualify("CB3C")
    state.qualify("CB60")
    assert (state.pending, state.latch, state.active) == (1, 11, False)
    state.bank_tick()
    assert state.active and state.hold == 255
    state.qualify("CB60")
    state.qualify("CB3C")
    assert (state.pending, state.latch, state.active) == (0, 11, False)
    state.qualify("CB50")
    state.qualify("CB3C")
    state.bank_tick()
    for _ in range(255):
        state.bank_tick()
    assert state.active and state.hold == 0 and state.sensor_limit_request

    assert cab8_path(rom, 4000, 148, 157, 0, False, False) == "CB50"
    assert cab8_path(rom, 4000, 149, 157, 0, False, False) == "CB3C"
    assert cab8_path(rom, 5216, 144, 157, 0, False, False) == "CB3C"
    slew_threshold = raw_value(rom, 0x103BA, 2)
    assert slew_threshold == 2500
    for b in (288, 400, 800, 65534, 65535):
        for a in range(0x10000):
            assert slew_compare(b, a, 65535, slew_threshold, True)[0] == b
    assert slew_compare(5000, 7500, 200, slew_threshold, True) == (5000, 0)
    assert slew_compare(5000, 7501, 200, slew_threshold, True) == (7301, 7301)
    assert slew_compare(5000, 2499, 200, slew_threshold, True) == (2699, 2699)
    for coolant in range(256):
        first = discrete(rom[0x1061F:0x10627],
                         [raw_value(rom, address, 2) for address in range(0x11AF2, 0x11B02, 2)], coolant)
        second = discrete(rom[0x108A0:0x108A8],
                          [raw_value(rom, address, 2) for address in range(0x12468, 0x12478, 2)], coolant)
        assert (min(first, second) if first else 0) == (
            800 if 88 <= coolant < 107 else 500 if 107 <= coolant < 111 else 0)
    return {"short_loaded_phase_range_in_base_ticks": [min(remaining[:200]), max(remaining[:200])],
            "long_loaded_phase_range_in_base_ticks": [min(remaining[200:]), max(remaining[200:])],
            "phase_cases": len(remaining), "slew_cases": 5 * 65536 + 3, "paired_timer_cases": 256}


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images[REF]
    spans = {}
    for name, (start, stop) in RANGES.items():
        raw = reference[start:stop]
        assert all(image[start:stop] == raw for key, image in images.items() if key != OWN), name
        missing = [fmt(address) for address, expected in enumerate(raw, start)
                   if images[OWN][address] != expected]
        assert all(images[OWN][int(address, 16)] == 0xFF for address in missing), name
        spans[name] = {"range_exclusive": [fmt(start), fmt(stop)], "own_missing_offsets": missing,
                       "reference_sha256": hashlib.sha256(raw).hexdigest()}
    for offset, raw in ANCHORS.items():
        assert reference[offset:offset + len(bytes.fromhex(raw))] == bytes.fromhex(raw), fmt(offset)

    inventory = {row["offset"]: row for row in json.loads(
        (OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    tables = {}
    for address in TABLES:
        row = inventory[address]
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        width = 2 if row["encoding"] == "u16le" else 1
        tables[address] = {key: [raw_value(image, offset, width) for offset in range(start, stop, width)]
                           for key, image in images.items()}
        assert (len({tuple(values) for values in tables[address].values()}) > 1) == (address == "12498")
    for address, value in (("10CF0", 128), ("10CF8", 128), ("10E4C", 0), ("10D6B", 128),
                           ("112C2", 0), ("1214C", 3686), ("12580", 65535)):
        assert set(tables[address][REF]) == {value}

    constants = {fmt(address): {key: raw_value(image, address, width) for key, image in images.items()}
                 for address, width in ((0x1004F, 1), (0x1018C, 1), (0x1018D, 1), (0x10194, 1),
                                       (0x101E3, 1), (0x10210, 2), (0x1021E, 2), (0x10220, 2),
                                       (0x10226, 2), (0x10278, 2), (0x103BA, 2))}
    expected = normal_fuel(1000, 128, 32768, 32768, 32768, 0, 4096, 0, 0, 368, None,
                           0, 0, 128, 0, 288)
    assert expected["F742_before_E124"] == 1089
    examples = {}
    rpm_axis = axis_words(reference, 0x1099A)
    pressure_axis = reference[0x107A2:0x107B2]
    offset = 0x11EAC + 2 * (16 * rpm_axis.index(4000) + pressure_axis.index(184))
    for key, image in images.items():
        base = raw_value(image, offset, 2)
        ramp = 16 * image[0x10C50 + rpm_axis.index(4000)]
        examples[key] = {}
        for case, (learned, additive) in {"neutral": (32768, 0), "illustrative": (0x8800, 32)}.items():
            examples[key][case] = {"base": base, "ramp": ramp, "additive": additive, **normal_fuel(
                base, 128, learned, 32768, 32768, additive, 4096, 0, 0, ramp, None, 0, 0, 128, 0, 288)}

    steady = {key: steady_full_load_example(image) for key, image in images.items()}
    assert steady[OWN] == steady[REF] == steady["AC4329"]
    assert steady[OWN]["F742_final_model"] == 2127 and steady[OWN]["computed_compare"] == "074F"
    assert steady["TUN_5WP4352"]["F742_final_model"] == 2292
    report = {"source_sha256": source_hashes, "code_ranges": spans,
              "instruction_and_pointer_anchors": {fmt(address): raw for address, raw in ANCHORS.items()},
              "tables": tables, "constants": constants, "model_cases": verify_models(reference),
              "synthetic_4000_rpm_92kpa": examples, "warm_steady_full_load_model": steady}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(spans)} code spans, {len(ANCHORS)} anchors and {len(tables)} tables.")
    print(json.dumps({"models": report["model_cases"], "examples": examples, "warm_steady_4326": steady[OWN]}))


if __name__ == "__main__":
    main()
