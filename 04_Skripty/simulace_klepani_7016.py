"""Offline trip replay: measured 018, independent isolated knock responses and recovery.
No drive data is stored in this source. Run with python -B -X utf8, optionally --check.
"""

import argparse
import csv
import json
from bisect import bisect_right
from collections import Counter
from functools import cache
from itertools import groupby, pairwise
from math import ceil, sqrt
from pathlib import Path
from typing import NamedTuple

from overit_adaptace_7016 import DRIVE, LOGS, export, hashof, sources, word
from porovnat_predstih_7016 import (
    GRID,
    ZIP,
    delay,
    get_map,
    hardware_checks,
    read_trip,
    sha,
    slot,
)
from verify_g28_pairs_136m import advance_pointer
from verify_transient_e102_2026_12_04 import interpolate
from virtual_4326 import C167, Helper

OUT = LOGS / "Klepani_7016_V3_50TUN"
SRC = Path(__file__).resolve()
STEP = 45 / 128
NAMES = ("serie7016", "V3", "50TUN")
TABLES = ("10DC1", "10DD1", "11DA8", "11950", "11990")
NEUTRAL = 128 * 256
B = 56  # hypothetical shared high byte of E1F0 before computing the stored threshold
if not __debug__:
    raise RuntimeError("Run without -O")


class Params(NamedTuple):
    reg: int
    strong: int
    recovery: int
    even: int
    odd: int
    bias: int
    cell: int

    def threshold(self, b=B, parity=0):
        adj = max(0, min(255, max(35, b) + self.bias))
        return min(255, adj * (self.odd if parity else self.even) // 32)


def ix(rom, axis, value):
    a = rom[axis + 1 : axis + 1 + rom[axis]]
    return max(0, bisect_right(a, value) - 1)


@cache
def lookup(rom, n, p):
    x = ix(rom, 0x106A2, n)
    y = ix(rom, 0x106EB, n)
    j = ix(rom, 0x10932, n) * 4 + ix(rom, 0x10943, p)
    return Params(
        rom[0x10DC1 + x],
        rom[0x10DD1 + x],
        word(rom, 0x11DA8 + 2 * y),
        rom[0x11950 + j],
        rom[0x11990 + j],
        rom[0x12590 + y] - 256,
        4 * ix(rom, 0x10948, n) + ix(rom, 0x10959, p),
    )


def changed(a, b):
    return [t for t, x, y in zip(TABLES, a, b) if x != y]


def limit(candidate, mean=128):
    # A9C2–AA6E, FD16.5=0, E2ED=255. E2DE=128, pair 2 is neutral or recovering in step.
    return max(85 << 8, (mean - 11) << 8, min(candidate, (mean + 16) << 8))


def adjust(k, adc, b=B, state=NEUTRAL, mean=128, parity=0):
    t = k.threshold(b, parity)
    if adc < t:
        v = min(NEUTRAL, state + k.recovery)
    else:
        v = max(0, state - 256 * (k.strong if adc > 2 * t else k.reg))
    return limit(v, mean)


def trim(w):
    return (w >> 8) - 128


def first(k, adc, b=B, parity=0):
    return trim(adjust(k, adc, b, parity=parity))


def verify_tables(roms):
    a, v, t = roms
    assert [r[0x1007F:0x10083] for r in roms] == [b"7016", b"7014", b"7014"]
    assert (
        hashof(t) == "268ff44e09c289ed3a6f39ba6a553b568f96aef7ebbee24053702d86d609b762"
    )
    for r in roms:
        for i, j in [
            (0xA352, 0xADDA),
            (0x1C264, 0x1C564),
            (0x10699, 0x106B3),
            (0x106EB, 0x106FC),
            (0x10932, 0x1095E),
            (0x10859, 0x1086C),
            (0x1137A, 0x113BA),
            (0x115E8, 0x117F0),
            (0x12590, 0x125A0),
            (0x10DB9, 0x10DC1),
        ]:
            assert r[i:j] == a[i:j], hex(i)
        assert r[0x1137A:0x1139A] == bytes([240, 116, 116, 116]) * 8
        assert r[0x1139A:0x113BA] == bytes([85]) * 32
        assert r[0x101D2:0x101D4] == bytes([11, 16])
        assert (
            r[0x100CA:0x100CC] == bytes([115, 35])
            and r[0x100F0] == 2
            and r[0x1019D] == 6
        )
        assert all(z >= 128 for z in r[0x12590:0x125A0])
    for start, length in [(0x10DC1, 32), (0x11950, 128), (0x11DA8, 32)]:
        assert a[start : start + length] == v[start : start + length]
    assert a[0xA78A:0xA790].hex() == "8d278a212510" and a[0xA7A0:0xA7A2].hex() == "fd05"
    assert a[0xA7A6:0xA7A8] == a[0xA7B0:0xA7B2] == bytes.fromhex("8180")
    assert a[0xA83C:0xA83E] == bytes.fromhex("1b49") and a[
        0xA7EE:0xA7F0
    ] == bytes.fromhex("fd0b")
    assert (
        a[0xAA98:0xAAB4].hex()
        == "9a0e1a50f3f8e9e243f8ebe29d03f7f8ebe20d04f3f8ebe2f7f8e9e2"
    )


@cache
def checked(rom, n, p):
    k = lookup(rom, n, p)
    c = C167(rom)
    c.memory.update({0xE24E: n, 0xE258: p, 0xE2E1: n, 0xE2E2: p, 0xE253: 141})
    c.block(0xA3C2, 0xA426)
    assert c.calls[0]["value"] == 116 and bool(c.get(0xFD1C) & 4) == (p >= 116)
    if p >= 116:
        assert (c.memory[0xE2DF], c.memory[0xE2E0]) == (k.reg, k.strong)
    h = Helper(rom)
    h.run(0x1C4BA, 0x6EB, n)
    h.run(0x1C4E0, 0x90A, p)
    assert h.run(0x1C53E, 0x1DA8) == k.recovery
    assert h.run(0x1C532, 0x2590) == 256 + k.bias
    h.run(0x1C4BA, 0x932, n)
    h.run(0x1C4E0, 0x943, p)
    assert (h.run(0x1C54A, 0x1950), h.run(0x1C54A, 0x1990)) == (k.even, k.odd)
    return k


def check_slice(rom, n, p, adc, b, state, mean, raw):
    """Independent instruction slices, slot 0. Bridge only known boundary opcodes and RAM inputs."""
    k = checked(rom, n, p)
    assert p >= 116
    c = C167(rom)
    c.r[0] = 0xED00
    c.memory.update(
        {
            0xE24E: n,
            0xE258: p,
            0xE2E1: n,
            0xE2E2: p,
            0xE253: 141,
            0xE2D2: mean,
            0xE2ED: 255,
            0xE2DE: 128,
            0xE2C5: raw,
            0xF81F: adc,
            0xE2EB: 128,
            0xED01: 0,
        }
    )
    c.put(0xE1F8, state)
    c.put(c.r[0] + 6, k.recovery)
    c.block(0xA3C2, 0xA426)
    # Calculate the threshold as if loaded in the preceding update with the same indices.
    c.block(0xA73C, 0xA75C)
    assert c.r[4] == k.recovery
    c.block(0xA806, 0xA80A)
    c.r[8] = max(c.r[8], b)
    c.r[9] = k.even
    c.block(0xA826, 0xA83C)
    c.put(0xFE0E, c.r[4] * c.r[9])  # MULU
    c.block(0xA83E, 0xA846)
    c.block(0xA858, 0xA864)
    assert c.r[4] == k.threshold(b)
    c.memory[0xE2F0] = c.r[4]
    c.r[5] = 0  # selected slot
    c.block(0xA778, 0xA78A)
    if c.carry:  # JMPR C at A78A, FD42.1=0
        c.r[4] = 0
        c.block(0xA7DC, 0xA7EE)
        if not c.carry and c.flags[0] != c.flags[1]:
            c.block(0xA7F0, 0xA7F4)
    else:
        c.block(0xA790, 0xA7A0)
        reg = bool(c.carry or c.flags[0] == c.flags[1])
        pc = 0xA7AC if reg else 0xA7A2
        c.block(pc, pc + 4)
        c.r[8] = (-c.r[8]) & 65535  # NEG
        c.block(pc + 6, pc + 8)
        c.r[4] = 0  # MOVB RL4,[R0]
        c.block(0xA7B6, 0xA7C6)
    c.block(0xA976, 0xAA6E)
    result = adjust(k, adc, b, state, mean)
    assert c.r[7] == result and c.byte(8) == (result >> 8)
    c.memory[0xE2E9] = c.byte(8)
    c.block(0xAA76, 0xAA8E)
    assert c.r[7] == result
    if c.get(0xFD1C) & 32:
        c.block(0xAA98, 0xAAB4)
    assert c.memory[0xE2E9] == (result >> 8)
    c.block(0xACF6, 0xAD20)
    c.r[2] = 0xF875
    assert advance_pointer(c, 0x269C) == 0
    a = 255 - c.r[7]
    assert a == slot(trim(result), raw)
    D = round(7500000 / (n * 32))
    c.put(0xF7C0, D)
    c.r[9] = 0
    c.block(0x3412, 0x346C)
    assert c.get(0xF774) == delay(a, D)
    return result


def validate(roms):
    verify_tables(roms)
    tested = 0
    for rom in roms:
        for n in [70, 98, 106, 112, 119, 135, 137, 148, 152]:
            p = 145 if n == 152 else 190
            k = checked(rom, n, p)
            for b in [35, 56, 115]:
                t = k.threshold(b)
                for adc in sorted(
                    {
                        i
                        for i in [0, t - 1, t, t + 1, 2 * t, 2 * t + 1, 255]
                        if 0 <= i <= 255
                    }
                ):
                    for state, mean in [(NEUTRAL, 128), (122 * 256 + 125, 125)]:
                        check_slice(rom, n, p, adc, b, state, mean, 173)
                        tested += 1
    return tested


@cache
def sensitivity(a, b):
    # All legal pairs of E1F0 high byte (after floor/ceiling) and F81F.
    # An incidence over this artificial grid is not a probability.
    if a[:2] + a[3:6] == b[:2] + b[3:6]:
        return 0, 0
    values = {
        first(b, adc, bg) - first(a, adc, bg)
        for bg in range(35, 116)
        for adc in range(256)
    }
    return min(values), max(values)


@cache
def held_bounds(a, b, n, p):
    # Immediately after a refresh check only. Never carry the previous sampled state blindly.
    flags = set()
    cells = set()
    for m in range(n - 1, n + 2):
        for u in range(p - 5, p + 6):
            aa, bb = lookup(a, m, u), lookup(b, m, u)
            cells.add(aa.cell)
            hit, ret = False, False
            if u >= 116:
                hit = bool(sensitivity(aa, bb)[1])
                ret = aa.recovery != bb.recovery
            flags.add((int(hit), int(ret), int(u >= 116)))
    return [v for col in zip(*flags) for v in (min(col), max(col))], sorted(cells)


@cache
def representatives(a, b):
    # Exact partition of the 81 x 256 common inputs. Each distinct pair of
    # pre-limit increments needs just one witness, for any prior word/mean.
    result = {}
    for bg in range(35, 116):
        t = a.threshold(bg)
        u = b.threshold(bg)
        for adc in range(256):
            da = a.recovery if adc < t else -256 * (a.strong if adc > 2 * t else a.reg)
            db = b.recovery if adc < u else -256 * (b.strong if adc > 2 * u else b.reg)
            result.setdefault((da, db), (adc, bg))
    return result


@cache
def conditional(a, b, observed):
    """One same-bin update with common prior word/mean and no extra pair limit.
    Return outer bounds, not a reconstruction of any hidden state history.
    """
    vals = set()
    for (da, db), (adc, bg) in representatives(a, b).items():
        for mean in range(85, 129):
            # Invert the monotone saturated stock update into a word interval.
            lower = max(85, mean - 11)
            upper = min(128, mean + 16)
            target = 128 + observed
            if target < lower or target > upper:
                continue
            left = 85 * 256 if target == lower else max(85 * 256, target * 256 - da)
            right = (
                NEUTRAL
                if target == upper
                else min(NEUTRAL, (target + 1) * 256 - 1 - da)
            )
            if right < left:
                continue
            for w in (left, right):
                assert trim(adjust(a, adc, bg, w, mean)) == observed
                value = trim(adjust(b, adc, bg, w, mean))
                assert value == trim(limit(max(0, min(NEUTRAL, w + db)), mean))
                vals.add(value)
    assert vals
    return min(vals), max(vals)


def replay_bounds(ac, tun, n, p, tr):
    if p < 116:
        return [None] * 4
    direct = conditional(lookup(ac, n, p), lookup(tun, n, p), tr)
    spans = [
        conditional(lookup(ac, m, u), lookup(tun, m, u), tr)
        for m in range(n - 1, n + 2)
        for u in range(max(p - 5, 116), p + 6)
    ]
    return [*direct, min(s[0] for s in spans), max(s[1] for s in spans)]


def replay_counts(group):
    c = Counter()
    for r in group:
        lo, hi, x, y = r["linked"]
        if lo is None:
            c["outside"] += 1
            continue
        assert lo <= r["tr"] <= hi
        for sign, u, v in [("direct", lo, hi), ("held_if_open", x, y)]:
            c[f"{sign}_delta_{u - r['tr']}_{v - r['tr']}"] += 1
    return dict(c)


def samples(roms):
    ac, _v3, tun = roms
    orig = read_trip()
    stock, x, y, base = get_map()
    assert stock == ac
    inverse = hardware_checks(ac)
    grid = {(n, p): m for n, p, m, _, _, _ in json.loads(GRID.read_text())}
    fuelpath = DRIVE / "vzorky.csv"
    assert (
        sha(fuelpath)
        == "ee3a4bf7565e0a8bc890e4f26e0c78dbb0b66e6dcee33b810d6785233ce1e5ce"
    )
    with fuelpath.open(encoding="utf-8-sig") as f:
        fuel = list(csv.reader(f, delimiter=";"))[1:]

    @cache
    def map111ba(n, p):
        line = [interpolate(p, y, row) for row in base]
        values = [interpolate(n * 32 + j, x, line) for j in range(32)]
        assert grid[n * 32, p] == values
        return min(values), max(values)

    keys = {}
    points = []
    cols = [
        "vzorek",
        "relace",
        "ms_od_prvniho",
        "cas_PC",
        "F4",
        "ot_od",
        "ot_do",
        "MAP_kPa",
        "018.3_minus128",
        "018.4",
        "111BA_min",
        "111BA_max",
        "E2C5_min",
        "E2C5_max",
        "slot0_z_018_podminene_min",
        "slot0_z_018_podminene_max",
        "zmeny_bez_drzeneho_indexu",
        "tepla_tlakova_brana",
        "odlisny_zasah_drzeni_min",
        "odlisny_zasah_drzeni_max",
        "odlisny_navrat_drzeni_min",
        "odlisny_navrat_drzeni_max",
        "brana_drzeni_min",
        "brana_drzeni_max",
        "bunky_drzeni",
        "jednorazove_delta_min_krok",
        "jednorazove_delta_max_krok",
        "jednorazove_delta_max_stupne_D",
    ]
    for name in NAMES:
        cols.extend(
            name + "_" + z
            for z in [
                "10DC1",
                "10DD1",
                "11DA8",
                "11950",
                "11990",
                "12590",
                "bunka",
                "T_pri_B56",
                "ADC_0",
                "ADC_92",
                "ADC_100",
                "ADC_200",
                "navrat_po_100_kroku_slotu",
            ]
        )
    cols += [
        "TUN_zaklad_palivo_min_delta",
        "TUN_zaklad_palivo_max_delta",
        "V3_zaklad_palivo_min_delta",
        "V3_zaklad_palivo_max_delta",
        "spolecny_10C50_delta_min_je_li_zvolen",
        "spolecny_10C50_delta_max_je_li_zvolen",
        "V3_korekce_shodny_predchozi_stav",
        "TUN_korekce_shodny_predchozi_stav_min",
        "TUN_korekce_shodny_predchozi_stav_max",
        "TUN_korekce_s_drzenim_pri_povoleni_min",
        "TUN_korekce_s_drzenim_pri_povoleni_max",
    ]
    rows = [cols]
    for i, (r, f) in enumerate(zip(orig, fuel, strict=True), 1):
        n, p, byte, q = bytes.fromhex(r[5])
        tr = byte - 128
        ms = int(r[3]) - int(orig[0][3])
        assert (
            r[:2] + [r[3], r[6], r[7], r[8], r[10], r[12]] == f[:8] and int(r[0]) == i
        )
        assert (
            tr == int(r[10])
            and n * 32 == int(r[6])
            and p / 2 == float(r[8].replace(",", "."))
        )
        lo, hi = map111ba(n, p)
        assert [lo, hi] == list(map(int, r[16:18]))
        u, v = inverse[q][0], inverse[q][-1]
        assert [u, v] == list(map(int, r[13:15]))
        sl = [slot(tr, u), slot(tr, v)]
        assert sl == list(map(int, r[23:25]))
        pars = tuple(checked(m, n, p) for m in roms)
        a, b, c = pars
        assert a == b
        ch = changed(a, c)
        assert ",".join(ch) == f[14]
        bounds, cells = held_bounds(ac, tun, n, p)
        gate = p >= 116
        extent = sensitivity(a, c) if gate else (None, None)
        fuel_delta = list(map(int, f[8:14]))
        idx = keys.setdefault(pars, len(keys))
        rec = {
            "i": i,
            "r": int(r[1]),
            "s": ms,
            "time": r[2],
            "n": n * 32,
            "p": p / 2,
            "tr": tr,
            "q": q,
            "lo": lo,
            "hi": hi,
            "u": u,
            "v": v,
            "j": idx,
            "changes": ch,
            "range": extent,
            "cells": cells,
            "bounds": bounds,
            "fuel": fuel_delta,
            "linked": replay_bounds(ac, tun, n, p, tr),
        }
        points.append(rec)
        row = [
            i,
            rec["r"],
            ms,
            r[2],
            r[5],
            n * 32,
            n * 32 + 31,
            p / 2,
            tr,
            q,
            lo,
            hi,
            u,
            v,
            *sl,
            ",".join(ch),
            int(gate),
            *bounds,
            ",".join(map(str, cells)),
            *extent,
            extent[1] * STEP if gate else None,
        ]
        for k in pars:
            sims = [first(k, z) for z in [0, 92, 100, 200]]
            steps = ceil(-sims[2] * 256 / k.recovery)
            row.extend([*k, k.threshold(), *(sims + [steps] if gate else [None] * 5)])
        rows.append(row + fuel_delta + [tr if gate else None, *rec["linked"]])
    assert len(points) == 4795 and len(grid) == 2044
    return points, list(keys), rows


def counts(items):
    def total(fn):
        return sum(bool(fn(r)) for r in items)

    return {
        "n": len(items),
        "negative": total(lambda r: r["tr"] < 0),
        "any_index": total(lambda r: r["changes"]),
        "negative_with_change": total(lambda r: r["tr"] < 0 and r["changes"]),
        "delta_possible": total(lambda r: r["range"][1]),
        "recovery_different": total(lambda r: r["changes"] and r["p"] >= 58),
        "regular_changed": total(lambda r: "10DC1" in r["changes"] and r["p"] >= 58),
        "strong_changed": total(lambda r: "10DD1" in r["changes"] and r["p"] >= 58),
        "threshold_changed": total(lambda r: "11950" in r["changes"] and r["p"] >= 58),
        "held_bounds": [sum(r["bounds"][i] for r in items) for i in range(6)],
        "responses": dict(
            Counter(
                "mimo" if r["range"][1] is None else str(r["range"][1]) for r in items
            )
        ),
    }


def episodes(points):
    out = [
        [
            "relace",
            "od",
            "do",
            "cas_od",
            "cas_do",
            "vzorku",
            "min_kroku",
            "ot_od",
            "ot_do",
            "kPa_min",
            "kPa_max",
            "vzorku_zmenene_indexy",
        ]
    ]
    for (rel, neg), group in groupby(points, key=lambda r: (r["r"], r["tr"] < 0)):
        if not neg:
            continue
        a = list(group)
        out.append(
            [
                rel,
                a[0]["i"],
                a[-1]["i"],
                a[0]["time"],
                a[-1]["time"],
                len(a),
                min(r["tr"] for r in a),
                min(r["n"] for r in a),
                max(r["n"] for r in a) + 31,
                min(r["p"] for r in a),
                max(r["p"] for r in a),
                sum(bool(r["changes"]) for r in a),
            ]
        )
    assert len(out) == 30 and sum(r[5] for r in out[1:]) == 155
    return out


def pulse(roms, points, offset, verify=False):
    """Illustrative slot clock: 1 evaluation per 720 crank degrees. Stop before a new learned bin.
    After the injected first pulse it is sufficient that the following samples stay below threshold.
    """
    sub = points[329:333]
    assert all(r["p"] == 95 and r["r"] == 2 and r["tr"] == 0 for r in sub)
    st = [NEUTRAL] * 3
    held = 135
    data = []
    cycles = 0
    for a, b in pairwise(sub):
        dt = b["s"] - a["s"]
        n0, n1 = a["n"] + offset, b["n"] + offset
        before = cycles
        cycles += dt * (n0 + n1) / 240000
        # The target slot is arbitrarily synchronized to point 330.
        while len(data) <= cycles:
            need = (len(data) - before) * 120000
            t = 2 * need / (n0 + sqrt(n0 * n0 + 2 * (n1 - n0) * need / dt))
            rpm = n0 + (n1 - n0) * t / dt
            assert -1e-8 <= t <= dt + 1e-8
            n = int(rpm // 32)
            if abs(n - held) >= 2:
                held = n
            ms = a["s"] - sub[0]["s"] + t
            ks = [checked(rom, held, 190) for rom in roms]
            assert all(k.cell == 27 for k in ks)
            adc = 100 if not data else 0  # 0 stands for any sub-threshold result
            for j, (k, rom) in enumerate(zip(ks, roms)):
                # Pair 0/2 move together with silent subsequent updates, the other pair stays neutral.
                # Any normal lag of the mean between 123 and 128 is non-binding here.
                mean = (2 * (st[j] >> 8) + 256) // 4
                result = adjust(k, adc, B, st[j], mean)
                assert all(
                    adjust(k, adc, B, st[j], m) == result for m in range(123, 129)
                )
                if verify:
                    assert (
                        check_slice(rom, held, 190, adc, B, st[j], mean, 173) == result
                    )
                st[j] = result
            assert st[0] == st[1]
            data.append(
                [
                    len(data),
                    round(ms, 3),
                    round(rpm, 2),
                    held * 32,
                    ks[0].recovery,
                    ks[2].recovery,
                    *st,
                    *map(trim, st),
                    round(STEP * (trim(st[2]) - trim(st[0])), 6),
                ]
            )
    return data


def fixed_test(roms, points):
    result = {}
    for i in [320, 330, 334, 335, 512, 1735]:
        r = points[i - 1]
        sims = {}
        for name, rom in zip(NAMES, roms):
            k = checked(rom, r["n"] // 32, int(r["p"] * 2))
            assert r["p"] >= 58
            z = {"params": k._asdict(), "threshold56": k.threshold(), "test": {}}
            for adc in [0, 92, 100, 200]:
                e = first(k, adc)
                z["test"][adc] = {
                    "step": e,
                    "nominal_change_D": e * STEP,
                    "to_neutral": ceil(-e * 256 / k.recovery),
                    "pre_q_then_test_raw": [slot(e, r["u"]), slot(e, r["v"])],
                }
            if i == 335:
                assert r["tr"] == -6
                z["release_from_observed"] = [
                    ceil((6 * 256 - low) / k.recovery) for low in (255, 0)
                ]
                # Unknown low byte: enumerate 256 states through release and test the bounds.
                counts = []
                for low in range(256):
                    w = 122 * 256 + low
                    length = 0
                    while w < NEUTRAL:
                        w = adjust(k, 0, B, w)
                        length += 1
                        assert length <= 26
                    counts.append(length)
                assert [min(counts), max(counts)] == z["release_from_observed"]
            sims[name] = z
        assert sims[NAMES[0]] == sims[NAMES[1]]
        result[i] = {"point": r, "variants": sims}
    return result


def brute_verify(roms, points):
    """Optional independent forward enumeration vs the monotone inverse bounds."""
    import numpy as np

    ac, _, tun = roms
    states = np.arange(85 * 256, 128 * 256 + 1, dtype=np.int32)
    m = np.arange(85, 129, dtype=np.int32)[:, None]
    b = np.arange(35, 116)[:, None]
    adc = np.arange(256)

    @cache
    def transitions(k):
        th = (b + k.bias) * k.even // 32
        return np.select(
            [adc < th, adc <= 2 * th],
            [k.recovery, -k.reg * 256],
            default=-k.strong * 256,
        )

    @cache
    def outputs(diff):
        clipped = np.clip(
            states + diff, np.maximum(m - 11, 85) * 256, np.minimum(128, m + 16) * 256
        )
        return (clipped // 256 - 128).astype(np.int8)

    todo = set()
    for r in points:
        if r["p"] < 58:
            continue
        n, p = r["n"] // 32, int(2 * r["p"])
        for i in range(n - 1, n + 2):
            for j in range(max(116, p - 5), p + 6):
                todo.add((lookup(ac, i, j), lookup(tun, i, j), r["tr"]))
    for u, v, reading in todo:
        pairs = set(
            zip(transitions(u).ravel().tolist(), transitions(v).ravel().tolist())
        )
        assert pairs == set(representatives(u, v))
        viable = [outputs(b)[outputs(a) == reading] for a, b in pairs]
        found = np.concatenate(viable)
        assert (found.min(), found.max()) == conditional(u, v, reading)
    print(
        "Ověření dopředným výpočtem",
        len(todo),
        "kombinací tabulek a odečtů, stavů na větev",
        states.size * m.size,
    )


def run(check, brute=False):
    _, (_, ac, tun, v3) = sources()
    roms = (ac, v3, tun)
    tests = validate(roms)
    pts, keys, rows = samples(roms)
    ep = episodes(pts)
    groups = {
        "all": pts,
        "warm_proxy": [r for r in pts if r["p"] >= 58],
        "high": [r for r in pts if r["p"] >= 90],
        "negative": [r for r in pts if r["tr"] < 0],
        "high_negative": [r for r in pts if r["p"] >= 90 and r["tr"] < 0],
    }
    metrics = {key: counts(v) for key, v in groups.items()}
    linked = {key: replay_counts(v) for key, v in groups.items()}
    if brute:
        brute_verify(roms, pts)
    assert linked["high"] == {
        "direct_delta_0_0": 303,
        "direct_delta_-1_0": 14,
        "held_if_open_delta_0_0": 301,
        "held_if_open_delta_-1_0": 16,
    }
    assert pts[334]["linked"] == [-6, -5, -6, -5]
    assert all(r["linked"] == [r["tr"]] * 4 for r in groups["high_negative"])
    print("Shodný předchozí stav", linked["all"], linked["high"])
    assert (
        metrics["high_negative"]["n"] == 121
        and metrics["high_negative"]["held_bounds"][:4] == [0] * 4
    )
    assert max(r["n"] for r in groups["high_negative"]) == 3008
    assert [r["i"] for r in groups["negative"] if r["changes"]] == [335]
    assert [r["i"] for r in groups["negative"] if r["tr"] == -19] == [1735, 1736, 1737]
    assert pts[333]["cells"] == [31] and pts[334]["cells"] == [29]
    assert metrics["all"]["responses"] == {"mimo": 4261, "0": 519, "6": 13, "10": 2}
    assert [r["i"] for r in pts if r["range"][1] == 10] == [334, 335]
    cases = fixed_test(roms, pts)
    traces = {o: pulse(roms, pts, o, True) for o in (0, 15, 31)}
    for trace in traces.values():
        assert (
            trace[-1][9:12] == [-6, -6, 0]
            and next(r[0] for r in trace if r[11] == 0) == 11
        )
    fields = [
        "cislo",
        "ms_od_impulzu",
        "ot_model",
        "ot_drzene",
        "obnova_serie_V3",
        "obnova_50TUN",
        *["E1F8_" + s for s in NAMES],
        *["trim_" + s for s in NAMES],
        "TUN_minus_serie_rel_D_stupne",
    ]
    data = {"points": pts, "keys": keys, "trace": traces[0], "counts": metrics}
    report = {
        "sha256": dict(zip(NAMES, map(hashof, roms)))
        | {"zip": sha(ZIP), "grid": sha(GRID), "fuel_csv": sha(DRIVE / "vzorky.csv")},
        "inputs": {
            "stock_recorded": "047906030N SIMOS 2P 7016",
            "stock_proxy": "5WP4329 7016",
            "V3": "5WP4326 7014",
            "50TUN": "5WP4352 7014",
            "raw_signal_logged": False,
            "absolute_timing_known": False,
        },
        "conditions": {
            "model": "ordinary steady path, prior threshold based on same indices, slot 0, no bin change",
            "mean": 128,
            "initial": 32768,
            "E253": 141,
            "E2ED": 255,
            "E2DE": 128,
            "step_nominal_D": STEP,
            "background_sweep": [35, 115],
            "adc_sweep": [0, 255],
            "background_example": B,
        },
        "checks": {
            "instruction_slices": tests,
            "sample_pairs": len({(r["n"], r["p"]) for r in pts}),
            "episodes": len(ep) - 1,
            "pulse_checks": sum(map(len, traces.values())) * 3,
        },
        "counts": metrics,
        "shared_prior": linked,
        "points": cases,
        "pulse_fields": fields,
        "pulse_traces": traces,
    }
    for path, what in [
        ("Vzorky.csv", rows),
        ("Epizody.csv", ep),
        ("Impulz.csv", [fields] + traces[0]),
        ("Overeni.json", report),
    ]:
        export(OUT / path, what, check)
    template = SRC.with_suffix(".html.in")
    if not template.exists():
        raise FileNotFoundError(template)
    html = template.read_text(encoding="utf-8")
    marker = "/*DATA*/{}"
    assert html.count(marker) == 1
    encoded = json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    assert "<" not in encoded
    binary = html.replace(marker, encoded).encode("utf-8")
    path = OUT / "Porovnani.html"
    if check:
        assert path.read_bytes() == binary
    else:
        path.write_bytes(binary)
    print("OK", report["checks"], metrics["high"], path)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--check", action="store_true", help="porovnat s hotovými výstupy bez zápisu"
    )
    cli.add_argument(
        "--brute", action="store_true", help="ověřit meze i dopřednou enumerací s NumPy"
    )
    args = cli.parse_args()
    run(args.check, args.brute)
