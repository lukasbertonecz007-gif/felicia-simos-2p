"""Compare two assumed crank origins against the same group 018 drive.
Pure offline analysis. All generated files go under ignored Zaznamy.
"""

import argparse
import csv
import hashlib
import io
import json
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

from overit_adaptace_7016 import export, sources
from verify_g28_pairs_136m import advance_pointer
from verify_transient_e102_2026_12_04 import interpolate
from virtual_4326 import C167

ROOT = Path(__file__).resolve().parents[1]
PC = ROOT / "09_Diagnostika_C3/pc"
LOG = PC.parent / "Zaznamy/Rozbor_20261221_075048"
OUT = LOG.parent / "Predstih_7016_0_6"
ZIP = LOG / "Felicia_20261221_075048_399655.zip"
GRID = LOG / "Mrizka.json"


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def q(raw):
    return min(64, (raw + 17) // 4)


def nominal(raw, delta, width=48):
    # Positive degrees BTDC for the simplified D target, before scheduling.
    return (raw * 45 + (width - 90 + delta) * 128) / 128


def clamp(x):
    return max(0, min(255, x))


def slot(tr, raw):
    return clamp(raw + tr)


def delay(a, D):
    return ((D + 1) // 2 - (a * D + 256) // 512) & 65535


def read_trip():
    sys.path.insert(0, str(PC))
    from check_trip import inspect

    assert (
        sha(ZIP) == "13787b0bd7a189202dd2fd8112fe2dadce51b64b5ad3624826d96139f49ba2c0"
    )
    assert (
        sha(GRID) == "0e0cf15e2e26f748859f865ef84f2d50c7ab87ba651363c9b30d7cb3ed8d57be"
    )
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "replay.csv"
        report = inspect(ZIP, export=tmp)
        assert report["source"] == "AUTO" and report["road_mode"] == "spark"
        assert report["ecu_ids"] == [["047906030N", "SIMOS 2P", "7016", ""]]
        assert report["mechanical_tdc"] is report["spark_btdc"] is None
        assert report["timing_csv_verified"] and report["road_csv_verified"]
        assert tmp.read_bytes() == (LOG / "Mereni.csv").read_bytes()
        rows = list(
            csv.reader(io.StringIO(tmp.read_text(encoding="utf-8-sig")), delimiter=";")
        )[1:]
    raw = [r for r in rows if r[4] == "018"]
    assert len(raw) == 4850 and all(r[9] == "02" for r in raw)
    assert [bytes.fromhex(r[7])[0] for r in raw[4795:]] == [17, 13, 10] + [6] * 52
    assert [bytes.fromhex(r[7])[2:] for r in rows if r[4] == "005"] == [
        bytes([141, 101])
    ] * 2
    orig = list(
        csv.reader(
            (LOG / "Porovnani_jizdy.csv").open(encoding="utf-8-sig"), delimiter=";"
        )
    )[1:]
    assert len(orig) == len(raw)
    for r, old in zip(raw, orig):
        assert (r[1], r[3], r[5], r[7]) == (old[1], old[3], old[4], old[5])
    return orig[:4795]


def get_map():
    own, roms = sources()
    rom = roms[1]
    assert rom[0x1007F:0x10083] == b"7016"
    for start, stop in [
        (0x10AF6, 0x10B18),
        (0x1081D, 0x1082E),
        (0x111BA, 0x112BA),
        (0x3412, 0x346C),
        (0x19A2C, 0x19A70),
        (0x16CE8, 0x16CF0),
        (0xACF6, 0xAD20),
        (0x269C, 0x26AC),
        (0x4244, 0x4266),
    ]:
        assert all(r[start:stop] == rom[start:stop] for r in (own, *roms))
    assert rom[0x19A3C:0x19A44] == bytes.fromhex("F3F6A2F6F7F67CE6")
    assert rom[0x16CE8:0x16CF0] == bytes.fromhex("F3F2E9E2F7F2A2F6")
    assert rom[0x3432:0x3438] == bytes.fromhex("E6F5FF002057")
    assert rom[0x3442:0x3446] == bytes.fromhex("E6F48000")
    assert rom[0x345E:0x3462] == bytes.fromhex("F6F574F7")
    assert rom[0x10AF6:0x10AF8] == b"\x10\x00" and rom[0x1081D] == 16
    x = [int.from_bytes(rom[k : k + 2], "little") for k in range(0x10AF8, 0x10B18, 2)]
    y = list(rom[0x1081E:0x1082E])
    cells = [list(rom[a : a + 16]) for a in range(0x111BA, 0x112BA, 16)]
    return rom, x, y, cells


def hardware_checks(rom):
    vals = {}
    for b in range(256):
        c = C167(rom)
        c.memory[0xE2C5] = b
        c.block(0x19A44, 0x19E00)
        observed = c.memory[0xE67D]
        assert observed == q(b)
        vals.setdefault(observed, []).append(b)
        for D in [1542, 1875, 3348, 7500, 9375, 10190]:
            c.r[7] = 255 - b
            c.r[9] = 0
            c.put(0xF7C0, D)
            c.block(0x3412, 0x346C)
            assert c.get(0xF774) == delay(b, D)
    assert len(vals) == 61 and delay(173, 1875) == 304
    return vals


def extra(rom, n, p, t, i):
    c = C167(rom)
    c.memory.update({0xE24E: n >> 5, 0xE258: p, 0xE253: t, 0xE254: i})
    c.block(0x1593E, 0x15962)
    c.block(0x1521A, 0x1529A)
    return c.memory[0xE2CC] - 128


def groups(rows):
    for j, r in enumerate(rows):
        if j == 0 or j + 1 == len(rows):
            r["stable"] = False
        else:
            block = rows[j - 1 : j + 2]
            r["stable"] = (
                block[0]["rel"] == block[-1]["rel"]
                and max(z["rpm"] for z in block) - min(z["rpm"] for z in block) <= 96
                and max(z["map"] for z in block) - min(z["map"] for z in block) <= 2
            )
    return {
        "vše": rows,
        "klidné 28 až pod 58 kPa": [
            r for r in rows if r["rpm"] >= 992 and 28 <= r["map"] < 58 and r["stable"]
        ],
        "od 90 kPa": [r for r in rows if r["map"] >= 90],
        "od 90 kPa a od 3000 ot/min": [
            r for r in rows if r["map"] >= 90 and r["rpm"] >= 3000
        ],
        "od 90 kPa a pod 1984 ot/min": [
            r for r in rows if r["map"] >= 90 and r["rpm"] < 1984
        ],
        "záporná 018.3": [r for r in rows if r["trim"] < 0],
        "307–334": rows[306:334],
        "1733–1737": rows[1732:1737],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("No -O")
    orig = read_trip()
    rom, x, y, base = get_map()
    inverse = hardware_checks(rom)
    rawmap = [
        [
            "adresa",
            "ot_min",
            "kPa",
            "raw",
            "D_0_deg",
            "D_6_deg",
            "D_pred_koncem_48_ideal",
        ]
    ]
    for i, n in enumerate(x):
        for j, p in enumerate(y):
            v = base[i][j]
            rawmap.append(
                [
                    f"{0x111BA + 16 * i + j:05X}",
                    n,
                    p / 2,
                    v,
                    nominal(v, 0),
                    nominal(v, 6),
                    int(nominal(v, 0) > 0),
                ]
            )
    refgrid = {(n, p): (v, dt) for n, p, v, _, _, dt in json.loads(GRID.read_text())}

    @lru_cache(None)
    def lookup(n, p):
        line = [interpolate(p, y, row) for row in base]
        values = [interpolate(rpm, x, line) for rpm in range(n, n + 32)]
        t0 = extra(rom, n, p, 141, 101)
        assert refgrid[n, p] == (values, t0)
        return values, t0, extra(rom, n, p, 198, 122)

    @lru_cache(None)
    def trim_check(raw, tr):
        c = C167(rom)
        c.r[0] = 0xED00
        c.memory.update({0xE2C5: raw, 0xE2E9: tr + 128, 0xED01: 0})
        c.block(0xACF6, 0xAD20)
        c.r[2] = 0xF875
        index = advance_pointer(c, 0x269C)
        assert index == 0 and 255 - c.r[7] == slot(tr, raw)
        return 255 - c.r[7]

    sections = ("mapa", "T0", "q_pred_korekci", "T0_s_018_3", "q_s_018_3")
    csvout = [
        [
            "vzorek",
            "relace",
            "cas_SEC",
            "F4",
            "rpm_od",
            "rpm_do",
            "MAP_kPa",
            "018.3_minus_128",
            "q",
            "E2C5_min",
            "E2C5_max",
            "111BA_min",
            "111BA_max",
            "T0_posun",
            "shoda_mapa",
            "shoda_T0",
            "shoda_teply",
            "D_pred_koncem_48_ideal_q_s_018_3",
        ]
        + [
            f"{k}_D_{delta}_{w}_deg"
            for delta in [0, 6]
            for k in sections
            for w in ["min", "max"]
        ]
        + [f"casovac_D_{delta}_{w}_deg" for delta in [0, 6] for w in ["min", "max"]]
    ]
    report_rows = []
    worst = 0
    for ix, r in enumerate(orig, 1):
        coarse, p, k, Q = bytes.fromhex(r[5])
        n = coarse * 32
        assert (
            int(r[0]) == ix
            and n == int(r[6])
            and p / 2 == float(r[8].replace(",", "."))
        )
        tr = k - 128
        possible = inverse[Q]
        assert possible == list(range(int(r[13]), int(r[14]) + 1))
        v, dt, hot = lookup(n, p)
        v0 = [clamp(a + dt) for a in v]
        vh = [clamp(a + hot) for a in v]
        sets = [
            v,
            v0,
            possible,
            [slot(tr, a) for a in v0],
            [trim_check(b, tr) for b in possible],
        ]
        actual = [[min(g), max(g)] for g in sets]
        assert actual[0] == list(map(int, r[16:18])) and actual[1] == list(
            map(int, r[19:21])
        )
        assert actual[-1] == list(map(int, r[23:25]))
        matches = [bool(set(g) & set(possible)) for g in (v, v0, vh)]
        assert list(map(int, matches[:2])) == [int(r[21]), int(r[22])]
        # q is upstream. Compare possible input sets, never advance the
        # measurement relative to its own reference. Integer 1/128 degree scale.
        converted = []
        by_origin = []
        for delta in (0, 6):
            targets = [{nominal(a, delta) for a in s} for s in (v, v0, vh, possible)]
            by_origin.append([bool(s & targets[3]) for s in targets[:3]])
            assert by_origin[-1] == matches
            converted.append([nominal(a, delta) for pair in actual for a in pair])
        assert all(right - left == 6 for left, right in zip(*converted))
        conditional = sets[-1]
        decision = (
            "ano"
            if min(conditional) >= 120
            else "ne"
            if max(conditional) < 120
            else "část"
        )
        # Quantization sensitivity only: steady speed and a fixed 48 deg
        # window. D was NOT observed during this capture.
        angular = []
        for rpm in range(n, n + 32):
            D = (7500000 + rpm // 2) // rpm
            for b in conditional:
                ang = 48 - 180 * delay(b, D) / D
                worst = max(worst, abs(ang - nominal(b, 0)))
                angular.append(ang)
        ends = [min(angular), max(angular)]
        csvout.append(
            [
                ix,
                int(r[1]),
                r[2],
                r[5],
                n,
                n + 31,
                p / 2,
                tr,
                Q,
                *actual[2],
                *actual[0],
                dt,
                *map(int, matches),
                decision,
                *converted[0],
                *converted[1],
                *[round(z + d, 6) for d in [0, 6] for z in ends],
            ]
        )
        report_rows.append(
            {
                "i": ix,
                "rel": int(r[1]),
                "time": r[2],
                "rpm": n,
                "map": p / 2,
                "trim": tr,
                "q": Q,
                "sets": actual,
                "dt": dt,
                "matches": matches,
                "by_origin": by_origin,
                "decision": decision,
            }
        )
    assert lookup.cache_info().currsize == 2044 and worst < 0.12
    subsets = groups(report_rows)
    stats = {}
    for key, sub in subsets.items():
        stats[key] = {
            "n": len(sub),
            "negative": sum(r["trim"] < 0 for r in sub),
            "T0_matches_at_0_and_6": [
                sum(r["by_origin"][j][1] for r in sub) for j in (0, 1)
            ],
            "matches_base_T0_hot": [
                sum(r["matches"][j] for r in sub) for j in range(3)
            ],
            "before_end": {
                v: sum(r["decision"] == v for r in sub) for v in ("ano", "část", "ne")
            },
        }
    assert stats["vše"]["matches_base_T0_hot"] == [2397, 2681, 1628]
    assert stats["klidné 28 až pod 58 kPa"]["matches_base_T0_hot"] == [1525, 1680, 1058]
    assert stats["od 90 kPa"]["matches_base_T0_hot"][:2] == [132, 155]
    assert report_rows[1734]["sets"][-1] == [148, 151]
    summary = {
        "archive_sha": sha(ZIP),
        "lut_sha": sha(GRID),
        "rom_sha": hashlib.sha256(rom).hexdigest(),
        "input_018": 4850,
        "excluded": 55,
        "n": len(report_rows),
        "rpm_map_cases": lookup.cache_info().currsize * 32,
        "t1_max_abs_difference": worst,
        "trim_checks": trim_check.cache_info().currsize,
        "groups": stats,
        "width_deg": 48,
        "deltas": [0, 6],
        "different_matches": sum(
            r["by_origin"][0] != r["by_origin"][1] for r in report_rows
        ),
        "mechanical_TDC": None,
        "spark_measurement": None,
    }
    assert len({tuple(row[1:3]) for row in rawmap[1:]}) == 256
    assert all(len(row) == len(csvout[0]) for row in csvout)
    export(OUT / "Mapa_111BA.csv", rawmap, args.check)
    export(OUT / "Jizda_0_6.csv", csvout, args.check)
    export(OUT / "Overeni.json", summary, args.check)
    export(OUT / "Body.json", report_rows, args.check)
    template = Path(__file__).with_name("predstih_7016_porovnani.html.in")
    packed = [
        [
            r["time"],
            r["rpm"],
            r["map"],
            r["trim"],
            r["q"],
            r["sets"],
            r["matches"],
            r["decision"],
            r["rel"],
            r["by_origin"],
        ]
        for r in report_rows
    ]
    html = (
        template.read_text(encoding="utf-8")
        .replace(
            "/*DATA*/[]", json.dumps(packed, ensure_ascii=False, separators=(",", ":"))
        )
        .replace("/*MAP*/[]", json.dumps([x, y, base]))
    )
    assert "07:56:00.854" in html and "/*MAP*/" not in html
    if args.check:
        assert (OUT / "Porovnani.html").read_bytes() == html.encode()
    else:
        (OUT / "Porovnani.html").write_bytes(html.encode())
    print("OK", stats["vše"], stats["od 90 kPa"], "timer", worst)


if __name__ == "__main__":
    main()
