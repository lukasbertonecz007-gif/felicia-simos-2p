"""Index the newly identified non-interpolating lookup family.

Reuses the audited raw-callsite indexer, with new targets/output directory.
No existing catalogue, Ghidra database, or input BIN is written.
"""
import json
from pathlib import Path
import catalog_lookup_calls_2026_10_22 as indexer


def main():
    root = Path(__file__).resolve().parents[1]
    indexer.OUTPUT_DIR = root / "03_Analyzy/RE_2026-11-04/discrete_catalog"
    indexer.HELPER_GROUPS = {
        0x1C4BA: "discrete-first-axis-u8-candidate",
        0x1C4E0: "discrete-second-axis-u8-candidate",
        0x1C50A: "discrete-first-axis-u16-candidate",
        0x1C532: "discrete-1D-u8-candidate",
        0x1C53E: "discrete-1D-u16-candidate",
        0x1C54A: "discrete-2D-u8-candidate",
    }
    result = indexer.main()
    path = indexer.OUTPUT_DIR / "lookup_call_candidates.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["date"] = "2026-11-04"
    doc["scope_note"] = "New targets using existing validated index logic; calls and argument associations remain candidates, not automatic map definitions."
    path.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
