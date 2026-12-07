"""Verify capture and compare instructions, or calculate angles from marked scope events."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "03_Analyzy/RE_2026-11-04/combined_lookup_objects.json"
COMMON = {
    0x1707C: "1AACB0F0 E6CB7300",
    0x702: "F6F3C4F7 F6F4C6F7",
    0x76A: "F6F3F4F7 F6F4F6F7 F2F3F4F7 F2F4F6F7 22F3F8F7 32F4FAF7 F6F3E4F7 F6F4E6F7 F6F3C0F7 F6F4C2F7",
    0x8A0: "F6F3C4F7 F6F4C6F7",
    0x908: "F6F3F8F7 F6F4FAF7 F2F3F8F7 F2F4FAF7 22F3F4F7 32F4F6F7 F6F3E0F7 F6F4E2F7 F6F3C0F7 F6F4C2F7",
    0x2628: "F2F4C4F7 F6F47EF7 9C03",
    0x3580: "9AE01950 8A271430 F2F26CF7 02F27EF7 F6F28AFE 0AAAF0D0 F052 22F252FE 4820 AD06 5EE0",
    0x3714: "8AE01F40 F2F374F7 02F37EF7 F023 2036 42F370F7 9D03 F026 02F270F7 F6F288FE 0AAA0F0D F2F888FE 2026 F2F352FE 2036 4032 8D06 4FE0",
    0x362C: "024564F7",
    0x3696: "024562F7",
    0x377C: "024464F7",
    0x17274: "5FE0 D180 5EE1 5FE1",
    0x1729E: "4FE0 D180 4EE1 4FE1",
    0xAA64: "4078 9D01 F078 F047 7C84 A9A0 C0A5 E485E9E2 C2F4DEE2 E6F58000 2054 5C85 0075 46F70080 FD02 E6F70080 A980 C084 5C14 C474F8E1",
    0xACF6: "F3F8C5E2 C08C F3FAE9E2 07FA8000 D0AD DA0126BF C08C F4800100 D08D DA0126BF B180 F7F872F8 F7F8A6F6",
    0x16CE8: "F3F2E9E2 F7F2A2F6 F3F8EAE2 F7F8A3F6 F3F8EBE2 F7F8A4F6 F3F8ECE2 F7F8A5F6",
}
REFERENCE_ONLY = {
    0x35C4: "8AE01F50 F2F36EF7 02F37EF7 F023 2035 42F36AF7 9D03 F025 02F26AF7 F6F28AFE 0AAAF0D0 F2F78AFE 2025 F2F352FE 2035 4032 8D06 5FE0",
    0x36D0: "9AE01940 8A271460 F2F272F7 02F27EF7 F6F288FE 0AAA0F0D F062 22F252FE 4820 AD06 4EE0",
    0x37E6: "024462F7",
}
FIELDS = ("tdc_prev_us", "tdc_next_us", "g28_us", "spark_us")


def verify_roms():
    manifest = json.loads(CATALOG.read_text(encoding="utf-8"))["source_manifest"]
    hashes = {}
    for name in ("own_5WP4326", "OK4326", "AC4329"):
        entry = manifest[name]
        data = (ROOT / entry["path"]).read_bytes()
        hashes[name] = hashlib.sha256(data).hexdigest().upper()
        if len(data) != 0x20000 or hashes[name] != entry["sha256"]:
            raise ValueError(f"{name}: ROM identity does not match the catalog")
        for offset, raw in COMMON.items():
            check_bytes(name, data, offset, raw)
        for offset, raw in REFERENCE_ONLY.items():
            expected = raw if name != "own_5WP4326" else "FF" * len(bytes.fromhex(raw))
            check_bytes(name, data, offset, expected)
    return {
        "sha256": hashes,
        "shared_instruction_spans": len(COMMON),
        "reference_only_spans": len(REFERENCE_ONLY),
        "physical_tdc_angle_verified": False,
    }


def check_bytes(name, data, offset, raw):
    expected = bytes.fromhex(raw)
    if data[offset:offset + len(expected)] != expected:
        raise ValueError(f"{name}: unexpected instruction bytes at {offset:05X}")


def calculate_angles(previous_tdc, next_tdc, edge, spark):
    if not all(math.isfinite(value) for value in (previous_tdc, next_tdc, edge, spark)):
        raise ValueError("Timestamps must be finite")
    if not (previous_tdc < next_tdc and previous_tdc <= edge < next_tdc and previous_tdc <= spark < next_tdc):
        raise ValueError("Mark G28 and spark within a single full revolution bounded by the same TDC mark")
    period = next_tdc - previous_tdc
    angle_per_us = 360 / period
    # Positive is before the nearest occurrence of the specified TDC mark.
    def degrees_before_nearest_tdc(event):
        before_next = (next_tdc - event) * angle_per_us
        return (before_next + 180) % 360 - 180

    return {
        "average_rpm": round(60_000_000 / period, 3),
        "g28_deg_before_nearest_tdc_est": round(degrees_before_nearest_tdc(edge), 4),
        "spark_deg_before_nearest_tdc_est": round(degrees_before_nearest_tdc(spark), 4),
    }


def read_marked_events(path):
    results = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(FIELDS).issubset(reader.fieldnames or []):
            raise ValueError(f"CSV requires {', '.join(FIELDS)}")
        for row in reader:
            try:
                angles = calculate_angles(*(float(row[field]) for field in FIELDS))
            except (TypeError, ValueError) as error:
                raise ValueError(f"CSV line {reader.line_num}: {error}") from error
            results.append({"csv_line": reader.line_num, **angles})
    if not results:
        raise ValueError("CSV contains no marked events")
    return {"angle_method": "Linear interpolation between two successive marks of the same mechanical TDC (360 deg)",
            "events": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope-csv", type=Path, help="Manually marked, synchronized events in microseconds")
    args = parser.parse_args()
    try:
        result = read_marked_events(args.scope_csv) if args.scope_csv else verify_roms()
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
