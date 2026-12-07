from __future__ import annotations

import csv
import hashlib
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCES_DIR = PROJECT_ROOT / "02_Stazene_podklady"
OUTPUT_DIR = PROJECT_ROOT / "03_Analyzy" / "50TUN"

STOCK_PATH = SOURCES_DIR / "OKSkodn___S.4326"
TUNE_PATH = (
    SOURCES_DIR
    / "felda50mpi_898_7z"
    / "Felda50MPI"
    / "50.TUN"
)

RPM_AXIS = 0x1099A
LOAD_AXIS = 0x107A1
MAIN_MAP = 0x11EAC
MAIN_MAP_ROWS = 16
MAIN_MAP_COLUMNS = 16


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def axis8(data: bytes, address: int) -> list[int]:
    count = data[address]
    return list(data[address + 1 : address + 1 + count])


def axis16(data: bytes, address: int) -> list[int]:
    count = int.from_bytes(data[address : address + 2], "little")
    start = address + 2
    return [
        int.from_bytes(data[start + 2 * index : start + 2 * index + 2], "little")
        for index in range(count)
    ]


def u16(data: bytes, address: int) -> int:
    return int.from_bytes(data[address : address + 2], "little")


def write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stock = STOCK_PATH.read_bytes()
    tune = TUNE_PATH.read_bytes()

    if len(stock) != 0x20000 or len(tune) != 0x20000:
        raise RuntimeError("Both EPROM images must be exactly 128 KiB")
    if stock[0:4] != bytes.fromhex("FA 01 98 7A"):
        raise RuntimeError("Unexpected C167 reset vector")

    # Confirm the code path that selects the RPM axis, load axis and the
    # 16-bit bilinear table at direct address 0x1EAC.
    expected_code = {
        0x041A6: bytes.fromhex("E6 FC 9A 09"),
        0x041B6: bytes.fromhex("E6 FC A1 07"),
        0x041D0: bytes.fromhex("E6 FC AC 1E"),
        0x041D4: bytes.fromhex("DA 01 2C C4"),
        0x0AEFC: bytes.fromhex("F3 F8 DB 00"),
        0x0AFB6: bytes.fromhex("43 F8 E1 00"),
    }
    for address, expected in expected_code.items():
        if stock[address : address + len(expected)] != expected:
            raise RuntimeError(f"Unexpected code at 0x{address:05X}")

    rpm_axis = axis16(stock, RPM_AXIS)
    load_axis = axis8(stock, LOAD_AXIS)
    if len(rpm_axis) != MAIN_MAP_ROWS or len(load_axis) != MAIN_MAP_COLUMNS:
        raise RuntimeError("Unexpected dimensions of the main RPM/load map")

    map_rows: list[list[object]] = []
    changed_main: list[dict[str, object]] = []
    for row, rpm in enumerate(rpm_axis):
        for column, load in enumerate(load_axis):
            address = MAIN_MAP + 2 * (row * MAIN_MAP_COLUMNS + column)
            stock_value = u16(stock, address)
            tune_value = u16(tune, address)
            delta = tune_value - stock_value
            percent = 0.0 if stock_value == 0 else delta / stock_value * 100.0
            changed = stock_value != tune_value
            map_rows.append(
                [
                    f"0x{address:05X}",
                    row,
                    column,
                    rpm,
                    load,
                    stock_value,
                    tune_value,
                    delta,
                    round(percent, 3),
                    int(changed),
                ]
            )
            if changed:
                changed_main.append(
                    {
                        "address": address,
                        "rpm": rpm,
                        "load": load,
                        "stock": stock_value,
                        "tune": tune_value,
                        "percent": percent,
                    }
                )

    if len(changed_main) != 36:
        raise RuntimeError(
            f"Expected 36 changed cells in the main map, found {len(changed_main)}"
        )

    write_csv(
        OUTPUT_DIR / "analyza_50TUN_hlavni_mapa.csv",
        [
            "address",
            "row",
            "column",
            "rpm",
            "load_raw",
            "stock",
            "50TUN",
            "delta",
            "change_percent",
            "changed",
        ],
        map_rows,
    )

    full_load_rows: list[list[object]] = []
    for row, rpm in enumerate(rpm_axis):
        address = MAIN_MAP + 2 * (row * MAIN_MAP_COLUMNS + MAIN_MAP_COLUMNS - 1)
        stock_value = u16(stock, address)
        tune_value = u16(tune, address)
        percent = 0.0 if stock_value == 0 else (tune_value / stock_value - 1.0) * 100
        full_load_rows.append(
            [
                rpm,
                load_axis[-1],
                stock_value,
                tune_value,
                tune_value - stock_value,
                round(percent, 3),
            ]
        )

    write_csv(
        OUTPUT_DIR / "emulace_50TUN_vysoke_zatizeni.csv",
        [
            "rpm",
            "load_raw",
            "stock",
            "50TUN",
            "delta",
            "change_percent",
        ],
        full_load_rows,
    )

    detail_rows: list[list[object]] = []

    rpm_correction_axis = axis16(stock, 0x1099A)
    for index, rpm in enumerate(rpm_correction_axis):
        address = 0x10C50 + index
        if stock[address] != tune[address]:
            detail_rows.append(
                [
                    "rpm_correction_1d",
                    f"0x{address:05X}",
                    rpm,
                    "",
                    stock[address],
                    tune[address],
                    tune[address] - stock[address],
                    "output is shifted left by 4 in code",
                ]
            )

    filtered_rpm_axis = [value * 32 for value in axis8(stock, 0x106EB)]
    for index, rpm in enumerate(filtered_rpm_axis):
        address = 0x11DA8 + 2 * index
        stock_value = u16(stock, address)
        tune_value = u16(tune, address)
        if stock_value != tune_value:
            detail_rows.append(
                [
                    "rpm_event_threshold_16bit",
                    f"0x{address:05X}",
                    rpm,
                    "",
                    stock_value,
                    tune_value,
                    tune_value - stock_value,
                    "active RPM-indexed scheduling/threshold table",
                ]
            )

    event_rpm_axis = [value * 32 for value in axis8(stock, 0x10932)]
    event_load_axis = axis8(stock, 0x10943)
    for name, base in [("event_map_A", 0x11950), ("event_map_B", 0x11990)]:
        for row, rpm in enumerate(event_rpm_axis):
            for column, load in enumerate(event_load_axis):
                address = base + row * len(event_load_axis) + column
                if stock[address] != tune[address]:
                    detail_rows.append(
                        [
                            name,
                            f"0x{address:05X}",
                            rpm,
                            load,
                            stock[address],
                            tune[address],
                            tune[address] - stock[address],
                            "high-RPM engine-event timing/scheduling map",
                        ]
                    )

    transient_rpm_axis = [value * 32 for value in axis8(stock, 0x106A2)]
    for name, base in [("rpm_transition_A", 0x10DC1), ("rpm_transition_B", 0x10DD1)]:
        for index, rpm in enumerate(transient_rpm_axis):
            address = base + index
            if stock[address] != tune[address]:
                detail_rows.append(
                    [
                        name,
                        f"0x{address:05X}",
                        rpm,
                        "",
                        stock[address],
                        tune[address],
                        tune[address] - stock[address],
                        "RPM transition/event-control table",
                    ]
                )

    write_csv(
        OUTPUT_DIR / "analyza_50TUN_dalsi_mapy.csv",
        [
            "region",
            "address",
            "rpm",
            "load_raw",
            "stock",
            "50TUN",
            "delta",
            "interpretation",
        ],
        detail_rows,
    )

    limiter_rows = [
        ["lower_threshold", "0x100DB", stock[0x100DB] * 32, tune[0x100DB] * 32],
        ["upper_threshold", "0x100E1", stock[0x100E1] * 32, tune[0x100E1] * 32],
    ]
    write_csv(
        OUTPUT_DIR / "analyza_50TUN_omezovac.csv",
        ["threshold", "address", "stock_rpm", "50TUN_rpm"],
        limiter_rows,
    )

    ignition_equal = stock[0x111BA:0x112BA] == tune[0x111BA:0x112BA]
    peak = max(changed_main, key=lambda item: float(item["percent"]))
    first = min(changed_main, key=lambda item: int(item["rpm"]))

    report = f"""C167 software analysis - 50.TUN versus stock OK4326
======================================================

Input files
-----------
Stock: {STOCK_PATH.name}
SHA256: {sha256(stock)}

Tune: {TUNE_PATH.name}
SHA256: {sha256(tune)}

Confirmed main map
------------------
- Code 0x041A6 selects the 16-bit RPM axis at EPROM 0x1099A.
- Code 0x041B6 selects the 8-bit load axis at EPROM 0x107A1.
- Code 0x041D0 selects a 16x16 little-endian map at EPROM 0x11EAC.
- Code 0x041D4 calls the 16-bit bilinear interpolation routine 01:C42C.
- Map range: 0x11EAC-0x120AB.
- RPM axis: {rpm_axis}
- Raw load axis: {load_axis}
- Changed cells: {len(changed_main)} of 256.
- First changed RPM row: {first["rpm"]} RPM.
- Peak change: {float(peak["percent"]):.2f}% at {peak["rpm"]} RPM,
  raw load {peak["load"]}.

High-load progression
---------------------
- 3168 RPM: about +2.0%
- 3488 RPM: about +4.0%
- 4000 RPM: about +6.1%
- 4448 RPM: about +8.2%
- 5216 RPM: about +10.4%
- 5856 RPM: about +12.7%

Other confirmed changes
-----------------------
- RPM correction at 0x10C50 rises from the stock value 23 to as much as 31
  above roughly 2144 RPM. Its result is shifted left by four in code.
- The RPM limiter thresholds at 0x100DB/0x100E1 move from approximately
  6016/6208 RPM to 6304/6336 RPM.
- Two 16x4 event scheduling maps at 0x11950 and 0x11990 are raised by
  2 raw counts at 4704 RPM and by 3 counts at 5408 RPM.
- The 16-bit RPM-indexed table at 0x11DA8 is strongly reshaped above
  roughly 3136 RPM. Its exact physical unit is not yet proven.
- The stock primary 256-byte ignition table at 0x111BA is
  {"unchanged" if ignition_equal else "changed"}.

Performance conclusion
----------------------
- 50.TUN is a real calibration change, not merely a renamed stock image.
- The strongest change is in a confirmed RPM/load map in the high-load,
  high-RPM corner. Its surrounding arithmetic is consistent with the main
  fuel/load calculation, but the final engineering unit is not documented.
- A +12.7% map value does not mean +12.7% power. It may command more fuel,
  alter calculated load, or compensate another model term.
- Exact kW cannot be calculated without measured AFR, ignition angle,
  airflow and a dynamometer run. On an otherwise stock naturally aspirated
  1.3 MPI, a realistic expectation is only a low single-digit kW gain;
  roughly 2-5 kW is plausible if the calibration and engine are healthy.
- The data does not support a guaranteed power figure. Excess enrichment
  can also produce no gain or reduce power.
"""
    (OUTPUT_DIR / "analyza_c167_50TUN_report.txt").write_text(
        report, encoding="ascii"
    )
    print(report)


if __name__ == "__main__":
    main()
