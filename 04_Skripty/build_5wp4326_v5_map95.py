"""Reproduce one offline 5WP4326 / 7014 test image and its comparison.

Run: python -B -X utf8 04_Skripty/build_5wp4326_v5_map95.py [--check] [--jizda]
No programmers, serial connections or firmware writes. An existing BIN must match.
"""

import argparse
import json
from functools import cache
from itertools import product
from pathlib import Path

import numpy as np
from build_5wp4326_wot_fuel_v1 import differing_offsets, stored_crc, verify_crc
from compare_virtual_4326_2026_12_17 import Comparison
from compare_virtual_4326_2026_12_17 import sources as previous
from overit_adaptace_7016 import LOGS, export, hashof
from test_virtual_4326 import tables, verify_sample
from verify_c166_crc_2026_10_24 import CRC_WORD_OFFSET as CK
from verify_full_load_exit_fuel_2026_12_04 import steady_full_load_example
from verify_transient_e102_2026_12_04 import read_axis, read_cells
from virtual_4326 import OWN, REF, Helper, inputs

if not __debug__:
    raise RuntimeError("Run without -O")

SRC = Path(__file__).resolve()
ROOT = SRC.parents[1]
OUT = ROOT / "07_Testy_programatoru/5WP4326_V5_MAP95"
PRIVATE = LOGS / "V5_MAP95"
BIN = OUT / "5WP4326_7014_V5_MAP95_TEST.BIN"
EXPECTED = "f4d9cb52e3753b58c76b901d8e81278a79e8257649facc6c0eb7d9f58231fc08"
ADDRESS = 0x11EAC
NAMES = ("7014", "V3", "V5", "50.TUN")
NS = (3488, 4000, 4448)
PS = (184, 196, 208)  # 92/98/104 kPa
NO_CHANGE = (
    "E2C4",
    "E2CC",
    "E2C5",
    "q",
    "slot",
    "offset_D",
    "offset_P",
    "active",
    "branch",
    "pending",
    "ramp",
    "E0EC",
    "E100",
    "E102",
    "E106",
)


def construct():
    images, inventory = inputs()
    prev, _ = previous(images)
    stock = images[REF]
    donor = images["TUN_5WP4352"]
    v3 = prev["V3"]
    assert (
        hashof(donor)
        == "268ff44e09c289ed3a6f39ba6a553b568f96aef7ebbee24053702d86d609b762"
    )
    assert stock[0x18000:0x18007] == b"5WP4326" and stock[0x1007F:0x10083] == b"7014"
    assert donor[0x18000:0x18007] == b"5WP4352"
    assert stock[0x18014:0x1801E] == b"047906030N"
    assert prev["serie"] == stock and v3[:0x10000] == stock[:0x10000] == donor[:0x10000]
    assert len(differing_offsets(stock, images[OWN])) == 2037
    assert stock[0x10000:] == images[OWN][0x10000:]
    assert all(
        len(r) == 131072 and verify_crc(r) == stored_crc(r)
        for r in (*prev.values(), donor, images["AC4329"])
    )
    x, y = read_axis(stock, 0x99A, 2), read_axis(stock, 0x7A1, 1)
    assert (
        len(x) == len(y) == 16
        and x[10:15] == [3168, *NS, 5216]
        and y[-4:] == [172, *PS]
    )
    for r in (v3, donor, images["AC4329"]):
        assert x == read_axis(r, 0x99A, 2) and y == read_axis(r, 0x7A1, 1)
        assert stock[0x111BA:0x112BA] == r[0x111BA:0x112BA]
    assert images["AC4329"][ADDRESS : ADDRESS + 512] == stock[ADDRESS : ADDRESS + 512]
    assert stock[0x10C50:0x10C60] == bytes([23]) * 16
    assert v3[0x10C50:0x10C60] == donor[0x10C50:0x10C60]
    # Restrict donor reads to 9 complete u16le samples. No transfer of code or flags.
    new = bytearray(stock)
    allowed = {CK, CK + 1}
    cells = [
        [
            "offset_hex",
            "ot_min",
            "kPa_abs",
            "serie_7014",
            "V3",
            "V5",
            "50_TUN",
            "delta_vuci_serii",
            "delta_pct",
        ]
    ]
    for rpm, p in product(NS, PS):
        a = ADDRESS + 2 * (16 * x.index(rpm) + y.index(p))
        new[a : a + 2] = donor[a : a + 2]
        allowed.update((a, a + 1))
        s, v, w, t = [
            int.from_bytes(b[a : a + 2], "little") for b in (stock, v3, new, donor)
        ]
        assert s < v < w == t
        cells.append(
            [f"{a:05X}", rpm, p // 2, s, v, w, t, w - s, round(100 * (w - s) / s, 5)]
        )
    new[CK : CK + 2] = verify_crc(new).to_bytes(2, "little")
    new = bytes(new)
    changed = differing_offsets(stock, new)
    assert len(new) == 131072 and len(changed) == 16 and changed <= allowed
    assert stored_crc(new) == verify_crc(new) == 0xDF05 and hashof(new) == EXPECTED
    assert new[:ADDRESS] == stock[:ADDRESS] and new[CK + 2 :] == stock[CK + 2 :]
    assert all(
        new[a : a + 2] == stock[a : a + 2]
        for a in range(ADDRESS, ADDRESS + 512, 2)
        if a not in allowed
    )
    touched = []
    for row in inventory["inventory"]:
        a, b = int(row["offset"], 16), int(row["byte_span_exclusive"], 16)
        if stock[a:b] != new[a:b]:
            touched.append(row["offset"])
    assert len(inventory["inventory"]) == 184 and touched == ["11EAC"]
    report = {
        "target": "5WP4326 / 047906030N / 7014",
        "purpose": "bench test only",
        "verified_on_vehicle": False,
        "target_unit_verified": False,
        "sha256": {
            k: hashof(v)
            for k, v in {
                **prev,
                "50.TUN": donor,
                "V5": new,
                "4329_7016": images["AC4329"],
                "4326_incomplete": images[OWN],
            }.items()
        },
        "size": len(new),
        "crc_stored_and_checked": f"{stored_crc(new):04X}",
        "diff_from_stock": {
            f"{i:05X}": f"{stock[i]:02X} -> {new[i]:02X}" for i in sorted(changed)
        },
        "tables_changed": touched,
        "nodes_changed": len(cells) - 1,
        "rpm": x,
        "pressure_half_kPa": y,
    }
    return images, inventory, (stock, v3, new, donor), report, cells


def mesh(blob, x, y):
    # Signed changes truncated toward zero. Pressure first, then RPM.
    table = np.array(read_cells(blob, 0x1EAC, 16, 16, 2), dtype=np.int64).reshape(
        (16, 16)
    )
    raw = np.arange(256)
    col = np.clip(np.searchsorted(y, raw, side="right") - 1, 0, 14)
    clipped = np.clip(raw, y[0], y[-1])
    a = table[:, col]
    d = table[:, col + 1] - a
    rows = a + np.sign(d) * (
        np.abs(d) * (clipped - np.array(y)[col]) // np.diff(y)[col]
    )
    rpm = np.arange(x[0], x[-1] + 1)
    i = np.clip(np.searchsorted(x, rpm, side="right") - 1, 0, 14)
    a = rows[i]
    d = rows[i + 1] - a
    return a + np.sign(d) * (
        np.abs(d) * (rpm - np.array(x)[i])[:, None] // np.diff(x)[i, None]
    )


def helper(blob, n, p):
    h = Helper(blob)
    h.run(0x1C2B4, 0x99A, n)
    h.run(0x1C354, 0x7A1, p)
    return h.run(0x1C42C, 0x1EAC)


def all_nodes(roms, report):
    x, y = report["rpm"], report["pressure_half_kPa"]
    grids = [mesh(blob, x, y) for blob in roms]
    old, _, new, don = grids
    d = new - old
    assert d.shape == (5409, 256) and np.all(d >= 0) and np.all(new <= don)
    assert np.all(np.diff(new, axis=1) >= 0)
    assert (
        not np.any(d[: 3168 - 448 + 1])
        and not np.any(d[5216 - 448 :])
        and not np.any(d[:, :173])
    )
    ii, jj = np.nonzero(d)
    fraction = d / old
    i, j = np.unravel_index(fraction.argmax(), d.shape)
    # Check all knots, neighbors and edges against the C167 lookup routines.
    test_n = {0, 1, 65535, 3171, 5213, i.item() + 448, 4736} | {
        k + s for k in x for s in (-1, 0, 1)
    }
    test_p = {0, 255, 190, 191, 189} | {k + s for k in y for s in (-1, 0, 1)}
    for n, p in product(test_n, test_p):
        ix = max(0, min(n, 5856) - 448)
        assert helper(roms[2], n, p) == new[ix, p], (n, p)
    assert (int(ii.min()) + 448, int(ii.max()) + 448, int(jj.min())) == (
        3171,
        5213,
        173,
    )
    return grids, {
        "tested_inside_rpm_axis": int(d.size),
        "changed": len(ii),
        "independent_C167_lookups": len(test_n) * len(test_p),
        "first_and_last_changed_rpm": [int(ii.min()) + 448, int(ii.max()) + 448],
        "first_changed_kPa": int(jj.min()) / 2,
        "peak_base_increase_pct": round(float(100 * fraction[i, j]), 6),
        "peak_rpm": int(i) + 448,
        "peak_kPa": int(j) / 2,
        "peak_old": int(old[i, j]),
        "peak_new": int(new[i, j]),
        "nondecreasing_with_pressure": True,
        "inside_stock_and_donor": True,
    }


def pct(v, s):
    return round(100 * (v - s) / s, 5)


def virtual(images, inv, roms):
    maps = [tables(inv, r) for r in roms]
    metrics = [
        "base",
        "E291",
        "E0F0",
        "ramp",
        "E0EC",
        "E0E6",
        "pulse",
        "E2C4",
        "E2C5",
        "slot",
    ]
    log = [
        [
            "ot_min",
            "MAP_kPa",
            "sani_C",
            "klapka_stupne",
            "plna_zatez_model",
            "varianta",
            *metrics,
            "pulse_vs_7014_pct",
            "pulse_vs_V3_pct",
        ]
    ]

    @cache
    def trial(n, p, air=104, angle=160):
        final = []
        for rom, m in zip(roms, maps, strict=True):
            sim = Comparison(images, rom)
            last = None
            for i in range(10):
                r = sim.step(
                    rpm=n,
                    map_raw=p,
                    angle=angle,
                    intake=air,
                    tick=(i == 0),
                    interval=round(7500000 / n),
                    short_interval=round(1920000 / n),
                )
                verify_sample(r, rom, m)
                if i == 9:
                    assert [r[k] for k in metrics] == last and r["E100"] == 0, (
                        n,
                        p,
                        air,
                        angle,
                    )
                last = [r[k] for k in metrics]
            final.append(r)
        s, v, w, t = final
        assert all(w[k] == s[k] for k in NO_CHANGE)
        assert w["active"] == (angle >= (144 if n >= 5216 else 149))
        assert w["base"] >= s["base"] and w["base"] <= t["base"]
        if n <= 3168 or n >= 5216 or p <= 172:
            assert all(w[k] == s[k] for k in metrics)
        for label, r in zip(NAMES, final, strict=True):
            log.append(
                [
                    n,
                    p / 2,
                    air * 0.75 - 48,
                    angle / 2,
                    int(r["active"]),
                    label,
                    *[r[k] for k in metrics],
                    pct(r["pulse"], s["pulse"]),
                    pct(r["pulse"], v["pulse"]),
                ]
            )
        return [r["pulse"] for r in final]

    rpms = [
        2240,
        2880,
        3168,
        3328,
        3488,
        3712,
        3872,
        4000,
        4224,
        4320,
        4448,
        4544,
        4672,
        4736,
        4864,
        5056,
        5216,
        5856,
    ]
    lines = []
    for air in [84, 104, 144]:
        for n in rpms:
            pulses = trial(n, 190, air, 160)
            lines.append([n, air * 0.75 - 48, *pulses])
    for n, p in product(
        [3168, 3488, 4000, 4448, 4736, 5216], [172, 173, 184, 190, 191, 196, 208]
    ):
        trial(n, p, 104, 160)
    for n in NS:
        trial(n, 190, 104, 148)
        trial(n, 190, 104, 149)
    assert trial(4448, 190, 104, 160) == [2202, 2341, 2372, 2428]
    assert trial(4448, 190, 104, 148) == [2033, 2111, 2189, 2189]
    reference = [steady_full_load_example(rom)["F742_final_model"] for rom in roms]
    assert reference == [2127, 2230, 2247, 2292]
    # In/out of full load at fixed RPM. Check that the ramp remains exactly stock.
    sims = [Comparison(images, rom) for rom in (roms[0], roms[2])]
    events = []
    for j, angle in enumerate(
        [20, 148, 149, 149, 149, 149, 149, 149, 148, 148, 148, 148, 148, 148]
    ):
        s, w = [
            sim.step(rpm=4000, map_raw=190, angle=angle, tick=j == 3) for sim in sims
        ]
        for r, i in [(s, 0), (w, 2)]:
            verify_sample(r, roms[i], maps[i])
        assert all(w[k] == s[k] for k in NO_CHANGE)
        events.append([angle, int(s["active"]), s["ramp"], s["pulse"], w["pulse"]])
    assert [a[1] for a in events] == [0] * 3 + [1] * 5 + [0] * 6 and events[-1][2] == 0
    return (
        log,
        lines,
        {
            "conditions": {
                "E253": 171,
                "E25A": 184,
                "voltage_V": 13.8,
                "E144": 4096,
                "E13E": 0,
                "neutral_knock": 128,
            },
            "runs": len(log) - 1,
            "steps_per_run": 10,
            "columns_at_95kPa": ["rpm", "IAT_C", *NAMES],
            "curves": lines,
            "alternate_adaptations_4000_92kPa": reference,
            "transition_columns": ["E275", "active", "E0FE", "pulse_stock", "pulse_v5"],
            "transition": events,
        },
    )


def replay(grids, candidate, check):
    """Pressure and engine speed only. No synchronized throttle, air mass or lambda in 018."""
    from porovnat_predstih_7016 import ZIP, read_trip, sha

    samples = read_trip()
    rows = [
        [
            "vzorek",
            "relace",
            "ms_ESP",
            "rpm_min",
            "rpm_max",
            "MAP_kPa",
            "018_3_minus128",
            *[f"11EAC_{v}_{end}" for v in NAMES for end in ("min", "max")],
            "V5_vs_7014_min_pct",
            "V5_vs_7014_max_pct",
            "V5_vs_V3_min_pct",
            "V5_vs_V3_max_pct",
            "pocet_otacek_se_zmenou_z_32",
        ]
    ]
    checks = set()
    definite = possible = neg = 0
    affected = []
    for i, r in enumerate(samples, 1):
        coarse, p, k, _ = bytes.fromhex(r[5])
        n = coarse * 32
        assert n == int(r[6]) and p / 2 == float(r[8].replace(",", "."))
        speeds = np.arange(n, n + 32)
        s, v, w, t = [mesh[np.clip(speeds, 448, 5856) - 448, p] for mesh in grids]
        assert [int(s.min()), int(s.max())] == list(map(int, r[25:27]))
        assert [int((v - s).min()), int((v - s).max())] == list(map(int, r[27:29]))
        count = int(np.count_nonzero(w != s))
        if count:
            possible += 1
            definite += int(count == 32)
            neg += int(k < 128)
            affected.append([i, n, p / 2, round(float(np.max(100 * (w - s) / s)), 4)])
            for j in range(32):
                if (n + j, p) not in checks:
                    assert helper(candidate, n + j, p) == w[j]
                    checks.add((n + j, p))
        rows.append(
            [
                i,
                int(r[1]),
                int(r[3]),
                n,
                n + 31,
                p / 2,
                k - 128,
                *[int(fn(a)) for a in (s, v, w, t) for fn in (np.min, np.max)],
                *[
                    round(float(fn(100 * (w - a) / a)), 6)
                    for a in (s, v)
                    for fn in (np.min, np.max)
                ],
                count,
            ]
        )
    assert len(samples) == 4795 and (definite, possible, neg) == (27, 29, 0)
    stats = {
        "zip_sha256": sha(ZIP),
        "recorded_SW": "7016",
        "sample_count": len(samples),
        "changed_certain": definite,
        "changed_possible_incl_certain": possible,
        "negative_018_3_in_possible": neg,
        "additional_lookups": len(checks),
        "scope": "11EAC evaluated at measured RPM intervals and pressure, not pulse duration or torque",
        "affected_columns": ["sample", "rpm_low", "MAP_kPa", "max_delta_vs_7014_pct"],
        "affected": affected,
    }
    export(PRIVATE / "Jizda.csv", rows, check)
    export(PRIVATE / "Jizda.json", stats, check)
    print("018", definite, possible, neg, len(checks))


def save(path, data, check):
    if check:
        if path.read_bytes() != data:
            raise ValueError(f"Neshoda {path}")
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        if path.suffix.upper() == ".BIN":
            try:
                with path.open("xb") as f:
                    f.write(data)
            except FileExistsError:
                if path.read_bytes() != data:
                    raise ValueError(f"Jiný soubor {path}. Nebyl přepsán.") from None
        else:
            path.write_bytes(data)
    assert path.read_bytes() == data


def main(check=False, jizda=False):
    images, inv, roms, report, cells = construct()
    grids, report["mesh"] = all_nodes(roms, report)
    matrix, lines, report["virtual"] = virtual(images, inv, roms)
    candidate = roms[2]
    template = SRC.with_suffix(".html.in").read_text(encoding="utf-8")
    marker = "/*DATA*/{}"
    assert template.count(marker) == 1
    data = {"hash": report["sha256"], "points": lines, "cells": cells[1:]}
    html = template.replace(
        marker, json.dumps(data, separators=(",", ":"), allow_nan=False)
    )
    if jizda:
        replay(grids, candidate, check)
    save(BIN, candidate, check)
    result = BIN.read_bytes()
    assert (
        result == candidate
        and hashof(result) == EXPECTED
        and verify_crc(result) == stored_crc(result)
    )
    export(OUT / "Bunky.csv", cells, check)
    export(OUT / "Model.csv", matrix, check)
    export(OUT / "Overeni.json", report, check)
    save(OUT / "Kontrola.html", html.encode("utf-8"), check)
    assert construct()[2] == roms
    print(BIN.name, len(result), hashof(result), report["crc_stored_and_checked"])
    print(report["mesh"], report["virtual"]["runs"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--check",
        action="store_true",
        help="porovnat všechny generované soubory bez zápisu",
    )
    cli.add_argument(
        "--jizda",
        action="store_true",
        help="místní porovnání s původním ZIP ze SW 7016",
    )
    main(**vars(cli.parse_args()))
