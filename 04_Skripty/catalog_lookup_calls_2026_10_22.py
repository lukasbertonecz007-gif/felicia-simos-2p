from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RUN_ROOT = ROOT / "03_Analyzy" / "RE_2026-10-22"
DISASSEMBLY_DIR = RUN_ROOT / "disassembly"
DISASSEMBLY_REPORT = DISASSEMBLY_DIR / "disassembly_validation.json"
C166_COPY_DIR = ROOT / "08_Nastroje" / "RE_2026-10-22" / "c166-dis-binary"
GHIDRA_ROOTS = (
    RUN_ROOT / "ghidra_final",
    RUN_ROOT / "ghidra_v2",
    RUN_ROOT / "ghidra",
)
OUTPUT_DIR = RUN_ROOT / "catalog"
DPP0_VALUE = 4
MAX_BACKWARD_BYTES = 16

DUMPS = ("own_0", "OK4326", "AC4329")
HELPER_GROUPS = {
    0x01C264: "axis-candidate",
    0x01C2B4: "axis-candidate",
    0x01C302: "axis-candidate",
    0x01C354: "axis-candidate",
    0x01C3A8: "u8-1D-candidate",
    0x01C3C4: "u16-1D-candidate",
    0x01C3DE: "u8-2D-candidate",
    0x01C42C: "u16-2D-candidate",
}

DISASSEMBLY_LINE = re.compile(
    rb"^([0-9A-Fa-f]{8}) {2}([0-9A-Fa-f]{4,8})[ \t]+(.*)$"
)
GHDRA_CALL_TARGET = re.compile(r"\bCALLS?\b", re.IGNORECASE)
HEX_TOKEN = re.compile(r"0x([0-9A-Fa-f]+)")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def input_path_for_dump(dump: str) -> Path:
    if dump == "own_0":
        return ROOT / "01_Originalni_dumpy" / "AM27C010@PLCC32(0).BIN"
    if dump == "OK4326":
        return ROOT / "02_Stazene_podklady" / "OKSkodn___S.4326"
    if dump == "AC4329":
        matches = list(
            (ROOT / "01_Originalni_dumpy").glob("AM27C010@PLCC32*klimatizace*")
        )
        if len(matches) == 1:
            return matches[0]
    raise RuntimeError(f"Could not resolve unique input image for {dump}")


def parse_disassembly(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_bytes().splitlines(), start=1):
        match = DISASSEMBLY_LINE.match(line)
        if match is None:
            continue
        raw = bytes.fromhex(match.group(2).decode("ascii"))
        decoded = match.group(3).decode("ascii", "replace").strip()
        tokens = decoded.split()
        mnemonic = tokens[1] if tokens and tokens[0].upper() == "INCOMPLETE" and len(tokens) > 1 else (tokens[0] if tokens else "")
        records.append(
            {
                "offset": int(match.group(1), 16),
                "raw": raw,
                "raw_hex": raw.hex().upper(),
                "decoded": decoded,
                "mnemonic": mnemonic.upper(),
                "line_number": line_number,
            }
        )
    return records


def raw_calls(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []
    for record in records:
        raw = record["raw"]
        if len(raw) == 4 and raw[0] == 0xDA:
            target = (raw[1] << 16) | int.from_bytes(raw[2:4], "little")
            calls.append({**record, "target": target, "target_hex": f"0x{target:06X}"})
    return calls


def is_control_transfer(record: dict[str, Any]) -> bool:
    mnemonic = record["mnemonic"]
    if record["raw"][:1] == b"\xDA":
        return True
    return (
        mnemonic.startswith("CALL")
        or mnemonic.startswith("J")
        or mnemonic.startswith("RET")
        or mnemonic == "TRAP"
    )


def writes_r12(record: dict[str, Any]) -> bool:
    decoded = record["decoded"]
    if not decoded:
        return False
    operands = decoded.split(None, 1)
    if len(operands) < 2:
        return False
    destination = operands[1].split(",", 1)[0].strip().upper()
    return destination == "R12" or destination.startswith("R12.")


def find_argument_candidate(
    records: list[dict[str, Any]], call: dict[str, Any]
) -> dict[str, Any]:
    call_offset = call["offset"]
    prior_moves = [
        record
        for record in records
        if 0 < call_offset - record["offset"] <= MAX_BACKWARD_BYTES
        and record["raw"][:2] == b"\xE6\xFC"
        and len(record["raw"]) == 4
    ]
    if not prior_moves:
        return {
            "argument_status": "NO_RECENT_MOV_R12_IMMEDIATE",
            "argument_load_offset": "",
            "argument_load": "",
            "raw_pointer": "",
            "physical_if_DPP0_4conditional": "",
            "rejected_pointer_candidate": "",
            "blocking_instruction": "",
        }

    candidate = max(prior_moves, key=lambda record: record["offset"])
    literal = int.from_bytes(candidate["raw"][2:4], "little")
    between = [
        record
        for record in records
        if candidate["offset"] < record["offset"] < call_offset
    ]
    control = next((record for record in between if is_control_transfer(record)), None)
    overwrite = next((record for record in between if writes_r12(record)), None)
    undecoded = next((record for record in between if not record["decoded"]), None)
    candidate_label = f"0x{literal:04X}"
    argument_load = (
        f"MOV R12,#{candidate_label} @ 0x{candidate['offset']:05X}"
    )

    if control is not None:
        status = "REJECTED_CONTROL_FLOW_BARRIER"
        blocker = f"0x{control['offset']:05X} {control['mnemonic']}"
    elif overwrite is not None:
        status = "REJECTED_VISIBLE_R12_WRITE"
        blocker = f"0x{overwrite['offset']:05X} {overwrite['decoded']}"
    elif undecoded is not None:
        status = "REJECTED_UNDECODED_BARRIER"
        blocker = f"0x{undecoded['offset']:05X} {undecoded['raw_hex']}"
    else:
        status = "HEURISTIC_CANDIDATE"
        blocker = ""

    accepted = status == "HEURISTIC_CANDIDATE"
    physical = ""
    if accepted and literal < 0x4000:
        physical = f"0x{(DPP0_VALUE << 14) + literal:05X}"

    return {
        "argument_status": status,
        "argument_load_offset": f"0x{candidate['offset']:05X}",
        "argument_load": argument_load,
        "raw_pointer": candidate_label if accepted else "",
        "physical_if_DPP0_4conditional": physical,
        "rejected_pointer_candidate": candidate_label if not accepted else "",
        "blocking_instruction": blocker,
    }


def choose_ghidra_root() -> tuple[Path | None, dict[str, Any]]:
    attempts: list[dict[str, Any]] = []
    for candidate in GHIDRA_ROOTS:
        ready = True
        statuses: dict[str, str | None] = {}
        for dump in DUMPS:
            listing = candidate / dump / "listing.tsv"
            status_path = candidate / dump / "status.txt"
            if not listing.is_file() or not status_path.is_file():
                ready = False
                statuses[dump] = None
                continue
            status_text = status_path.read_text(encoding="utf-8", errors="replace")
            statuses[dump] = status_text
            if listing.stat().st_size < 1000 or "analysis_timed_out=false" not in status_text:
                ready = False
        attempts.append({"path": str(candidate), "ready": ready, "statuses": statuses})
        if ready:
            return candidate, {"selected": str(candidate), "attempts": attempts}
    return None, {"selected": None, "attempts": attempts}


def parse_ghidra_target(decoded: str) -> int | None:
    if not GHDRA_CALL_TARGET.search(decoded):
        return None
    tokens = HEX_TOKEN.findall(decoded)
    if not tokens:
        return None
    if len(tokens) >= 2 and len(tokens[0]) <= 2 and len(tokens[1]) <= 4:
        return (int(tokens[0], 16) << 16) | int(tokens[1], 16)
    return int(tokens[0], 16)


def read_ghidra_listing(path: Path | None) -> tuple[dict[int, dict[str, str]], dict[str, Any]]:
    if path is None:
        return {}, {"available": False}
    rows: dict[int, dict[str, str]] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            try:
                offset = int(row["offset"], 16)
            except (KeyError, ValueError):
                continue
            rows[offset] = row
    return rows, {
        "available": True,
        "path": str(path),
        "sha256": sha256(path.read_bytes()),
        "row_count": len(rows),
    }


def ghidra_crosscheck(
    call: dict[str, Any], rows: dict[int, dict[str, str]]
) -> dict[str, Any]:
    row = rows.get(call["offset"])
    if row is None:
        return {
            "ghidra_status": "NO_ROW_AT_CALL_OFFSET",
            "ghidra_decode": "",
            "ghidra_hex": "",
            "ghidra_target": "",
            "ghidra_confirms_target": False,
            "ghidra_hex_matches_call_bytes": False,
        }

    decoded = row.get("decode", "").strip()
    hex_text = re.sub(r"[^0-9A-Fa-f]", "", row.get("hex", "")).upper()
    ghidra_target = parse_ghidra_target(decoded)
    hex_matches = hex_text == call["raw_hex"]
    if ghidra_target == call["target"]:
        status = "CONFIRMS_TARGET"
    elif ghidra_target is not None:
        status = "CALL_TARGET_DIFFERS"
    elif decoded.lower().startswith(".byte"):
        status = "DATA_BYTE_OR_NO_CALL_DECODE"
    else:
        status = "NO_CALL_DECODE"

    return {
        "ghidra_status": status,
        "ghidra_decode": decoded,
        "ghidra_hex": hex_text,
        "ghidra_target": f"0x{ghidra_target:06X}" if ghidra_target is not None else "",
        "ghidra_confirms_target": ghidra_target == call["target"],
        "ghidra_hex_matches_call_bytes": hex_matches,
    }


def main() -> int:
    manifest = json.loads(DISASSEMBLY_REPORT.read_text(encoding="utf-8"))
    if not manifest.get("all_images_pass"):
        raise RuntimeError("Byte-faithful disassembly manifest does not report all_images_pass")
    opcode_table_path = C166_COPY_DIR / "c166_is.txt"
    opcode_table = opcode_table_path.read_bytes()
    calls_definitions = [
        line.decode("ascii", "replace")
        for line in opcode_table.splitlines()
        if line.startswith(b"DA\t")
    ]
    if len(calls_definitions) != 1 or "CALLS" not in calls_definitions[0]:
        raise RuntimeError("Could not verify the CALLS raw-opcode rule in copied c166_is.txt")
    manifest_images = {row["label"]: row for row in manifest["images"]}
    ghidra_root, ghidra_selection = choose_ghidra_root()
    ghidra_verification: dict[str, Any] = {"available": False}
    if ghidra_root is not None:
        verification_path = ghidra_root / "verification.json"
        if verification_path.is_file():
            verification_bytes = verification_path.read_bytes()
            verification = json.loads(verification_bytes)
            verification_results = {
                row["alias"]: row for row in verification.get("results", [])
            }
            all_exports_match = all(
                dump in verification_results
                and verification_results[dump].get("reconstructed_length") == 0x20000
                and verification_results[dump].get("all_exported_bytes_match") is True
                for dump in DUMPS
            )
            if not all_exports_match:
                raise RuntimeError(
                    "Selected Ghidra verification does not confirm all three 128 KiB exports"
                )
            ghidra_verification = {
                "available": True,
                "path": str(verification_path),
                "sha256": sha256(verification_bytes),
                "all_three_exports_match_128KiB": all_exports_match,
                "input_sha256_by_dump": {
                    dump: verification_results[dump].get("sha256")
                    for dump in DUMPS
                },
                "probe_counts_by_dump": {
                    dump: len(verification_results[dump].get("probes", {}))
                    for dump in DUMPS
                },
            }

    records_by_dump: dict[str, list[dict[str, Any]]] = {}
    calls_by_dump: dict[str, list[dict[str, Any]]] = {}
    ghidra_rows: dict[str, dict[int, dict[str, str]]] = {}
    ghidra_sources: dict[str, dict[str, Any]] = {}
    disassembly_sources: dict[str, dict[str, Any]] = {}
    current_source_hashes: dict[str, str] = {}

    for dump in DUMPS:
        manifest_row = manifest_images.get(dump)
        if manifest_row is None or not manifest_row["validation"]["pass"]:
            raise RuntimeError(f"Missing passing validation record for {dump}")
        source_path = input_path_for_dump(dump)
        source_bytes = source_path.read_bytes()
        source_hash = sha256(source_bytes)
        if len(source_bytes) != 0x20000:
            raise RuntimeError(f"{dump} source is not exactly 128 KiB")
        if source_hash != manifest_row["input_sha256"]:
            raise RuntimeError(f"{dump} source hash differs from the byte-faithful manifest")
        if manifest_row["validation"]["source_sha256"] != source_hash:
            raise RuntimeError(f"{dump} validation source hash does not match the current image")
        ghidra_source_hash = ghidra_verification.get("input_sha256_by_dump", {}).get(dump)
        if ghidra_verification.get("available") and ghidra_source_hash != source_hash:
            raise RuntimeError(f"{dump} Ghidra export does not match the current source image hash")
        current_source_hashes[dump] = source_hash
        path = DISASSEMBLY_DIR / f"{dump}.disassembly.txt"
        listing_bytes = path.read_bytes()
        if sha256(listing_bytes) != manifest_row["stdout_sha256"]:
            raise RuntimeError(f"Listing hash differs from byte-faithful manifest for {dump}")
        records = parse_disassembly(path)
        calls = raw_calls(records)
        for call in calls:
            offset = call["offset"]
            if source_bytes[offset : offset + len(call["raw"])] != call["raw"]:
                raise RuntimeError(
                    f"{dump} CALLS bytes at 0x{offset:05X} do not match the source image"
                )
        records_by_dump[dump] = records
        calls_by_dump[dump] = calls
        disassembly_sources[dump] = {
            "path": str(path),
            "sha256": sha256(listing_bytes),
            "input_path": str(source_path),
            "input_sha256": source_hash,
            "record_count": len(records),
            "raw_CALLS_opcode_count": len(calls),
        }

        ghidra_path = ghidra_root / dump / "listing.tsv" if ghidra_root else None
        rows, metadata = read_ghidra_listing(ghidra_path)
        ghidra_rows[dump] = rows
        ghidra_sources[dump] = metadata

    if ghidra_verification.get("available"):
        ghidra_verification["all_three_input_hashes_match_current_files"] = all(
            ghidra_verification.get("input_sha256_by_dump", {}).get(dump)
            == current_source_hashes[dump]
            for dump in DUMPS
        )

    targeted_calls: dict[str, dict[int, dict[str, Any]]] = {
        dump: {
            call["offset"]: call
            for call in calls_by_dump[dump]
            if call["target"] in HELPER_GROUPS
        }
        for dump in DUMPS
    }
    candidate_offsets = sorted(
        set().union(*(set(calls) for calls in targeted_calls.values()))
    )
    all_calls_by_dump = {
        dump: {call["offset"]: call for call in calls_by_dump[dump]}
        for dump in DUMPS
    }

    csv_rows: list[dict[str, Any]] = []
    combined_sites: list[dict[str, Any]] = []
    ghidra_counts: Counter[str] = Counter()
    helper_counts: dict[str, Counter[str]] = {
        dump: Counter() for dump in DUMPS
    }

    for offset in candidate_offsets:
        per_dump_targets = {
            dump: (
                all_calls_by_dump[dump][offset]["target_hex"]
                if offset in all_calls_by_dump[dump]
                else ""
            )
            for dump in DUMPS
        }
        target_values = [value for value in per_dump_targets.values() if value]
        if len(target_values) == len(DUMPS) and len(set(target_values)) == 1:
            site_status = "SAME_CALL_TARGET_IN_ALL_THREE"
        elif len(target_values) == len(DUMPS):
            site_status = "CALL_PRESENT_ALL_THREE_TARGETS_DIFFER"
        elif target_values:
            site_status = "CALL_PRESENT_IN_SUBSET"
        else:
            site_status = "NO_CALL_AT_SITE"

        combined_sites.append(
            {
                "call_offset": f"0x{offset:05X}",
                "own_0_target": per_dump_targets["own_0"],
                "OK4326_target": per_dump_targets["OK4326"],
                "AC4329_target": per_dump_targets["AC4329"],
                "cross_dump_site_status": site_status,
            }
        )

        for dump in DUMPS:
            call = targeted_calls[dump].get(offset)
            if call is None:
                continue
            helper_counts[dump][call["target_hex"]] += 1
            arg = find_argument_candidate(records_by_dump[dump], call)
            crosscheck = ghidra_crosscheck(call, ghidra_rows[dump])
            ghidra_counts[f"{dump}:{crosscheck['ghidra_status']}"] += 1
            csv_rows.append(
                {
                    "dump": dump,
                    "call_offset": f"0x{offset:05X}",
                    "call_raw_hex": call["raw_hex"],
                    "helper_target": call["target_hex"],
                    "helper_group_as_requested": HELPER_GROUPS[call["target"]],
                    "classification": "HEURISTIC_CANDIDATE",
                    "raw_call_decode": call["decoded"],
                    "argument_load": arg["argument_load"],
                    "argument_load_offset": arg["argument_load_offset"],
                    "raw_pointer": arg["raw_pointer"],
                    "physical_if_DPP0_4conditional": arg[
                        "physical_if_DPP0_4conditional"
                    ],
                    "rejected_pointer_candidate": arg[
                        "rejected_pointer_candidate"
                    ],
                    "argument_candidate_status": arg["argument_status"],
                    "blocking_instruction": arg["blocking_instruction"],
                    "own_0_target_at_same_offset": per_dump_targets["own_0"],
                    "OK4326_target_at_same_offset": per_dump_targets["OK4326"],
                    "AC4329_target_at_same_offset": per_dump_targets["AC4329"],
                    "cross_dump_site_status": site_status,
                    **crosscheck,
                }
            )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUTPUT_DIR / "lookup_call_candidates.csv"
    fieldnames = list(csv_rows[0].keys()) if csv_rows else []
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    site_path = OUTPUT_DIR / "callsite_cross_dump.csv"
    with site_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "call_offset",
                "own_0_target",
                "OK4326_target",
                "AC4329_target",
                "cross_dump_site_status",
            ],
        )
        writer.writeheader()
        writer.writerows(combined_sites)

    ghidra_only_rows: list[dict[str, Any]] = []
    for dump in DUMPS:
        for offset, row in ghidra_rows[dump].items():
            target = parse_ghidra_target(row.get("decode", ""))
            if target not in HELPER_GROUPS:
                continue
            fixed_call = all_calls_by_dump[dump].get(offset)
            if fixed_call is not None and fixed_call["target"] == target:
                continue
            ghidra_only_rows.append(
                {
                    "dump": dump,
                    "call_offset": f"0x{offset:05X}",
                    "ghidra_hex": re.sub(
                        r"[^0-9A-Fa-f]", "", row.get("hex", "")
                    ).upper(),
                    "ghidra_decode": row.get("decode", "").strip(),
                    "ghidra_target": f"0x{target:06X}",
                    "helper_group_as_requested": HELPER_GROUPS[target],
                    "fixedperl_target_at_same_offset": (
                        fixed_call["target_hex"] if fixed_call is not None else ""
                    ),
                    "classification": "HEURISTIC_CANDIDATE_GHIDRA_ONLY",
                    "argument_candidate_status": "NO_MATCHING_FIXEDPERL_CALL_BOUNDARY",
                }
            )

    ghidra_only_path = OUTPUT_DIR / "ghidra_only_call_candidates.csv"
    ghidra_only_fields = (
        list(ghidra_only_rows[0].keys())
        if ghidra_only_rows
        else [
            "dump",
            "call_offset",
            "ghidra_hex",
            "ghidra_decode",
            "ghidra_target",
            "helper_group_as_requested",
            "fixedperl_target_at_same_offset",
            "classification",
            "argument_candidate_status",
        ]
    )
    with ghidra_only_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=ghidra_only_fields)
        writer.writeheader()
        writer.writerows(ghidra_only_rows)

    ghidra_target_counts: dict[str, Counter[str]] = {
        dump: Counter() for dump in DUMPS
    }
    for dump in DUMPS:
        for row in ghidra_rows[dump].values():
            target = parse_ghidra_target(row.get("decode", ""))
            if target in HELPER_GROUPS:
                ghidra_target_counts[dump][f"0x{target:06X}"] += 1

    argument_status_counts = {
        dump: Counter(
            row["argument_candidate_status"]
            for row in csv_rows
            if row["dump"] == dump
        )
        for dump in DUMPS
    }
    ghidra_status_counts = {
        dump: Counter(
            row["ghidra_status"] for row in csv_rows if row["dump"] == dump
        )
        for dump in DUMPS
    }
    ghidra_confirmed_by_helper = {
        dump: Counter(
            row["helper_target"]
            for row in csv_rows
            if row["dump"] == dump and row["ghidra_confirms_target"]
        )
        for dump in DUMPS
    }
    ghidra_only_by_dump = Counter(row["dump"] for row in ghidra_only_rows)

    summary = {
        "report_type": "C166 lookup-helper callsite candidate index",
        "date": "2026-10-22",
        "inputs": {
            "byte_faithful_validation_report": {
                "path": str(DISASSEMBLY_REPORT),
                "sha256": sha256(DISASSEMBLY_REPORT.read_bytes()),
                "all_images_pass": manifest["all_images_pass"],
            },
            "CALLS_opcode_definition": {
                "path": str(opcode_table_path),
                "sha256": sha256(opcode_table),
                "source_line": calls_definitions[0],
                "raw_encoding_interpretation": "DA, followed by one segment byte and a little-endian 16-bit code offset",
            },
            "fixed_perl_listings": disassembly_sources,
            "ghidra_listing_selection": ghidra_selection,
            "ghidra_listings": ghidra_sources,
            "ghidra_export_verification": ghidra_verification,
        },
        "method": {
            "CALLS_identification": "Instruction-boundary records whose raw first opcode byte is 0xDA and whose raw bytes encode the segment plus little-endian 16-bit target; the fixedPerl CALLS text is retained as a decode comparison.",
            "argument_candidate": "Nearest preceding instruction record with raw bytes E6 FC imm16, beginning within 16 bytes before the call. Candidate is accepted only when no intervening decoded call/branch/return or visible R12 destination write is present.",
            "conditional_physical_address": "For an accepted 16-bit literal below 0x4000 only: (DPP0 << 14) + literal, shown as conditional on DPP0=4. This does not assert actual DPP state or object type.",
            "candidate_label": "Every row is HEURISTIC_CANDIDATE. Helper group labels reproduce the requested target grouping; they do not assert helper semantics.",
        },
        "limits": [
            "Linear disassembly may decode table bytes as instructions; candidates may therefore be code/data false positives.",
            "Calls may be missing if a real call is not represented as a CALLS instruction at the byte-faithful listing boundary or uses a different call opcode.",
            "The nearby MOV R12 literal is only a heuristic association; other implicit state and calling conventions are not modeled.",
            "The known cRw two-bit register-operand padding bug remains unpatched; indirect-register operand text in the disassembly may be wrong. The catalog uses raw E6 FC bytes for its literal candidates, while control-transfer and visible R12-write barriers use listing mnemonics.",
            "No function semantics, units, map dimensions, axis meanings, or calibration identities are inferred here.",
            "The selected Ghidra analysis was run without injected DPP context and is an independent static decode, not runtime proof.",
            "Ghidra-only calls are emitted as additional candidates; disagreement may reflect code/data classification or different instruction boundaries.",
        ],
        "requested_helpers": [
            {"target": f"0x{target:06X}", "group": group}
            for target, group in HELPER_GROUPS.items()
        ],
        "call_candidate_count": len(csv_rows),
        "unique_candidate_callsite_count": len(candidate_offsets),
        "per_dump": {
            dump: {
                "raw_CALLS_opcode_count": len(calls_by_dump[dump]),
                "targeted_call_count": len(targeted_calls[dump]),
                "targeted_counts_by_helper": dict(helper_counts[dump]),
                "argument_candidate_status_counts": dict(argument_status_counts[dump]),
                "ghidra_status_counts": dict(ghidra_status_counts[dump]),
                "ghidra_confirmed_targeted_call_count": sum(
                    1 for row in csv_rows
                    if row["dump"] == dump and row["ghidra_confirms_target"]
                ),
                "ghidra_confirmed_by_helper": dict(ghidra_confirmed_by_helper[dump]),
                "ghidra_targeted_call_count": sum(ghidra_target_counts[dump].values()),
                "ghidra_targeted_counts_by_helper": dict(ghidra_target_counts[dump]),
                "ghidra_only_call_candidate_count": ghidra_only_by_dump[dump],
            }
            for dump in DUMPS
        },
        "cross_dump_callsite_status_counts": dict(
            Counter(site["cross_dump_site_status"] for site in combined_sites)
        ),
        "cross_dump_callsite_presence_patterns": dict(
            Counter(
                "+".join(
                    dump
                    for dump in DUMPS
                    if site[f"{dump}_target"]
                )
                for site in combined_sites
            )
        ),
        "ghidra_only_call_candidate_count": len(ghidra_only_rows),
        "files": {
            "lookup_call_candidates_csv": str(csv_path),
            "callsite_cross_dump_csv": str(site_path),
            "ghidra_only_call_candidates_csv": str(ghidra_only_path),
            "human_summary_markdown": str(OUTPUT_DIR / "report.md"),
        },
    }
    report_lines = [
        "# Lookup helper callsite candidates",
        "",
        "This is a callsite index for review, not a map definition. Every catalog row is marked HEURISTIC_CANDIDATE; it does not assign function semantics, units, dimensions, or axis meanings.",
        "",
        f"Byte-faithful listings pass exact byte/address validation: {manifest['all_images_pass']}.",
        f"Ghidra listing source: {ghidra_selection['selected']}. Its status records DPP_context=UNKNOWN_NOT_INJECTED.",
        "",
        "| Dump | Raw CALLS opcodes | Targeted rows | Ghidra confirms | Ghidra target rows |",
        "|---|---:|---:|---:|---:|",
    ]
    for dump in DUMPS:
        report_lines.append(
            f"| {dump} | {len(calls_by_dump[dump])} | {len(targeted_calls[dump])} | "
            f"{sum(1 for row in csv_rows if row['dump'] == dump and row['ghidra_confirms_target'])} | "
            f"{sum(ghidra_target_counts[dump].values())} |"
        )
    report_lines.extend(
        [
            "",
            "| Helper target | Requested group | own_0 candidates | OK4326 candidates | AC4329 candidates | Ghidra confirmations own/OK/AC |",
            "|---|---|---:|---:|---:|---|",
        ]
    )
    for target, group in HELPER_GROUPS.items():
        target_hex = f"0x{target:06X}"
        report_lines.append(
            f"| {target_hex} | {group} | "
            f"{helper_counts['own_0'].get(target_hex, 0)} | "
            f"{helper_counts['OK4326'].get(target_hex, 0)} | "
            f"{helper_counts['AC4329'].get(target_hex, 0)} | "
            f"{ghidra_confirmed_by_helper['own_0'].get(target_hex, 0)}/"
            f"{ghidra_confirmed_by_helper['OK4326'].get(target_hex, 0)}/"
            f"{ghidra_confirmed_by_helper['AC4329'].get(target_hex, 0)} |"
        )
    report_lines.extend(
        [
            "",
            f"Across dumps: {len(candidate_offsets)} unique offsets; "
            f"{summary['cross_dump_callsite_status_counts'].get('SAME_CALL_TARGET_IN_ALL_THREE', 0)} "
            "have the same raw CALLS target in all three; "
            f"{summary['ghidra_only_call_candidate_count']} Ghidra-only target rows.",
            "",
            "Callsite presence: "
            + ", ".join(
                f"{pattern}: {count}"
                for pattern, count in summary[
                    "cross_dump_callsite_presence_patterns"
                ].items()
            )
            + ".",
            "",
            f"Ghidra export verification: {ghidra_verification.get('all_three_exports_match_128KiB', False)} for all three dumps, with {ghidra_verification.get('probe_counts_by_dump', {})} recorded probe counts.",
            "",
            "The nearby E6 FC imm16 is associated only when it begins within 16 bytes before the call and the interval has no decoded control transfer, visible R12 destination write, or undecoded record. The DPP0=4 physical address column is conditional arithmetic only.",
            "",
            "The cRw two-bit register-operand bug remains unpatched; indirect-register operand text may be wrong.",
            "",
            "Linear listings may include bytes from tables as apparent instructions. Ghidra disagreement can reflect code/data classification or different instruction boundaries. Review CSV rows and Ghidra status before treating any site as code.",
            "",
        ]
    )
    (OUTPUT_DIR / "report.md").write_text(
        "\n".join(report_lines), encoding="utf-8", newline="\n"
    )
    json_path = OUTPUT_DIR / "lookup_call_candidates.json"
    json_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        json.dumps(
            {
                "candidate_count": len(csv_rows),
                "unique_callsites": len(candidate_offsets),
                "ghidra_root": ghidra_selection["selected"],
                "catalog": str(OUTPUT_DIR),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        raise SystemExit(f"ERROR: {exc}")
