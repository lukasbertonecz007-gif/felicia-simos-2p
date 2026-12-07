"""Build the fixed 5WP4326 WOT fuel test image from verified local inputs."""

import json

from inventory_calibration_2026_12_03 import CATALOG, ROOT, load_inputs
from verify_c166_crc_2026_10_24 import CRC_SEED_OFFSET, CRC_WORD_OFFSET, compute_range_crc, sha256
from verify_c166_crc_scope_2026_10_24 import independent_crc
from verify_full_load_exit_fuel_2026_12_04 import axis_words, steady_full_load_example
from verify_transient_e102_2026_12_04 import interpolate


TABLE = 0x10C50
AXIS = 0x1099A
OUT = ROOT / "07_Testy_programatoru/5WP4326_WOT_V1/5WP4326_WOT_FUEL_V1_TEST_BRZDA.BIN"
EXPECTED_OUTPUT_SHA256 = "143740ba4f152e9d7343da6f125b71bcaf03d0a3db2239237e28cb41b80ed729"


def stored_crc(image):
    return int.from_bytes(image[CRC_WORD_OFFSET:CRC_WORD_OFFSET + 2], "little")


def verify_crc(image):
    seed = int.from_bytes(image[CRC_SEED_OFFSET:CRC_SEED_OFFSET + 2], "little")
    computed = compute_range_crc(image, seed)
    if computed != independent_crc(image):
        raise ValueError("CRC implementations disagree")
    return computed


def differing_offsets(first, second):
    assert len(first) == len(second)
    return {i for i, (a, b) in enumerate(zip(first, second)) if a != b}


def build(images):
    own = images["own_5WP4326"]
    reference = images["OK4326"]
    donor = images["TUN_5WP4352"]
    assert all(verify_crc(blob) == stored_crc(blob) for blob in images.values())
    assert own[0x10000:] == reference[0x10000:]
    assert reference[:0x10000] == donor[:0x10000] == images["AC4329"][:0x10000]
    assert reference[0x18000:0x18007] == b"5WP4326"

    gaps = tuple(range(0x30C0, 0x3FC1, 0x100)) + tuple(range(0x4000, 0x4F01, 0x100))
    gap_bytes = {i for start in gaps for i in range(start, start + 64)}
    differences = differing_offsets(own, reference)
    assert len(differences) == 2037 and differences <= gap_bytes
    assert all(own[i] == 0xFF for i in gap_bytes)

    rpm_axis = axis_words(reference, AXIS)
    assert rpm_axis == axis_words(donor, AXIS) and len(rpm_axis) == 16
    end = TABLE + len(rpm_axis)
    standard = reference[TABLE:end]
    comparison = donor[TABLE:end]
    assert standard == bytes([23] * 16)
    assert list(comparison) == [23, 23, 23, 23, 23, 23, 23, 24, 25, 26, 27, 28, 29, 30, 31, 31]
    chosen = bytes(a + (b - a) // 2 for a, b in zip(standard, comparison))

    candidate = bytearray(reference)
    candidate[TABLE:end] = chosen
    candidate[CRC_WORD_OFFSET:CRC_WORD_OFFSET + 2] = verify_crc(candidate).to_bytes(2, "little")
    candidate = bytes(candidate)
    expected_offsets = set(range(0x10C58, 0x10C60)) | {CRC_WORD_OFFSET, CRC_WORD_OFFSET + 1}
    assert differing_offsets(reference, candidate) == expected_offsets
    assert differing_offsets(own, candidate) == differences | expected_offsets
    assert stored_crc(candidate) == verify_crc(candidate) == 0xCC37
    assert sha256(candidate) == EXPECTED_OUTPUT_SHA256

    tested_rpm_values = range(65536)
    for speed in tested_rpm_values:
        original_cell = interpolate(speed, rpm_axis, standard)
        candidate_cell = interpolate(speed, rpm_axis, chosen)
        donor_cell = interpolate(speed, rpm_axis, comparison)
        assert 0 <= candidate_cell - original_cell <= 4
        assert candidate_cell <= donor_cell

    stock_point = steady_full_load_example(reference)
    tuned_point = steady_full_load_example(candidate)
    assert stock_point["F742_final_model"] == 2127 and tuned_point["F742_final_model"] == 2148
    report = {
        "size_bytes": len(candidate),
        "sha256": sha256(candidate),
        "crc_4326": f"{stored_crc(candidate):04X}",
        "changes_from_OK4326": [f"{i:05X}" for i in sorted(expected_offsets)],
        "differences_from_own_4326": len(differences | expected_offsets),
        "rpm_values_checked": len(tested_rpm_values),
        "model_F742_counts_at_4000_rpm_92kpa": [stock_point["F742_final_model"], tuned_point["F742_final_model"]],
    }
    return candidate, report


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    images, source_hashes = load_inputs(catalog)
    candidate, report = build(images)
    OUT.parent.mkdir(exist_ok=True)
    try:
        with OUT.open("xb") as file:
            file.write(candidate)
    except FileExistsError:
        if OUT.read_bytes() != candidate:
            raise
    saved = OUT.read_bytes()
    assert saved == candidate and verify_crc(saved) == stored_crc(saved)
    assert load_inputs(catalog)[1] == source_hashes
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
