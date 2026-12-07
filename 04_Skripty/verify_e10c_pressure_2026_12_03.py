"""Reproduce the observed E10C transitions and pressure-reference anchors in four ROMs."""
import hashlib
import itertools
import json
from pathlib import Path

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT, load_inputs

# Independent byte spans from the decoded OK4326 handlers. The 4329 and TUN
# references preserve the same code. A False entry records own 4326 FF gaps.
CODE = (
    (0x482C, 0x4A44, "3a9f9eba94cfa7a848240cec215b81f1aec42da9a4f568846d55429e3a30089f", False),
    (0x45F0, 0x4632, "8b41de97c2a3e6f687f51f6158e306a0d4127c0785ff7332d83fa84d66166bbd", False),
    (0x4684, 0x46C6, "b4a6f38e5edba2bfafed08b557848d0139e71b8b2c58489881870598814484c1", True),
    (0x7B6A, 0x7B86, "d351b699066f432182299e5090e25468186a264a25fa0c97fd402441c55380b2", True),
    (0x774C, 0x7764, "224bd129cfd613526f55b470ddcf3cc9426bd1d4417811b08d2ddd9fc1221b6b", True),
    (0x7786, 0x779E, "224bd129cfd613526f55b470ddcf3cc9426bd1d4417811b08d2ddd9fc1221b6b", True),
    (0x7820, 0x78DE, "9abda7bdb9745fb00cc4360d08883eb09d8b490c18edbd24b3ec99a6c32ab047", True),
    (0x151A6, 0x151F6, "4035729ead63e48fbe21522fb597391c559ac5f862a64a7a21333dc7c8a988ae", True),
    (0x152FA, 0x15328, "c5526d9871c057e4d16552bb21c853d21ff092470709addf00e94d667bfada8a", True),
    (0x1BEEC, 0x1BF26, "71d969cf83485f086dce3a9aaa7138ac01b14d6aeff36fa42afe45ede2ece369", True),
    (0x5F74, 0x5F84, "42fe4004f9bb33269f2308866cd15534d9bbf57e1dd531da63ef8bdad1a00eaf", True),
    (0xC840, 0xCA5E, "7f33dfa13dfef395d1c6ac7d41d0e2f2e56e0db5a569da9e7b12c6a1e770f72d", True),
    (0x16FB8, 0x1700E, "0749e13a45deeabac851bc3b41e9f62e89cf82f59282c0270c20a39dc479875c", True),
    (0x16D80, 0x16D98, "1563291dd27d5ff86ee5348c8c470898f6f958898d8ce2a5e34a9137227bf348", True),
    (0xC574, 0xC5FA, "58639c637faaa90a87555517593b42aa4376334fd4c80ec50c925b902d9908e7", True),
    (0x1517E, 0x151A2, "cdd8e887baf255aa428da11083af4000714017cb2c291e91bd326c0dfa4b0e96", True),
    (0x4508, 0x454E, "4088471c9beab511454c8c30cdc7e58d669190f9077f449cdccb1e5375d24f5e", False),
)
TABLES = {
    0x125AA: [496, 496, 256, 40, 0, 0, 0, 0],
    0x125BA: [978, 645, 312, 40, 0, 0, 0, 0],
    0x125CA: [496, 496, 256, 40, 0, 0, 0, 0],
    0x125DA: [234, 215, 198, 112, 61, 14, 5, 0],
}
CONSTANTS = {
    0x1009B: "80", 0x100DC: "2F", 0x10150: "010103", 0x10190: "C40D83", 0x10194: "0000", 0x101E8: "80",
    0x10228: "1400", 0x10713: "08182C405B7590B1D3",
    0x108A8: "08707C8894A0ACB8C4", 0x108B1: "082840587088A0B8D0",
    0x186AA: "60510100", 0x186BE: "1A520100", 0x8D88: "DA011A52",
}


def s16(value):
    return (value + 32768) % 65536 - 32768


def lookup_address(fd1a2, fd322, fd123, entering):
    if fd1a2:
        return 0x125DA
    if fd322:
        return 0x125CA
    if fd123:
        return 0x125AA
    return 0x125BA if entering else None


def verify_models():
    # BF16 compares the signed sum against its positive second argument.
    # This proves the equivalence to a capped sum for the actual ROM cells.
    cells = sorted(set(itertools.chain.from_iterable(TABLES.values())))
    for cell in cells:
        for baseline in range(65536):
            machine = s16(baseline + cell)
            if machine < cell:
                machine = 32767
            assert machine == min(32767, baseline + cell)

    coolants = [24, 44, 64, 91, 117, 144, 177, 211]
    routes = []
    for choices in itertools.product((False, True), repeat=3):
        routes.append({
            "FD1A_2_FD32_2_FD12_3": choices,
            "entry": lookup_address(*choices, entering=True),
            "reselect": lookup_address(*choices, entering=False),
        })
    for word in range(65536):
        assert (word - 0xFFFF) & 0xFFFF == (word + 1) & 0xFFFF
        assert (word + 0xFFFF) & 0xFFFF == (word - 1) & 0xFFFF
    return {
        "BF16_cases": len(cells) * 65536, "counter_modulo_cases": 2 * 65536,
        "selector_truth_table": routes, "coolant_nodes_raw": coolants,
        "direct_151D4_gate_possible_signed_bytes": [
            value for value in range(-128, 128) if value < -128
        ],
        "example_entry_20_counter_steps_no_other_corrections": {
            "coolant_deg_C": 20.25,
            "counts_by_table": {f"{address:05X}": 20 + values[3] for address, values in TABLES.items()},
        },
    }


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    images, source_hashes = load_inputs(catalog)
    code = []
    for start, stop, expected, own_matches in CODE:
        per_image = {name: hashlib.sha256(blob[start:stop]).hexdigest() for name, blob in images.items()}
        assert all(value == expected for name, value in per_image.items() if name != "own_5WP4326")
        own = images["own_5WP4326"][start:stop]
        reference = images["OK4326"][start:stop]
        assert (own == reference) == own_matches
        assert all(x == y or x == 0xFF for x, y in zip(own, reference))
        code.append({"start": f"{start:05X}", "end_exclusive": f"{stop:05X}", "sha256": per_image,
                     "own_preserves_full_range": own_matches})
    for blob in images.values():
        for address, encoded in CONSTANTS.items():
            raw = bytes.fromhex(encoded)
            assert blob[address:address + len(raw)] == raw, f"{address:05X}"
        for address, cells in TABLES.items():
            assert blob[address:address + 16] == b"".join(cell.to_bytes(2, "little") for cell in cells)
    report = {"source_sha256": source_hashes, "code_checked": code, "constants": CONSTANTS, "model": verify_models()}
    (OUTPUT / "e10c_tlak_overeni.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checked_code_spans": len(code), "checked_constants": len(CONSTANTS),
                      "arithmetic_cases": report["model"]["BF16_cases"] + report["model"]["counter_modulo_cases"],
                      "ROM_count": len(images)}))


if __name__ == "__main__":
    main()
