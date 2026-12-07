from __future__ import annotations

import csv
import hashlib
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DUMPS_DIR = PROJECT_ROOT / "01_Originalni_dumpy"
SOURCES_DIR = PROJECT_ROOT / "02_Stazene_podklady"
OUTPUT_DIR = PROJECT_ROOT / "03_Analyzy" / "5WP4329"


def find_one(directory: Path, pattern: str) -> Path:
    matches = list(directory.rglob(pattern))
    if len(matches) != 1:
        raise RuntimeError(f"Expected one match for {pattern!r}, found: {matches}")
    return matches[0]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def axis8(data: bytes, address: int) -> list[int]:
    count = data[address]
    return list(data[address + 1 : address + 1 + count])


def axis16(data: bytes, address: int) -> list[int]:
    count = int.from_bytes(data[address : address + 2], "little")
    start = address + 2
    return [
        int.from_bytes(data[start + 2 * i : start + 2 * i + 2], "little")
        for i in range(count)
    ]


def bracket(value: float, axis: list[float]) -> tuple[int, int, float]:
    if value <= axis[0]:
        return 0, 0, 0.0
    if value >= axis[-1]:
        last = len(axis) - 1
        return last, last, 0.0

    for index in range(len(axis) - 1):
        low = axis[index]
        high = axis[index + 1]
        if low <= value <= high:
            fraction = (value - low) / (high - low)
            return index, index + 1, fraction

    raise ValueError(f"Value {value} is outside axis {axis}")


def interpolate_1d(value: float, axis: list[float], table: list[int]) -> float:
    low, high, fraction = bracket(value, axis)
    if low == high:
        return float(table[low])
    return table[low] + (table[high] - table[low]) * fraction


def interpolate_2d(
    x: float,
    y: float,
    x_axis: list[float],
    y_axis: list[float],
    table: list[list[int]],
) -> float:
    x0, x1, xf = bracket(x, x_axis)
    y0, y1, yf = bracket(y, y_axis)

    lower = table[x0][y0] + (table[x0][y1] - table[x0][y0]) * yf
    upper = table[x1][y0] + (table[x1][y1] - table[x1][y0]) * yf
    return lower + (upper - lower) * xf


def coolant_raw_to_celsius(raw: float) -> float:
    # Simos diagnostic scaling confirmed by the workshop manual:
    # raw 170 -> about 80 C, raw 218 -> about 115 C.
    return raw * 0.75 - 48.0


def celsius_to_coolant_raw(celsius: float) -> float:
    return (celsius + 48.0) / 0.75


def matrix(data: bytes, address: int, rows: int, columns: int) -> list[list[int]]:
    values = list(data[address : address + rows * columns])
    return [values[row * columns : (row + 1) * columns] for row in range(rows)]


def write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ac_path = find_one(
        DUMPS_DIR, "AM27C010@PLCC32(1.3MPI 50kw)*(5WP4329 06)*.BIN"
    )
    ok_path = find_one(SOURCES_DIR, "OKSkodn___S.4326")
    ac = ac_path.read_bytes()
    ok = ok_path.read_bytes()

    if len(ac) != 0x20000 or len(ok) != 0x20000:
        raise RuntimeError("Both EPROM dumps must be exactly 128 KiB")

    if ac[0:4] != bytes.fromhex("FA 01 98 7A"):
        raise RuntimeError("Unexpected reset vector; C167 layout was not found")
    if ac[0x17A9E : 0x17AAA] != bytes.fromhex(
        "E6 00 04 00 E6 01 05 00 E6 02 06 00"
    ):
        raise RuntimeError("Unexpected DPP0/DPP1/DPP2 initialization")

    # 0x10D31 is selected by code at 0x09730. E24E is RPM / 32.
    rpm_axis_1d = [value * 32 for value in axis8(ac, 0x10652)]
    ac_rpm_table = list(ac[0x10D31 : 0x10D35])
    ok_rpm_table = list(ok[0x10D31 : 0x10D35])

    rpm_rows: list[list[object]] = []
    for rpm in [800, 1200, 1500, 2000, 2500, 3000, 3200, 4000, 4900, 6000]:
        ac_value = interpolate_1d(rpm, rpm_axis_1d, ac_rpm_table) * 4.0
        ok_value = interpolate_1d(rpm, rpm_axis_1d, ok_rpm_table) * 4.0
        rpm_rows.append(
            [rpm, round(ok_value, 2), round(ac_value, 2), round(ac_value - ok_value, 2)]
        )

    write_csv(
        OUTPUT_DIR / "emulace_5WP4329_rpm_tabulka.csv",
        ["rpm", "OK4326_output_x4", "AC4329_output_x4", "delta"],
        rpm_rows,
    )

    # 0x10D35 is selected by code at 0x09408. The result is a Q8 multiplier:
    # corrected_value = base_value * map_value / 256.
    start_rpm_axis = axis16(ac, 0x109E0)
    coolant_axis_raw = axis8(ac, 0x10661)
    coolant_axis_c = [coolant_raw_to_celsius(value) for value in coolant_axis_raw]
    ac_start_map = matrix(ac, 0x10D35, len(start_rpm_axis), len(coolant_axis_raw))
    ok_start_map = matrix(ok, 0x10D35, len(start_rpm_axis), len(coolant_axis_raw))

    start_rows: list[list[object]] = []
    for rpm in [208, 300, 420, 600, 760, 800, 890, 1000]:
        for temperature in [-30, -15, 0, 20, 40, 60, 85, 110]:
            raw_temperature = celsius_to_coolant_raw(temperature)
            ok_value = interpolate_2d(
                rpm,
                raw_temperature,
                start_rpm_axis,
                coolant_axis_raw,
                ok_start_map,
            )
            ac_value = interpolate_2d(
                rpm,
                raw_temperature,
                start_rpm_axis,
                coolant_axis_raw,
                ac_start_map,
            )
            ok_factor = ok_value / 256.0
            ac_factor = ac_value / 256.0
            relative = 0.0 if ok_factor == 0 else (ac_factor / ok_factor - 1.0) * 100.0
            start_rows.append(
                [
                    rpm,
                    temperature,
                    round(ok_value, 2),
                    round(ac_value, 2),
                    round(ok_factor, 4),
                    round(ac_factor, 4),
                    round(relative, 2),
                ]
            )

    write_csv(
        OUTPUT_DIR / "emulace_5WP4329_start_volnobeh.csv",
        [
            "rpm",
            "coolant_C",
            "OK4326_raw",
            "AC4329_raw",
            "OK4326_Q8_factor",
            "AC4329_Q8_factor",
            "relative_change_percent",
        ],
        start_rows,
    )

    # 0x11570 is selected by code at 0x086FA. The code subtracts 0x80
    # from the interpolated value and adds it as a signed correction.
    correction_rpm_axis = axis16(ac, 0x10B18)
    correction_temp_raw = axis8(ac, 0x1065C)
    correction_temp_c = [
        coolant_raw_to_celsius(value) for value in correction_temp_raw
    ]
    ac_correction = matrix(
        ac, 0x11570, len(correction_rpm_axis), len(correction_temp_raw)
    )
    ok_correction = matrix(
        ok, 0x11570, len(correction_rpm_axis), len(correction_temp_raw)
    )

    correction_rows: list[list[object]] = []
    for rpm in correction_rpm_axis:
        for raw_temperature, temperature in zip(
            correction_temp_raw, correction_temp_c
        ):
            ok_value = interpolate_2d(
                rpm,
                raw_temperature,
                correction_rpm_axis,
                correction_temp_raw,
                ok_correction,
            )
            ac_value = interpolate_2d(
                rpm,
                raw_temperature,
                correction_rpm_axis,
                correction_temp_raw,
                ac_correction,
            )
            correction_rows.append(
                [
                    rpm,
                    round(temperature, 2),
                    round(ok_value - 128.0, 2),
                    round(ac_value - 128.0, 2),
                    round(ac_value - ok_value, 2),
                ]
            )

    write_csv(
        OUTPUT_DIR / "emulace_5WP4329_studena_korekce.csv",
        [
            "rpm",
            "coolant_C",
            "OK4326_signed_correction",
            "AC4329_signed_correction",
            "delta",
        ],
        correction_rows,
    )

    idle_ok = int.from_bytes(ok[0x103CC : 0x103CE], "little")
    idle_ac = int.from_bytes(ac[0x103CC : 0x103CE], "little")

    report = f"""C167 partial software analysis - 5WP4329 / 7016
=================================================

Input files
-----------
OK4326: {ok_path.name}
SHA256: {sha256(ok)}

AC4329: {ac_path.name}
SHA256: {sha256(ac)}

Processor and memory layout
---------------------------
- Reset vector: JMPS 01:7A98, physical file address 0x17A98.
- Startup code sets DPP0=4, DPP1=5 and DPP2=6.
- Direct address 0x0D31 therefore maps to EPROM address 0x10D31.

Confirmed code references
-------------------------
- Code 0x09730 selects table 0x10D31, calls the 8-bit linear
  interpolator at 01:C3A8, multiplies the result by four and stores it.
- Code 0x09408 selects the 3x8 table at 0x10D35.
- The 0x10D35 result is shifted to Q8 and multiplied with a base value:
  corrected = base * map_value / 256.
- Code 0x086FA selects the 4x4 table at 0x11570, subtracts 0x80 and
  adds the result as a signed correction.
- Code 0x0A1A0 adds the word at 0x103CC to requested RPM when coding
  flag 0x14.1 is active.

Requested idle compensation
----------------------------
- OK4326 value at 0x103CC: {idle_ok} RPM
- AC4329 value at 0x103CC: {idle_ac} RPM
- Difference: +{idle_ac - idle_ok} RPM

Identified axes
---------------
- 0x10D31 RPM axis: {rpm_axis_1d}
- 0x10D35 RPM axis: {start_rpm_axis}
- 0x10D35 coolant axis: {[round(x, 2) for x in coolant_axis_c]} C
- 0x11570 RPM axis: {correction_rpm_axis}
- 0x11570 coolant axis: {[round(x, 2) for x in correction_temp_c]} C

Limits
------
- This is a partial emulation of confirmed lookup and arithmetic paths.
- It does not emulate C167 timers, ADC, ignition outputs or the complete ECU.
- The physical meaning of every output is not yet proven, but RPM,
  coolant temperature, interpolation and idle compensation are confirmed.
"""
    (OUTPUT_DIR / "analyza_c167_5WP4329_report.txt").write_text(
        report, encoding="ascii"
    )
    print(report)


if __name__ == "__main__":
    main()
