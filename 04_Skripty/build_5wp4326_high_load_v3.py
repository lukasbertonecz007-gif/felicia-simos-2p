"""Build a bounded high-load fuel comparison image for 5WP4326."""

import json

from build_5wp4326_wot_fuel_v1 import (
    EXPECTED_OUTPUT_SHA256 as V1_SHA256, OUT as V1,
    differing_offsets, stored_crc, verify_crc,
)
from build_5wp4326_wot_fuel_v2 import OUT as V2, V2_SHA256
from inventory_calibration_2026_12_03 import CATALOG, ROOT, load_inputs
from verify_c166_crc_2026_10_24 import CRC_WORD_OFFSET, sha256
from verify_full_load_exit_fuel_2026_12_04 import steady_full_load_example
from verify_transient_e102_2026_12_04 import interpolate, read_axis, read_cells


TABLE = 0x1EAC
RPM_AXIS = 0x099A
PRESSURE_AXIS = 0x07A1
OUT = ROOT / "07_Testy_programatoru/5WP4326_WOT_V3/5WP4326_HIGH_LOAD_FUEL_V3_TEST.BIN"
V3_SHA256 = "bfc9ea9e417cdd61b6a832918dbfc59bde6d7d86f999e017cb54512cb6c21898"


def verify_interpolation(rpms, pressures, stock_cells, adjusted_cells):
    columns = len(pressures)
    starts = range(0, len(stock_cells), columns)
    # Inputs beyond the end nodes clamp to the same endpoints.
    rpm_inputs = range(rpms[0], rpms[-1] + 1)
    greatest_percent = 0
    points = 0
    for pressure in range(256):
        baseline = [interpolate(pressure, pressures, stock_cells[i:i + columns]) for i in starts]
        adjusted = [interpolate(pressure, pressures, adjusted_cells[i:i + columns]) for i in starts]
        for rpm in rpm_inputs:
            old = interpolate(rpm, rpms, baseline)
            new = interpolate(rpm, rpms, adjusted)
            assert new >= old
            if rpm <= 2880 or pressure <= 172:
                assert new == old
            greatest_percent = max(greatest_percent, 100 * (new - old) / old)
            points += 1
    return points, greatest_percent


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    images, source_hashes = load_inputs(catalog)
    stock, donor = images["OK4326"], images["TUN_5WP4352"]
    v1, v2 = V1.read_bytes(), V2.read_bytes()
    assert sha256(v1) == V1_SHA256 and sha256(v2) == V2_SHA256
    assert all(verify_crc(rom) == stored_crc(rom) for rom in (stock, donor, v1, v2))

    rpms = read_axis(stock, RPM_AXIS, 2)
    pressures = read_axis(stock, PRESSURE_AXIS, 1)
    assert rpms == read_axis(donor, RPM_AXIS, 2) and len(rpms) == 16
    assert pressures == read_axis(donor, PRESSURE_AXIS, 1) and len(pressures) == 16
    columns = len(pressures)
    stock_cells = read_cells(stock, TABLE, columns, len(rpms), 2)
    donor_cells = read_cells(donor, TABLE, columns, len(rpms), 2)
    assert read_cells(v2, TABLE, columns, len(rpms), 2) == stock_cells

    image = bytearray(v2)
    changed_cells = 0
    allowed = {CRC_WORD_OFFSET, CRC_WORD_OFFSET + 1}
    for row, rpm in enumerate(rpms):
        for column, pressure in enumerate(pressures):
            if rpm < 3168 or pressure < 184:
                continue
            index = row * columns + column
            original = stock_cells[index]
            addition = min((donor_cells[index] - original) // 2, original // 20)
            assert addition > 0
            address = 0x10000 + TABLE + 2 * index
            image[address:address + 2] = (original + addition).to_bytes(2, "little")
            allowed.update((address, address + 1))
            changed_cells += 1
    assert changed_cells == 18

    image[CRC_WORD_OFFSET:CRC_WORD_OFFSET + 2] = verify_crc(image).to_bytes(2, "little")
    image = bytes(image)
    changed = differing_offsets(v2, image)
    assert len(changed) == 24 and changed <= allowed
    assert sha256(image) == V3_SHA256 and stored_crc(image) == verify_crc(image) == 0x878B

    adjusted = read_cells(image, TABLE, columns, len(rpms), 2)
    cases, max_percent = verify_interpolation(rpms, pressures, stock_cells, adjusted)
    assert max_percent <= 5.1
    pulse_counts = [
        steady_full_load_example(rom)["F742_final_model"] for rom in (stock, v1, v2, image)
    ]
    assert pulse_counts == [2127, 2148, 2170, 2230]

    OUT.parent.mkdir(exist_ok=True)
    try:
        with OUT.open("xb") as file:
            file.write(image)
    except FileExistsError:
        if OUT.read_bytes() != image:
            raise
    saved = OUT.read_bytes()
    assert saved == image and stored_crc(saved) == verify_crc(saved)
    assert V1.read_bytes() == v1 and V2.read_bytes() == v2
    assert load_inputs(catalog)[1] == source_hashes
    print(json.dumps({
        "size_bytes": len(saved),
        "sha256": sha256(saved),
        "crc_4326": f"{stored_crc(saved):04X}",
        "changed_cells": changed_cells,
        "changed_bytes_from_V2_including_crc": len(changed),
        "interpolation_cases": cases,
        "largest_interpolated_base_change_pct": round(max_percent, 5),
        "model_F742_counts_at_4000_rpm_92kpa_stock_V1_V2_V3": pulse_counts,
    }, indent=2))


if __name__ == "__main__":
    main()
