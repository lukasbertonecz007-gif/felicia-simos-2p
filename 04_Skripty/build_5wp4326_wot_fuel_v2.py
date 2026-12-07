"""Build a fixed 5WP4326 comparison image with the 50.TUN WOT fuel curve."""

import json

from build_5wp4326_wot_fuel_v1 import (
    AXIS, EXPECTED_OUTPUT_SHA256 as V1_SHA256, OUT as V1, TABLE,
    differing_offsets, stored_crc, verify_crc,
)
from inventory_calibration_2026_12_03 import CATALOG, ROOT, load_inputs
from verify_c166_crc_2026_10_24 import CRC_WORD_OFFSET, sha256
from verify_full_load_exit_fuel_2026_12_04 import axis_words, steady_full_load_example
from verify_transient_e102_2026_12_04 import interpolate


OUT = ROOT / "07_Testy_programatoru/5WP4326_WOT_V2/5WP4326_WOT_FUEL_V2_TEST.BIN"
V2_SHA256 = "286e26a3f7e52eb4a9bf994a55139fff05b153db377ac4c5751a9a8c425dee2d"


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    images, source_hashes = load_inputs(catalog)
    stock, donor = images["OK4326"], images["TUN_5WP4352"]
    previous = V1.read_bytes()
    assert sha256(previous) == V1_SHA256
    assert all(verify_crc(rom) == stored_crc(rom) for rom in images.values())
    assert verify_crc(previous) == stored_crc(previous)

    nodes = axis_words(stock, AXIS)
    assert len(nodes) == 16 and nodes == axis_words(donor, AXIS)
    end = TABLE + len(nodes)
    v1_cells, v2_cells = previous[TABLE:end], donor[TABLE:end]
    assert stock[TABLE:end] == bytes([23] * 16)

    image = bytearray(stock)
    image[TABLE:end] = v2_cells
    image[CRC_WORD_OFFSET:CRC_WORD_OFFSET + 2] = verify_crc(image).to_bytes(2, "little")
    image = bytes(image)
    expected_changes = set(range(TABLE + 7, end)) | {CRC_WORD_OFFSET, CRC_WORD_OFFSET + 1}
    assert differing_offsets(stock, image) == expected_changes
    assert differing_offsets(previous, image) == expected_changes
    assert sha256(image) == V2_SHA256
    assert stored_crc(image) == verify_crc(image) == 0xE253

    rpm_inputs = range(65536)
    for rpm in rpm_inputs:
        v1 = interpolate(rpm, nodes, v1_cells)
        v2 = interpolate(rpm, nodes, v2_cells)
        assert 0 <= v2 - v1 <= 4 and 23 <= v2 <= 31

    pulse_counts = [
        steady_full_load_example(rom)["F742_final_model"] for rom in (stock, previous, image)
    ]
    assert pulse_counts == [2127, 2148, 2170]

    OUT.parent.mkdir(exist_ok=True)
    try:
        with OUT.open("xb") as file:
            file.write(image)
    except FileExistsError:
        if OUT.read_bytes() != image:
            raise
    saved = OUT.read_bytes()
    assert saved == image and stored_crc(saved) == verify_crc(saved)
    assert V1.read_bytes() == previous and load_inputs(catalog)[1] == source_hashes
    print(json.dumps({
        "size_bytes": len(saved),
        "sha256": sha256(saved),
        "crc_4326": f"{stored_crc(saved):04X}",
        "changes_from_OK4326_and_from_V1": [f"{i:05X}" for i in sorted(expected_changes)],
        "rpm_values_checked": len(rpm_inputs),
        "model_F742_counts_at_4000_rpm_92kpa_stock_V1_V2": pulse_counts,
    }, indent=2))


if __name__ == "__main__":
    main()
