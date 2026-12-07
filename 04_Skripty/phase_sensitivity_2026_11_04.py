"""Analyze the verified phase primitive without generating modified firmware."""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-04"
SOURCE = ROOT / "01_Originalni_dumpy/AM27C010@PLCC32(0).BIN"
MODEL_FILE = Path(__file__).with_name("verify_phase_fraction_2026_11_03.py")
spec = importlib.util.spec_from_file_location("phase_raw_model", MODEL_FILE)
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)


def main():
    original = SOURCE.read_bytes()
    before = hashlib.sha256(original).hexdigest()
    expected = b"".join(bytes.fromhex(h) for _, h, _ in model.INSTRUCTIONS)
    assert original[model.REGION_START:model.REGION_END_EXCLUSIVE] == expected
    rows = []
    monotonic_checks = 0
    for requested_rpm in (448, 768, 1000, 2000, 4000, 5856):
        # Synthetic period for a possible normal-range RPM calculation.
        d = 7500000 // requested_rpm
        assert 1 <= d <= 65535
        previous = None
        for a in range(256):
            result = model.execute_raw_word_model(d, 255-a)
            assert 0 <= result["F76E_u16"] <= (d+1)//2
            if previous is not None:
                step = previous - result["F76E_u16"]
                assert step in (d//512, (d+511)//512)
                monotonic_checks += 1
            previous = result["F76E_u16"]
        for a in (104, 170, 239):
            base = model.execute_raw_word_model(d, 255-a)["F76E_u16"]
            for delta in range(-8, 9):
                changed = a + delta
                assert 0 <= changed <= 255
                interval = model.execute_raw_word_model(d, 255-changed)["F76E_u16"]
                dt = interval - base
                rows.append({
                    "requested_rpm_for_synthetic_period": requested_rpm,
                    "D_synthetic": d, "software_rpm_for_D": 7500000//d,
                    "A_processed_phase_byte": a, "delta_A": delta,
                    "interval_before_counts": base, "interval_after_counts": interval,
                    "delta_interval_counts": dt,
                    "delta_as_percent_of_D": round(100*dt/d, 9),
                    "nominal_delta_us_IF_4us_per_count": dt*4,
                })
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == before
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "phase_sensitivity.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    report = {
        "date": "2026-11-04", "source_sha256_before_and_after": before,
        "raw_code_verified": "0x2CC0..0x2D0F",
        "raw_model_file": str(MODEL_FILE.relative_to(ROOT)),
        "synthetic_comparisons": len(rows), "monotonic_adjacent_byte_checks": monotonic_checks,
        "result": "Increasing processed phase byte A never increases F76E; adjacent step is floor(D/512) or ceil(D/512). No subtraction wrap occurs for tested u8 A and u16 D cases.",
        "limits": [
            "A is the processed per-slot byte, not automatically an unmodified ROM map cell.",
            "Only the 2CB8 branch's arithmetic primitive is modeled; later output limiting can change the final pin timing.",
            "D values are synthesized from 7500000/RPM, not live capture samples.",
            "4 us per count is a nominal inference, not a measured CPU clock.",
            "No absolute crank angle, BTDC offset, or physical load is assigned.",
        ],
        "modified_bin_written": False, "hardware_access": False,
    }
    (OUT / "phase_sensitivity.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"comparisons": len(rows), "adjacent_checks": monotonic_checks,
                      "passed": True, "input_unchanged": True}))


if __name__ == "__main__":
    main()
