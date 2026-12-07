"""Verify 50.TUN knock-control lookups and three changed ROM thresholds."""
import hashlib
import json
from pathlib import Path

from verify_ac_residual_2026_11_05 import TUN_PATH, TUN_SHA256

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-05"
ANCHORS = {
    0xA2E0: "F3FA4EE2F7FAE1E2F3F658E2F7F6E2E2",
    0xA3F2: "E6FCA206C2FD4EE2DA0164C2E6FCA206C2FDE1E2DA01BAC4E6FCC10DDA0132C5F7F8DFE2E6FCD10DDA0132C5F7F8E0E20D012E0E",
    0xA426: "A40080F6E6FC3209C2FDE1E2DA01BAC4E6FC4309C2FDE2E2DA01E0C4A9802D0749812D0B49822D0F49832D130D17E6FC5019DA014AC5C0890D11E6FC9019DA014AC5C0890D0BE6FC5019DA014AC5C0890D05E6FC9019DA014AC5C089",
    0xA73C: "E6FCEB06C2FDE1E2DA01BAC4E6FC0A09C2FDE2E2DA01E0C4E6FCA81DDA013EC5C4400600",
    0xA7E4: "D4400600007446F70080FD0B",
    0xA8AE: "F0872085D44006004084FD2F",
    0xA7A2: "C2F8E0E281805C880D04C2F8DFE281805C88A980C0845C14D4C4F8E1F0D8DA0146BF",
    0xA83A: "F0481B49F2F40EFE7C54F084",
    0xA862: "F048A9A0C0A5E485F0E2",
    0xAEFC: "F3F8DB00F7F88EF6",
    0xAFAA: "F3F84EE243F88EF68D12FF0B43F8E100FD22",
    0x7A48: "8A232B408A232950F3F854E243F85301FD24C2F4E201F6F424F7",
    0x1C532: "C2F16FF6001CE109A981DB00C2F16FF60011001CA841DB00C2FA70F6C2F16FF61BA1C2F16EF602F10EFE001CE109A981DB00",
}
DEFINITIONS = (
    (0x10DD1, 1, ((0x106A2, 16),), "Knock correction decrement E2E0, applied as -256*raw to internal adaptation"),
    (0x11950, 1, ((0x10932, 16), (0x10943, 4)), "Knock threshold factor for F680=0/2, R9/32 before later terms"),
    (0x11990, 1, ((0x10932, 16), (0x10943, 4)), "Knock threshold factor for F680=1/3, R9/32 before later terms"),
    (0x11DA8, 2, ((0x106EB, 16),), "Knock adaptation increment and acceptance threshold in internal E1F8 word domain"),
)
SCALARS = {
    0x100DB: (188, 197, "Base RPM threshold F68E in selected branch"),
    0x100E1: (194, 198, "Strict E24E upper comparison before setting E3F8.1"),
    0x10153: (84, 251, "Strict intake temperature comparison E254 before F724 write"),
}


def read_values(data, start, width, count):
    raw = data[start:start + width * count]
    return raw, [int.from_bytes(raw[i:i + width], "little") for i in range(0, len(raw), width)]


def main():
    manifest = json.loads((OUT / "ac_lookup_paths.json").read_text(encoding="utf-8"))["image_manifest"]
    images = {name: (ROOT / entry["path"]).read_bytes() for name, entry in manifest.items()}
    images["TUN_5WP4352"] = TUN_PATH.read_bytes()
    for name, data in images.items():
        expected_hash = TUN_SHA256 if name == "TUN_5WP4352" else manifest[name]["sha256"].lower()
        assert len(data) == 131072 and hashlib.sha256(data).hexdigest() == expected_hash
        for start, encoded in ANCHORS.items():
            raw = bytes.fromhex(encoded)
            assert data[start:start + len(raw)] == raw, (name, hex(start))

    tables = []
    for start, width, axes, role in DEFINITIONS:
        dimensions = [count for _, count in axes]
        cells = dimensions[0] if len(dimensions) == 1 else dimensions[0] * dimensions[1]
        per_image = {}
        for name, data in images.items():
            raw, values = read_values(data, start, width, cells)
            axis_data = []
            for offset, count in axes:
                axis_raw = data[offset:offset + count + 1]
                assert axis_raw[0] == count
                assert list(axis_raw[1:]) == sorted(set(axis_raw[1:]))
                axis_data.append({"offset": offset, "count": count, "encoding": "u8",
                                  "nodes_raw": list(axis_raw[1:]), "raw_hex": axis_raw.hex().upper()})
            per_image[name] = {"raw_hex": raw.hex().upper(), "values_raw": values, "axes": axis_data}
        original = per_image["OK4326"]
        tuned = per_image["TUN_5WP4352"]
        assert per_image["own_5WP4326"] == original == per_image["AC4329"]
        assert original["axes"] == tuned["axes"]
        differences = [i for i, (a, b) in enumerate(zip(original["values_raw"], tuned["values_raw"])) if a != b]
        tables.append({"table_offset": start, "table_offset_hex": f"0x{start:05X}", "cell_count": cells,
                       "dimensions": dimensions, "value_encoding": "u8" if width == 1 else "u16le",
                       "lookup_mode": "discrete", "role": role, "per_image": per_image,
                       "TUN_changed_indices": differences})
    assert [table["TUN_changed_indices"] for table in tables] == [
        list(range(12, 16)), list(range(56, 64)), list(range(56, 64)), list(range(10, 16))
    ]
    for offset, (standard, tun, _) in SCALARS.items():
        assert all(data[offset] == (tun if name == "TUN_5WP4352" else standard) for name, data in images.items())
    result = {"tables": tables, "common_raw_anchors_in_four_images": {f"{a:05X}": raw for a, raw in ANCHORS.items()},
              "scalars": {f"{a:05X}": {"standard_and_AC_raw": x, "TUN_raw": y, "role": role}
                          for a, (x, y, role) in SCALARS.items()},
              "image_manifest": manifest, "TUN_sha256": TUN_SHA256}
    (OUT / "tun_knock_paths.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{len(tables)} discrete objects, {sum(t['cell_count'] for t in tables)} cells, {len(ANCHORS)} common raw anchors")


if __name__ == "__main__":
    main()
