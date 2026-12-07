"""Verify the intake-temperature and E100 timing calculations from the Felicia ROMs."""
import hashlib
import json
from pathlib import Path

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT as INVENTORY, load_inputs

OUTPUT = INVENTORY.parent / "RE_2026-12-04"
CODE = (
    (0xC574, 0xC5FA, "58639c637faaa90a87555517593b42aa4376334fd4c80ec50c925b902d9908e7", True),
    (0x4110, 0x41A6, "a2f9f88f1cdb35d30edf03893ca3847b1e994c4f7605b5ae6b1b4fef9567d4b8", False),
    (0x41D4, 0x41EC, "6d329a0b1ece954fc38dd4a4f15c2650434e53c1ce391ca4cfb0a02f84dbc5ea", True),
    (0x15570, 0x15580, "db4e7abe490170b5c71bf2631ae4fd445115c2f84a0aa42456ad0c9f793b551e", True),
    (0x1C106, 0x1C11A, "03aee28b2dacc405c75095c502eca43e8f3262f61b9975e95028978304a75ac7", True),
    (0x1C11A, 0x1C132, "57e0453fba0376ac4239a773f6eaee6fcdb37d89a713596abc85f7262853e527", True),
    (0x4D98, 0x4E1A, "54cb284c666c8e7d2137f7803663fc25f77ab04a075b84a312e874d6ea2ca0c0", False),
    (0x5076, 0x50DC, "e9e74b39cebcca71645ddc9c0707d939631590fc5e0db465eb7fcf6aa1ddb421", True),
    (0x1C01E, 0x1C042, "9e8132c443f7dbdae029371bfbe156238a1fcfb66e21879b317f13402d46ffc2", True),
    (0x45F0, 0x461A, "48d0abb6dbd19ac4966345aa7b238a5ecf0925a8b34673a1c40787205d9fe0ca", False),
    (0x5BA6, 0x5BD2, "b4c881535bfd920f1c1b93cac5704f5d51091eba4aa298fa75c3f1def7ba76e0", True),
    (0xC88A, 0xC8B6, "43ba768849f5db06c37a18c92d81e9274fae954c04cdb4c4283c120076aadab8", True),
    (0x1BFAA, 0x1BFC8, "90a84bf82be3e7a4ee64caf951203c0fdc57e155716545b13928b437796c2a91", True),
    (0x4E1A, 0x4EE8, "3a908daae2821e4ace3d7a37302af8c100bbff910272e9ad744635e6ece40129", False),
    (0x4EE8, 0x5076, "f985edf84ea5da003f341ed4285abd83c78f6b782f7b3280f277137fdaa80891", False),
)
TABLES = ("10FAE", "1104A", "11182", "11192", "114D4", "121D8")


def signed_word(value):
    return (value + 32768) % 65536 - 32768


def c01e_operand_model(value, byte_gain):
    """Evaluate unsigned MULU + high-word extraction + sign restoration."""
    operand = value & 0xFFFF
    negative = bool(operand & 0x8000)
    if negative:
        operand = -operand & 0xFFFF
    upper_word = (operand * (byte_gain << 8)) >> 16
    return signed_word(-upper_word if negative else upper_word)


def intake_factor(e254, a, b):
    e122 = e254 + b * (a + 128) // 256
    return e122, min(255, 256 * 455 // (2 * (e122 + 364)))


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images["OK4326"]
    code = []
    for start, stop, expected, own_matches in CODE:
        per_image = {name: hashlib.sha256(data[start:stop]).hexdigest() for name, data in images.items()}
        assert all(value == expected for name, value in per_image.items() if name != "own_5WP4326")
        own = images["own_5WP4326"][start:stop]
        assert (own == reference[start:stop]) == own_matches
        assert all(x == y or x == 0xFF for x, y in zip(own, reference[start:stop]))
        code.append({"start": f"{start:05X}", "end_exclusive": f"{stop:05X}",
                     "sha256": per_image, "own_preserves_full_range": own_matches})
    for blob in images.values():
        assert blob[0x10193] == 91 and blob[0x101A5] == 0

    inventory = {row["offset"]: row for row in
                 json.loads((INVENTORY / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    summaries = {}
    for address in TABLES:
        row = inventory[address]
        start, stop = int(address, 16), int(row["byte_span_exclusive"], 16)
        raw = reference[start:stop]
        assert all(blob[start:stop] == raw for blob in images.values())
        axes = row["axis_readback"]
        for axis in axes:
            offset = int(axis["offset"], 16)
            expected = bytes.fromhex(axis["raw_by_image"]["OK4326"])
            assert all(blob[offset:offset+len(expected)] == expected for blob in images.values())
        summaries[address] = {"raw_hex": raw.hex(" ").upper(), "axes": axes,
                              "byte_span_exclusive": row["byte_span_exclusive"]}

    gains = sorted(set(reference[0x11182:0x111A2]))
    for value in range(-32768, 32768):
        for gain in gains:
            scaled = abs(value) * gain // 256
            assert c01e_operand_model(value, gain) == (-scaled if value < 0 else scaled)
    intake_examples = [{"E254": t, "a": a, "b": b, "E122": n, "E291": g}
                       for t, a, b in ((100, 0, 32), (100, 128, 32), (100, 255, 32), (255, 255, 255))
                       for n, g in (intake_factor(t, a, b),)]
    OUTPUT.mkdir(exist_ok=True)
    result = {"source_sha256": source_hashes, "code_checked": code, "tables": summaries,
              "c01e_cases": 65536 * len(gains), "intake_factor_examples_synthetic": intake_examples}
    (OUTPUT / "e100_e291_raw.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"sources": len(images), "code_spans": len(code), "tables": len(summaries),
                      "c01e_cases": result["c01e_cases"], "intake_examples": intake_examples}))


if __name__ == "__main__":
    main()
