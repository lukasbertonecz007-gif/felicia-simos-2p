"""Compare complete references, separately from calibration and ID strings."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-04"


def main():
    paths = {
        "OK4326": ROOT / "02_Stazene_podklady/OKSkodn___S.4326",
        "AC4329": next((ROOT / "01_Originalni_dumpy").glob("*5WP4329*.BIN")),
        "TUN_5WP4352": ROOT / "02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/50.TUN",
    }
    images = {name: p.read_bytes() for name, p in paths.items()}
    hashes = {name: hashlib.sha256(b).hexdigest() for name, b in images.items()}
    assert all(len(b) == 0x20000 for b in images.values())
    reference = images["OK4326"]
    rows = []
    for name, b in images.items():
        offsets = [i for i, (x, y) in enumerate(zip(reference, b)) if x != y]
        outside = [i for i in offsets if not 0x10000 <= i < 0x125EC]
        expected = [] if name == "OK4326" else [0x18006] if name == "AC4329" else [0x18005, 0x18006, 0x18043]
        assert outside == expected
        assert all(0x30 <= reference[i] <= 0x39 and 0x30 <= b[i] <= 0x39 for i in outside)
        rows.append({
            "name": name, "path": str(paths[name].relative_to(ROOT)),
            "sha256": hashes[name], "length": len(b),
            "id_ascii": b[0x18000:0x18007].decode("ascii"),
            "id_region_excerpt": b[0x18034:0x18044].decode("ascii"),
            "differences_vs_OK": len(offsets),
            "differences_calibration_crc_input": sum(0x10000 <= x < 0x125EA for x in offsets),
            "differences_crc_word": sum(0x125EA <= x < 0x125EC for x in offsets),
            "differences_outside_calibration_and_crc": [
                {"offset": f"0x{i:05X}", "OK_ascii": chr(reference[i]), "image_ascii": chr(b[i])}
                for i in outside],
            "all_other_bytes_equal_OK": True,
        })
        assert hashlib.sha256(paths[name].read_bytes()).hexdigest() == hashes[name]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reference_program_identity.json").write_text(json.dumps({
        "date": "2026-11-04", "comparisons": rows,
        "conclusion": "Complete references differ only within calibration+CRC and explicitly listed numeric ID characters. This supports using their common stored program for static analysis.",
        "limits": ["Comparison does not assign a code/data type to every byte.",
                   "50.TUN identifies as 5WP4352; matching stored program does not make its calibration a stock 4326 or a tuning recommendation.",
                   "Own4326 FF gaps remain unchanged and are covered by the separate provenance report."],
        "modified_bin_written": False, "hardware_access": False,
    }, indent=2), encoding="utf-8")
    print(json.dumps({"complete_references": 3, "all_other_bytes_equal": True,
                      "input_hashes_unchanged": True}))


if __name__ == "__main__":
    main()
