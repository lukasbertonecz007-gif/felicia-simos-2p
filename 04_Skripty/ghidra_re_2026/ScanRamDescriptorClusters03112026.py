#!/usr/bin/env python3
"""Read-only scan for candidate measurement descriptors in AC4329 table zone.

Scans raw AC4329 bytes at file offsets 0x18000..0x1AFFF for little-endian
encodings of selected RAM addresses. Cross-references the existing Ghidra TSV
listing only to label bytes as decoded instruction or .byte; that label is not
proof of runtime role. The input BIN and listing are never modified.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
BIN_PATH = ROOT / "03_Analyzy" / "RE_2026-10-22" / "ghidra_final" / "inputs" / "AC4329.bin"
LISTING_PATH = ROOT / "03_Analyzy" / "RE_2026-10-22" / "ghidra_final" / "AC4329" / "listing.tsv"
OUT_DIR = ROOT / "03_Analyzy" / "RE_2026-11-03" / "descriptor_scan"
START = 0x18000
END = 0x1B000
CONTEXT = 8
CLUSTER_GAP = 0x10

TARGETS = {
    0xE002: "E002",
    0xE0E6: "E0E6",
    0xE0EA: "E0EA",
    0xE0EE: "E0EE",
    0xE0F0: "E0F0",
    0xE252: "E252",
    0xE253: "E253",
    0xE254: "E254",
    0xE258: "E258",
    0xE2C4: "E2C4",
}


class ListingRow(NamedTuple):
    start: int
    end: int
    hex_bytes: str
    decode: str
    refs: str


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_listing(path: Path) -> tuple[dict[int, str], list[ListingRow]]:
    classes: dict[int, str] = {}
    rows: list[ListingRow] = []
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        next(stream, None)
        for line in stream:
            parts = line.rstrip("\r\n").split("\t", 3)
            if len(parts) < 3:
                continue
            try:
                offset = int(parts[0], 16)
                raw = bytes.fromhex(parts[1])
            except (ValueError, TypeError):
                continue
            if not raw:
                continue
            decode = parts[2]
            refs = parts[3] if len(parts) == 4 else ""
            category = "decoded-instruction" if decode.strip() != ".byte" else ".byte"
            for address in range(offset, offset + len(raw)):
                classes[address] = category
            rows.append(ListingRow(offset, offset + len(raw), parts[1].upper(), decode, refs))
    rows.sort(key=lambda row: row.start)
    return classes, rows


def find_row(rows: list[ListingRow], offset: int) -> ListingRow | None:
    for row in rows:
        if row.start <= offset < row.end:
            return row
        if row.start > offset:
            break
    return None


def scan(raw: bytes, classes: dict[int, str], rows: list[ListingRow]) -> list[dict[str, object]]:
    hits: list[dict[str, object]] = []
    stop = min(END, len(raw))
    for address, label in TARGETS.items():
        pattern = address.to_bytes(2, "little")
        pos = raw.find(pattern, START, stop)
        while pos >= 0:
            row = find_row(rows, pos)
            span_classes = {classes.get(pos + i, "unlisted") for i in range(2)}
            if span_classes == {"decoded-instruction"}:
                category = "inside-decoded-instruction"
            elif span_classes == {".byte"}:
                category = "listed-as-byte-data"
            elif span_classes == {"unlisted"}:
                category = "unlisted"
            else:
                category = "mixed"
            lo = max(START, pos - CONTEXT)
            hi = min(stop, pos + 2 + CONTEXT)
            hits.append(
                {
                    "offset": pos,
                    "ram_address": label,
                    "category": category,
                    "raw_context": raw[lo:hi].hex(" ").upper(),
                    "listing_row_start": f"{row.start:06X}" if row else "",
                    "listing_hex": row.hex_bytes if row else "",
                    "listing_decode": row.decode if row else "",
                    "listing_refs": row.refs if row else "",
                }
            )
            pos = raw.find(pattern, pos + 1, stop)
    hits.sort(key=lambda hit: int(hit["offset"]))
    return hits


def make_clusters(hits: list[dict[str, object]]) -> list[list[dict[str, object]]]:
    clusters: list[list[dict[str, object]]] = []
    for hit in hits:
        offset = int(hit["offset"])
        if not clusters or offset - int(clusters[-1][-1]["offset"]) > CLUSTER_GAP:
            clusters.append([hit])
        else:
            clusters[-1].append(hit)
    return clusters


def main() -> int:
    if not BIN_PATH.is_file() or not LISTING_PATH.is_file():
        raise FileNotFoundError(f"Required input missing: {BIN_PATH} or {LISTING_PATH}")
    raw = BIN_PATH.read_bytes()
    classes, rows = parse_listing(LISTING_PATH)
    hits = scan(raw, classes, rows)
    clusters = make_clusters(hits)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary_path = OUT_DIR / "ram_descriptor_scan.txt"
    csv_path = OUT_DIR / "ram_descriptor_hits.csv"
    if summary_path.exists() or csv_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing outputs in {OUT_DIR}")

    fields = [
        "offset",
        "ram_address",
        "category",
        "raw_context",
        "listing_row_start",
        "listing_hex",
        "listing_decode",
        "listing_refs",
    ]
    with csv_path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for hit in hits:
            row = dict(hit)
            row["offset"] = f'{int(row["offset"]):06X}'
            writer.writerow(row)

    counts: dict[str, dict[str, int]] = {}
    for label in TARGETS.values():
        per = [hit for hit in hits if hit["ram_address"] == label]
        counts[label] = {}
        for hit in per:
            category = str(hit["category"])
            counts[label][category] = counts[label].get(category, 0) + 1

    lines = [
        "AC4329 RAM-address descriptor scan",
        "===================================",
        "Read-only raw-byte scan; no BIN, Ghidra project, or existing report was modified.",
        f"Input: {BIN_PATH.relative_to(ROOT)}",
        f"Input size: {len(raw)} bytes; SHA-256: {sha256(raw)}",
        f"Range: offsets 0x{START:05X}..0x{END - 1:05X} (end exclusive 0x{END:05X})",
        f"Ghidra listing: {LISTING_PATH.relative_to(ROOT)}; DPP context remains unknown.",
        "",
        "Counts by RAM address:",
        "RAM address | Total | In decoded instruction | Listed byte data | Other/unlisted",
    ]
    for label in TARGETS.values():
        cats = counts[label]
        total = sum(cats.values())
        other = cats.get("unlisted", 0) + cats.get("mixed", 0)
        lines.append(
            f"{label} | {total} | {cats.get('inside-decoded-instruction', 0)} "
            f"| {cats.get('listed-as-byte-data', 0)} | {other}"
        )

    lines += ["", "Nearby match clusters:"]
    if not clusters:
        lines.append("No target little-endian address pairs occurred in the scanned range.")
    else:
        for index, cluster in enumerate(clusters, 1):
            start = int(cluster[0]["offset"])
            end = int(cluster[-1]["offset"]) + 2
            unique = sorted({str(hit["ram_address"]) for hit in cluster})
            labels = ", ".join(str(hit["ram_address"]) for hit in cluster)
            lines.append(
                f"Cluster {index}: 0x{start:05X}..0x{end - 1:05X}; "
                f"{len(cluster)} hits; {len(unique)} distinct addresses"
            )
            lines.append(f"  Labels: {labels}")
            for hit in cluster:
                offset = int(hit["offset"])
                lines.append(
                    f"  0x{offset:05X} {hit['ram_address']} [{hit['category']}]: "
                    f"{hit['raw_context']}"
                )
                if hit["listing_decode"]:
                    lines.append(
                        f"    Listing row 0x{hit['listing_row_start']}: "
                        f"{hit['listing_hex']} {hit['listing_decode']} {hit['listing_refs']}".rstrip()
                    )

    lines += [
        "",
        "Interpretation boundary:",
        "A little-endian RAM address in ROM can be an instruction operand, pointer, constant, or accidental byte "
        "sequence. Clustering and .byte classification nominate regions for targeted review; they do not establish "
        "a measurement table. Ghidra may have decoded data as instructions or vice versa. This scan assigns no "
        "physical units or diagnostic group/cell meanings.",
        f"Hit rows: {csv_path.relative_to(ROOT)}",
    ]
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {summary_path.relative_to(ROOT)} ({len(hits)} hits, {len(clusters)} clusters)")
    print(f"Wrote {csv_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
