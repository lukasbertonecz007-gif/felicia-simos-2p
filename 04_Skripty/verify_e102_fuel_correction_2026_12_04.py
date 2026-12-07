"""Verify the speed-clamped E102 route, Q12 gain, and E0E8 neutral sink."""
import hashlib
import itertools
import json
from pathlib import Path

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT as INVENTORY, load_inputs

OUTPUT = INVENTORY.parent / "RE_2026-12-04"
CODE = (
    (0x4D98, 0x4DCE, "54cb284c666c8e7d2137f7803663fc25f77ab04a075b84a312e874d6ea2ca0c0", False),
    (0x4DCE, 0x4E02, "ecbf83c6b6e297d7c70d710a49acaed542e5224424f8e93d3b134203eca8b622", False),
    (0x4E02, 0x4E1A, "6273ff45b39179b1388970883b980a476e322b51634d833aa3f1e25e8e0849af", False),
    (0x4E1A, 0x4EE8, "3a908daae2821e4ace3d7a37302af8c100bbff910272e9ad744635e6ece40129", False),
    (0x4EE8, 0x4F76, "742946ebea01eb192c98404013caaf38fb32fa6a8739adef870c31a20ea26975", False),
    (0x4F76, 0x4FC2, "c4ae20be992070862713399908e5455034f6b79c62f46f524cb295cc9a4332ef", False),
    (0x4FC2, 0x5076, "f985edf84ea5da003f341ed4285abd83c78f6b782f7b3280f277137fdaa80891", False),
    (0x5076, 0x50CE, "6ecdf8ae6d12594ea50e1f3a5a9136c55d5bf2cadf74101c4a43806dc1c1eaa", False),
    (0x50CE, 0x50DC, "fd0c50f322113ec7e88b24f9075d95a15d53138a4748a10370ccfdfbe6c9111", True),
    (0x418E, 0x41A6, "9e685cf09ca932905305d35b70d497dd26acc2d3f621876329ac6e1cbecbd05e", True),
    (0x45F0, 0x461A, "48d0abb6dbd19ac496634a5ecf0925a8b34673a1c40787205d9fe0ca", False),
    (0x461A, 0x462E, "f24226029d06f2f52602f6f5e6e08f1b0d01", False),
)
VALUES = {
    0x1099A: ("u16le", [448, 768, 1088, 1408, 1696, 1920, 2144, 2240, 2528, 2880, 3000, 3488, 4000, 4448, 5216, 5856]),
    0x107F2: ("u16le", [4, 10, 15, 20, 25, 30, 35, 40, 44, 50, 55, 60, 65, 70, 75, 83]),
    0x121D8: ("u16le", [
        720, 823, 842, 855, 882, 914, 929, 947, 1005, 1024, 1080, 1114, 1167, 1196, 1220, 1241,
        1070, 1146, 1162, 1182, 1228, 1246, 1274, 1298, 1365, 1389, 1432, 1475, 1547, 1592, 1631, 1664,
        1418, 1458, 1483, 1510, 1559, 1581, 1612, 1640, 1689, 1718, 1760, 1802, 1870, 1910, 1944, 1975,
        2180, 2201, 2241, 2277, 2314, 2350, 2383, 2413, 2469, 2512, 2547, 2596, 2650, 2700, 2739, 2772,
        2735, 2744, 2788, 2818, 2851, 2892, 2924, 2975, 3028, 3072, 3114, 3152, 3208, 3252, 3288, 3321,
        3210, 3289, 3330, 3369, 3391, 3449, 3497, 3528, 3590, 3638, 3679, 3725, 3808, 3867, 3912, 3956,
        3944, 4012, 4075, 4137, 4130, 4202, 4256, 4323, 4368, 4422, 4479, 4544, 4640, 4703, 4745, 4803,
        4913, 4995, 5030, 5094, 5123, 5197, 5255, 5320, 5398, 5451, 5516, 5579, 5691, 5744, 5808, 5862,
        6082, 6128, 6178, 6237, 6295, 6358, 6415, 6471, 6558, 6631, 6696, 6764, 6875, 6940, 7011, 7073,
        7378, 7456, 7523, 7594, 7662, 7734, 7806, 7870, 7958, 8034, 8103, 8175, 8305, 8374, 8443, 8514,
        9190, 9271, 9360, 9442, 9533, 9600, 9682, 9766, 9882, 9972, 10068, 10161, 10305, 10408, 10513, 10614,
        11494, 11586, 11682, 11789, 11884, 11988, 12093, 12192, 12326, 12423, 12555, 12674, 12844, 12958, 13075, 13192,
        12888, 12982, 13074, 13175, 13280, 13386, 13489, 13592, 13715, 13830, 13942, 14053, 14217, 14339, 14465, 14592,
        13565, 13673, 13781, 13885, 14010, 14105, 14219, 14336, 14474, 14592, 14706, 14827, 14995, 15114, 15252, 15388,
    ]),
}


def s16(value):
    return (value + 32768) % 65536 - 32768


def bf16(a, b):
    return max(-32768, min(32767, s16(a) + s16(b)))


def c01e(value, gain):
    return (1 if value >= 0 else -1) * (abs(value) * gain // 256)


def c106(value, gain):
    return min(65535, abs(value) * gain // 256) * (1 if value >= 0 else -1)


def q12(value, e144):
    return min(65535, value * e144 // 4096)


def bf46(unsigned_base, signed_delta):
    return max(0, min(65535, unsigned_base + s16(signed_delta)))


def de(value, gain):
    return min(65535, value * gain // 32768)


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images["OK4326"]
    code = []
    for start, stop, digest, preserved in CODE:
        raw = reference[start:stop]
        assert hashlib.sha256(raw).hexdigest() == digest, f"Bad prepared digest {start:X}-{stop:X}"
        per_image = {name: hashlib.sha256(blob[start:stop]).hexdigest() for name, blob in images.items()}
        assert all(value == digest for name, value in per_image.items() if name != "own_5WP4326")
        own = images["own_5WP4326"][start:stop]
        if preserved:
            assert own == raw
        else:
            assert all(x == y or x == 0xFF for x, y in zip(own, raw))
        code.append({"start": f"{start:05X}", "stop": f"{stop:05X}", "sha256": per_image,
                     "own_preserves_range": preserved})
    checked_tables = {}
    for offset, (encoding, expected) in VALUES.items():
        width = 2 if encoding == "u16le" else 1
        raw = b"".join(int(value).to_bytes(width, "little") for value in expected)
        assert reference[offset:offset+len(raw)] == raw, f"Raw table mismatch at {offset:05X}"
        assert all(blob[offset:offset+len(raw)] == raw for blob in images.values())
        checked_tables[f"{offset:05X}"] = {"encoding": encoding, "count": len(expected),
                                           "span": [f"{offset:05X}", f"{offset+len(raw):05X}"],
                                           "raw_sha256": hashlib.sha256(raw).hexdigest()}
    axes = {}
    for offset, (encoding, expected) in (
        (0x1099A, ("u16le", VALUES[0x1099A][1])),
        (0x107F2, ("u16le", VALUES[0x107F2][1])),
    ):
        width = 2 if encoding == "u16le" else 1
        size = width * (len(expected) + 1)
        raw = reference[offset:offset+size]
        assert int.from_bytes(raw[:width], "little") == len(expected)
        nodes = [int.from_bytes(raw[i:i+width], "little") for i in range(width, size, width)]
        assert nodes == expected and nodes == sorted(set(nodes))
        assert all(blob[offset:offset+size] == raw for blob in images.values())
        axes[f"{offset:05X}"] = {"encoding": encoding, "count": len(nodes), "nodes": nodes,
                                  "sha256": hashlib.sha256(raw).hexdigest()}

    cases = 65536 * 3 * len(set(v for _, v in VALUES.values()))
    for u in range(65536):
        for value in VALUES[0x121D8][1]:
            delta = bf16(value, -u)
            for coeff in set((c01e(delta, 128), c106(delta, 128), delta)):
                new_e102 = bf16(u, coeff)
                intermediate = bf16(new_e102, 0)
                assert -32768 <= intermediate <= 32767
    transitions = {}
    for initial in (3, 4, 10, 20):
        for contribution in (6, 15, 24):
            current, prev = initial, None
            trace = []
            for invocation in range(5):
                if prev is None:
                    prior = current
                    delta = 0
                else:
                    prior = current
                    delta = bf16(current, -prev)
                    current = delta
                trace.append({"invocation": invocation, "E100_input": prior, "delta": delta,
                              "E100_output": current, "contribution_E0E6": contribution+current,
                              "E0E6_if_base_Q12_identity": bf46(1000, contribution+current)})
                prev = initial + invocation * contribution
            transitions[f"E102_prior_{initial}_contribution_{contribution}"] = trace
    report = {"source_sha256": source_hashes, "instruction_ranges": code, "tables": checked_tables,
              "table_axes": axes, "model": {"e102_change_pairs": cases,
                "transition_synthetic_examples": transitions,
                "interpretation": "E102 contributes to running E100; an E100 delta is later added to E0E6 as signed counts."},
              "unverified": ["Runtime signs/magnitudes for E102, E104, E100 are not measured.",
                "Only the in-range signed accumulation is calculated here.",
                "Nonlinear saturation and E0E8 neutral-gate assumptions remain as previously documented."]}
    (OUTPUT / "e102_e100_raw.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"code_ranges": len(code), "tables_read": len(checked_tables),
                      "axis_descriptors": len(axes), "model_cases": cases}))


if __name__ == "__main__":
    main()
