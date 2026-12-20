"""Replay existing 4326 images on identical inputs. Writes analysis CSV and JSON only."""
import csv
import json
from hashlib import sha256
from pathlib import Path

from virtual_4326 import C167, Lab, REF, OWN, inputs
from test_virtual_4326 import tables, grid, verify_sample
from verify_full_load_lambda_2026_12_04 import discrete
from verify_full_load_exit_fuel_2026_12_04 import steady_full_load_example

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-12-17"
FILES = {
    "V1": ("5WP4326_WOT_FUEL_V1_TEST_BRZDA.BIN", "143740ba4f152e9d7343da6f125b71bcaf03d0a3db2239237e28cb41b80ed729"),
    "V2": ("5WP4326_WOT_FUEL_V2_TEST.BIN", "286e26a3f7e52eb4a9bf994a55139fff05b153db377ac4c5751a9a8c425dee2d"),
    "V3": ("5WP4326_HIGH_LOAD_FUEL_V3_TEST.BIN", "bfc9ea9e417cdd61b6a832918dbfc59bde6d7d86f999e017cb54512cb6c21898"),
}
KEYS = ("base", "E291", "E0F0", "ramp", "E100", "E0EC", "E0E6", "pulse")
SHARED = ("branch", "pending", "active", "E2C4", "E2CC", "E2C5", "q", "slot", "offset_D", "offset_P")


def sources(images):
    stock = images[REF]
    assert sha256(stock).hexdigest() == "c852f0d413a6c8b5bdb2dda33b7c1fd7010ce78a486fbec67e8ca70bec179fa7"
    assert images[OWN][0x10000:] == stock[0x10000:]
    roms = {"serie": stock}
    offsets = {}
    for label, (filename, expected) in FILES.items():
        rom = (ROOT / "07_Testy_programatoru" / ("5WP4326_WOT_" + label) / filename).read_bytes()
        assert len(rom) == len(stock) == 131072 and sha256(rom).hexdigest() == expected
        changed = [i for i, (a, b) in enumerate(zip(stock, rom)) if a != b]
        assert all(0x10C50 <= i < 0x10C60 or i in (0x125EA, 0x125EB) or
                   (label == "V3" and 0x11EAC <= i < 0x120AC) for i in changed)
        offsets[label] = [f"{i:05X}" for i in changed]
        roms[label] = rom
    assert roms["V2"][0x10C50:0x10C60] == roms["V3"][0x10C50:0x10C60]
    cells = [i for i in range(0x11EAC, 0x120AC, 2) if stock[i:i+2] != roms["V3"][i:i+2]]
    assert len(cells) == 18
    return roms, dict(sha256={k: sha256(v).hexdigest() for k, v in roms.items()},
                      own_sha256=sha256(images[OWN]).hexdigest(), differences=offsets,
                      changed_words_11EAC=[f"{i:05X}" for i in cells])


class Comparison(Lab):
    def __init__(self, images, rom):
        # Preserve Lab's independent checks of the own and reference images first.
        super().__init__(images)
        self.rom = rom
        self.c = C167(rom)


def run_series(images, roms, maps, rpm, pressure, sequence):
    labs = {label: Comparison(images, rom) for label, rom in roms.items()}
    rows = []
    for i, (angle, tick) in enumerate(sequence, 1):
        row = dict(rpm=rpm, MAP_kPa=pressure/2, step=i, E275=angle, bank_tick=int(tick))
        for label, lab in labs.items():
            r = lab.step(rpm=rpm, map_raw=pressure, angle=angle, tick=tick)
            verify_sample(r, lab.rom, maps[label])
            if label == "serie":
                row.update({k: r[k] for k in SHARED})
            assert all(row[k] == r[k] for k in SHARED)
            row.update({label + "_" + k: r[k] for k in KEYS})
        assert row["serie_base"] == row["V1_base"] == row["V2_base"]
        assert row["V2_ramp"] == row["V3_ramp"]
        row["V2_minus_serie_T1"] = row["V2_pulse"] - row["serie_pulse"]
        row["V3_minus_V2_T1"] = row["V3_pulse"] - row["V2_pulse"]
        row["V3_minus_serie_pct"] = round(100 * (row["V3_pulse"] - row["serie_pulse"]) / row["serie_pulse"], 4)
        rows.append(row)
    return rows


def save_csv(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def fixed_points(rom, m, rpm, pressure):
    """All self-consistent E291 bytes in the selected temperature path."""
    base = grid(m["11EAC"], rpm, pressure)
    assert grid(m["1104A"], 104) == 128 and rom[0x101A5] == 0
    states = []
    for gain in range(256):
        fuel = base * gain // 128
        x = fuel * (rpm >> 5) // 256
        cell = grid(m["114D4"], x, 171-104)
        if gain == min(255, 256 * (rom[0x10193]+364) // (2*(104+cell+364))):
            states.append(dict(E291=gain, E0F0=fuel, E1EE=x, v114D4=cell))
    return states


def history_test(images, roms, maps, points):
    multiple, rows = [], []
    for label in ("serie", "V3"):
        for r in points:
            if not r["active"]:
                continue
            rpm, p = r["rpm"], int(2*r["MAP_kPa"])
            states = fixed_points(roms[label], maps[label], rpm, p)
            assert r[label+"_E291"] in {s["E291"] for s in states}
            if len(states) > 1:
                multiple.append(dict(image=label, rpm=rpm, MAP_kPa=p/2, states=states))
    # Play both histories in both images, including the counterpart with a unique solution.
    cases = sorted({(x["rpm"], int(2*x["MAP_kPa"])) for x in multiple})
    for rpm, target in cases:
        for label in ("serie", "V3"):
            solutions = fixed_points(roms[label], maps[label], rpm, target)
            for initial in (target-2, target+2):
                lab = Comparison(images, roms[label])
                for step, p in enumerate([initial]*10 + [target]*20, 1):
                    r = lab.step(rpm=rpm, map_raw=p, angle=149, tick=step == 1)
                    verify_sample(r, lab.rom, maps[label])
                    cell = next(x["value"] for x in r["lookups"] if x["table"] == "114D4")
                    rows.append(dict(image=label, rpm=rpm, target_kPa=target/2, start_kPa=initial/2,
                                     step=step, MAP_kPa=p/2, v114D4=cell, **{k: r[k] for k in KEYS}))
                assert r["active"] and r["E291"] in {s["E291"] for s in solutions}
                assert all(x["pulse"] == r["pulse"] and x["E291"] == r["E291"] for x in rows[-10:])
                if (rpm, target) == (3168, 196):
                    expected = (2044 if initial == 194 else 2062) if label == "serie" else 2108
                    assert r["pulse"] == expected
    return multiple, rows


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    images, inventory = inputs()
    roms, audit = sources(images)
    maps = {label: tables(inventory, rom) for label, rom in roms.items()}
    threshold = maps["serie"]["10CE0"]
    points = []
    rpms = [2144, 2240, 2528, 2880, 3024, 3168, 3488, 3744, 4000, 4448, 4832, 5216, 5856]
    for rpm in rpms:
        edge = discrete(threshold["nodes"][0], threshold["values"], rpm)
        for pressure in (160, 172, 178, 184, 190, 196, 202, 208):
            for angle in (edge-1, edge):
                seq = [(angle, j == 0) for j in range(10)]
                rows = run_series(images, roms, maps, rpm, pressure, seq)
                end = rows[-1]
                assert end["active"] == (angle == edge)
                for label in roms:
                    target = grid(maps[label]["10C50"], rpm) * 16 if end["active"] else 0
                    assert end[label + "_ramp"] == target
                    for key in KEYS:
                        assert len({r[label + "_" + key] for r in rows[-3:]}) == 1, (rpm, pressure, angle, label, key)
                if angle < edge:
                    assert end["serie_pulse"] == end["V1_pulse"] == end["V2_pulse"]
                if pressure <= 172 or rpm <= 2880:
                    assert end["V2_pulse"] == end["V3_pulse"]
                points.append(end)
    seq = [(a, j == 4) for j, a in enumerate([148]*3 + [149]*8 + [148]*9)]
    transition = run_series(images, roms, maps, 4000, 184, seq)
    assert transition[3]["pending"] == 1
    assert [r["active"] for r in transition] == [False]*4 + [True]*7 + [False]*9
    assert [r["V3_ramp"] for r in transition[11:17]] == [382, 300, 218, 136, 54, 0]
    at80 = run_series(images, roms, maps, 4000, 184, [(160, i == 0) for i in range(10)])[-1]
    assert [at80[k + "_pulse"] for k in roms] == [2033, 2054, 2074, 2133]
    old = {}
    for label, rom in roms.items():
        earlier = steady_full_load_example(rom)
        assert earlier["E0F0"] == at80[label + "_E0F0"] and earlier["G"] == at80[label + "_E0EC"]
        assert (earlier["E144"], earlier["E13E"]) == (4224, 32)
        # No saturation in this one example. Recompute from the neutral run's intermediates.
        before_gain = at80[label + "_E0F0"] * 4224 // 4096 + 32
        old[label] = before_gain * at80[label + "_E0EC"] // 2048 + 144
        assert old[label] == earlier["F742_final_model"]
    assert list(old.values()) == [2127, 2148, 2170, 2230]
    multiple, histories = history_test(images, roms, maps, points)
    audit.update(grid_points=len(points), matched_steps_per_rom=len(points)*10+len(transition)+10,
                 multiple_fixed_points=multiple, extra_history_steps=len(histories),
                 neutral_at_80_deg=at80, earlier_at_80_deg_T1=old, inventory=inventory["counts"],
                 matched_fields=SHARED, last_three_stable=KEYS,
                 settings=dict(coolant=171, intake=104, E25A=184, mode=3, E144=4096, E13E=0,
                               battery_T1=144, knock=128, D=1875, P=480))
    OUT.mkdir(exist_ok=True)
    save_csv("srovnani_4326.csv", points)
    save_csv("prechod_4000.csv", transition)
    save_csv("historie_tlaku.csv", histories)
    save_csv("historie_3168.csv", [x for x in histories if x["rpm"] == 3168 and x["target_kPa"] == 98])
    (OUT / "kontroly_4326.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(len(points), "points;", audit["matched_steps_per_rom"], "steps per image")


if __name__ == "__main__":
    main()
