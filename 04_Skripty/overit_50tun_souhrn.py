"""Audit only. No ECU, programmer, binary output or calibration writes."""

import csv
import json
import sys
import zlib
from collections import Counter

from overit_adaptace_7016 import OUT, export, hashof, inv, inventory, sources
from virtual_4326 import C167


def read(name):
    with (OUT / name).open(encoding="utf-8-sig") as src:
        return list(csv.reader(src, delimiter=";"))[1:]


def start(rom, water, air, flags=0):
    c = C167(rom)
    c.memory.update({0xE284: water, 0xE253: water, 0xE254: air})
    c.put(0xFD46, flags)
    c.block(0x7A48, 0x7AA2)
    return (
        c.get(0xF724),
        c.get(0xF702),
        c.get(0xF6FA),
        (c.get(0xFD22) >> 6) & 1,
        (c.get(0xFD36) >> 6) & 1,
        (c.get(0xFD16) >> 5) & 1,
    )


def early_controls(rom):
    # Recover all 1024 possible ADC conversions before later filtering.
    air = set()
    c = C167(rom)
    for adc in range(1024):
        c.put(0xF7AE, adc)
        c.block(0x15352, 0x15372)
        assert c.calls[-1]["table"] == "10C33"
        air.add(c.r[4] & 255)
    assert (min(air), max(air)) == (11, 237)
    assert rom[0x7A48:0x7A5A].hex() == "8a232b408a232950f3f854e243f85301fd24"
    assert rom[0x101E2] == 15
    assert rom[0x18654:0x18658].hex() == "4c4a0000"
    assert rom[0x4A4C:0x4A52].hex() == "de04f68e24f7"
    assert rom[0x1860E:0x18612].hex() == "f8420000"
    assert rom[0x185FE:0x18602].hex() == "444a0000"
    assert rom[0x9192:0x919E].hex() == "9a110560f2f5a0e0f6f59ee0"
    accepted = [a for a in range(256) if start(rom, 91, a)[0]]
    assert accepted == list(range(rom[0x10153] + 1, 256))
    for flag in (16, 32, 48):
        assert not any(start(rom, 91, 255, flag))
    series = [start(rom, t, 104) for t in range(256)]
    active = [i for i, row in enumerate(series) if row[1]]
    assert active == ([] if rom[0x10153] == 251 else list(range(88, 111)))
    assert start(rom, 91, 144) == series[91]
    # The following probes isolate the ordinary initial speed selection.
    assert rom[0xAEFC:0xAF04].hex() == "f3f8db00f7f88ef6"
    assert (
        rom[0xAFAA:0xAFC2].hex() == "f3f84ee243f88ef68d12ff0b43f8e100fd22e12a75faf8e3"
    )
    c = C167(rom)
    c.memory[0xE24E] = 199
    c.block(0xAEFC, 0xAFAA)
    f = c.memory[0xF68E]
    assert f == rom[0x100DB]
    rpm = [n for n in range(256) if n >= f and n > rom[0x100E1]]
    return {
        "raw_IAT_range": [min(air), max(air)],
        "allowed_after_ADC": sorted(air.intersection(accepted)),
        "water_bins_at_30C": active,
        "timer_example_water91_air104": series[91],
        "initial_F68E_rpm": 32 * f,
        "first_E3F8_bit1_bin_rpm": 32 * min(rpm),
    }


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    check = "--check" in sys.argv
    own, roms = sources()
    stock, ac, tun, _v3 = roms
    assert zlib.crc32(tun) == 0xC853522E
    assert inv.TUN_PATH.read_bytes() == tun
    assert not any(
        (
            inv.ROOT / "02_Stazene_podklady/felda50mpi_898_extracted/Felda50MPI/50.TUN"
        ).read_bytes()
    )
    summary = inventory(roms, True)
    names = ["4326_7014", "4329_7016", "50.TUN", "V3"]
    classes = {int(r[0], 16): r[5] for r in read("rozdilne_bajty.csv")}
    diff = {}
    for k, r in zip(names, roms):
        diff[k] = Counter(classes[j] for j, (a, b) in enumerate(zip(r, tun)) if a != b)
    assert [sum(v.values()) for v in diff.values()] == [424, 171, 0, 411]
    unique = [i for i in range(len(tun)) if tun[i] not in (stock[i], ac[i])]
    assert Counter(classes[i] for i in unique) == {
        "lookup_cell": 89,
        "identity_text": 14,
        "scalar": 3,
        "crc16": 2,
    }
    assert [i for i in unique if classes[i] == "scalar"] == [0x100DB, 0x100E1, 0x10153]
    assert all(tun[a:b] == ac[a:b] for a, b in [(0x10404, 0x105E4), (0x102B2, 0x102C4)])
    assert all(r[0x111BA:0x112BA] == tun[0x111BA:0x112BA] for r in roms)
    tables = json.loads(
        (inv.OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8")
    )["inventory"]
    opened = [r for r in tables if r["status"] == "částečně podloženo"]
    changes = {}
    for label, rom in zip(names, roms):
        changes[label] = []
        for row in opened:
            a, b = int(row["offset"], 16), int(row["byte_span_exclusive"], 16)
            if rom[a:b] != tun[a:b]:
                changes[label].append(row["offset"])
    assert changes == {"4326_7014": [], "4329_7016": ["10D31"], "50.TUN": [], "V3": []}
    all_cells = read("rozdilne_bunky.csv")
    fields = [
        [
            "tabulka",
            "buňka",
            "ot_min",
            "kPa",
            "4326",
            "4329",
            "TUN",
            "V3",
            "rozdíl_TUN_vs_4326",
            "změna_buňky_11EAC_pct",
        ]
    ]
    for r in all_cells:
        tag = r[0]
        if r[9] in (r[7], r[8]):
            continue
        rpm = int(r[4]) * (1 if tag in ("11EAC", "10C50") else 32)
        a, b, v, prev = map(int, r[7:11])
        assert a == b
        fields.append(
            [
                tag,
                r[1],
                rpm,
                int(r[6]) / 2 if r[6] else "",
                a,
                b,
                v,
                prev,
                v - a,
                round(100 * (v - a) / a, 4) if tag == "11EAC" else "",
            ]
        )
    assert Counter(r[0] for r in fields[1:]) == summary["changed_cells"]["50.TUN"]
    assert len(fields) == 77
    assert all(r[6] > r[4] and r[6] > r[7] for r in fields[1:] if r[0] == "11EAC")
    assert all(r[6] == r[7] for r in fields[1:] if r[0] == "10C50")
    controls = {n: early_controls(r) for n, r in zip(names, roms)}
    assert controls["V3"] == controls["4326_7014"] == controls["4329_7016"]
    assert controls["50.TUN"]["allowed_after_ADC"] == []
    assert controls["4326_7014"]["timer_example_water91_air104"] == (
        15,
        2200,
        800,
        1,
        1,
        1,
    )
    assert controls["50.TUN"]["timer_example_water91_air104"] == (0, 0, 0, 0, 0, 0)
    report = {
        "sha256": hashof(tun),
        "crc32": f"{zlib.crc32(tun):08X}",
        "different_bytes": diff,
        "distinct_from_both": len(unique),
        "calibration_cells_by_table": summary["changed_cells"]["50.TUN"],
        "changed_partial": changes,
        "early_controls": controls,
        "checks_for_own": {
            f"{a:05X}": own[a:b] == tun[a:b]
            for a, b in [
                (0x7A48, 0x7AA2),
                (0x15352, 0x15372),
                (0x9192, 0x919E),
                (0xAEFC, 0xB000),
            ]
        },
    }
    assert sources() == (own, roms)
    export(OUT / "50TUN_76_bunek.csv", fields, check)
    export(OUT / "50TUN_kontrola.json", report, check)
    print(
        "OK",
        len(fields) - 1,
        "cells",
        len(unique),
        "bytes different from both",
        report["checks_for_own"],
    )


if __name__ == "__main__":
    main()
