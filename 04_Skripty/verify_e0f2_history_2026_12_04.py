"""Verify the additional fuel history/weight tables and their reference arithmetic."""
import hashlib
import itertools
import json

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT as INVENTORY, load_inputs

OUTPUT = INVENTORY.parent / "RE_2026-12-04"
CODE = (
    (0x482C, 0x484A, "72d7584e878f7121e8ea17fff74fc37188abafae6b78fc4debc6569a08843417", False),
    (0x4B88, 0x4C78, "a5584671f783501fbbdefa176a302437f95583db507005cb2c761e5740d0c11f", False),
    (0x73F8, 0x7406, "6dbc11ae38a55ae37ea1d02c2106a776bc4e6b07ad19c5e09308894370dfc9ad", True),
    (0x4632, 0x4650, "505d1a28311996a2d7d0df42781ede8e6b5a4ed57b0c1493c5826e75fe6b9e40", False),
    (0x7B48, 0x7B50, "13cdf3a129ebe7bb309f884ce83c7b257f9dd13374d7d0e78cb70875e4410591", True),
    (0x4508, 0x455C, "5f4c5ae29f8db4f00497c649397fedeaa744d71bf9a2b5698a0c6a98234c0f32", False),
    (0x1C0BC, 0x1C0CA, "001e2e7d780419ba41a0ce3d9b1f8e34b1c1ba3b6a457493605356c43b5d2ca1", True),
    (0x1C0DE, 0x1C11A, "64fc87f466931f71b07c7cf6790ba84ab9ecc32a82f71ad2c0680209c8671080", True),
    (0x4552, 0x4568, "5cae34be133c26da293eaa7ea1044615c4bbe3aa612242f5ba193645f0a0ad32", True),
)
TABLES = ("120AC", "11AE8", "1105A", "11062", "1106A")


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images["OK4326"]
    for start, stop, digest, own_matches in CODE:
        assert all(hashlib.sha256(data[start:stop]).hexdigest() == digest
                   for name, data in images.items() if name != "own_5WP4326")
        own = images["own_5WP4326"][start:stop]
        assert (own == reference[start:stop]) == own_matches
        assert all(x == y or x == 0xFF for x, y in zip(own, reference[start:stop]))
    inventory = {row["offset"]: row for row in
                 json.loads((INVENTORY / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    cells = {}
    for key in TABLES:
        row = inventory[key]
        start, stop = int(key, 16), int(row["byte_span_exclusive"], 16)
        raw = reference[start:stop]
        width = 2 if key == "120AC" else 1
        cells[key] = [int.from_bytes(raw[i:i + width], "little") for i in range(0, len(raw), width)]
        for data in images.values():
            assert data[start:stop] == raw
            for axis in row["axis_readback"]:
                axis_start = int(axis["offset"], 16)
                expected = bytes.fromhex(axis["raw_by_image"]["OK4326"])
                assert data[axis_start:axis_start + len(expected)] == expected

    products = []
    for a, b, c in itertools.product(cells["1105A"], cells["11062"], cells["1106A"]):
        mdh = ((a << 3) * ((b * c) & 0xFFFF)) >> 16
        assert mdh == a * b * c // 8192
        products.append(mdh)
    m, v = cells["120AC"][0], cells["11AE8"][0]
    primary = min(65535, m * v // 128)
    example_raw = {}
    for active, value in ((False, m), (True, primary)):
        e0f2 = min(65535, value * 255 // 256 + max(products))
        example_raw[str(active)] = {"primary_before_E285": value, "E0F2": e0f2}
    report = {"source_sha256": source_hashes, "code_checked": CODE, "tested_knot_triples": len(products),
              "table_word_range_120AC": [min(cells["120AC"]), max(cells["120AC"])],
              "secondary_at_knots_range": [min(products), max(products)],
              "example_synthetic_counter_zero_E284_21_E285_255": example_raw}
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "e0f2_historie_raw.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key not in {"source_sha256", "code_checked"}}))


if __name__ == "__main__":
    main()
