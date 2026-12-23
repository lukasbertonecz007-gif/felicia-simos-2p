"""Reproduce the 7014/7016 comparison. No chip, network or serial access.

Run with -B -X utf8. Optional --jizda replays four private captures and writes
only the road results to the ignored Zaznamy directory. --check compares files.
"""
import argparse
import csv
import io
import json
import sys
import tempfile
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, groupby, product
from math import prod
from pathlib import Path

import inventory_calibration_2026_12_03 as inv
from verify_full_load_exit_fuel_2026_12_04 import steady_full_load_example
from verify_transient_e102_2026_12_04 import interpolate
from virtual_4326 import C167, Helper, s16

if not __debug__:
    raise RuntimeError("Run without -O")

OUT = inv.OUTPUT.parent / "RE_2026-12-22"
LOGS = inv.ROOT / "09_Diagnostika_C3/Zaznamy"
DRIVE = LOGS / "Adaptace_20261222"
LABELS = ("4326_7014", "4329_7016", "50.TUN", "V3")
V3 = inv.ROOT / "07_Testy_programatoru/5WP4326_WOT_V3/5WP4326_HIGH_LOAD_FUEL_V3_TEST.BIN"
FLAGS = {0xFD48: 0x1F19, 0xFD46: 0x00F3, 0xFD4A: 1}


def hashof(data):
    return sha256(data).hexdigest()


def word(rom, p):
    return int.from_bytes(rom[p:p+2], "little")


def export(path, data, check):
    if path.suffix == ".csv":
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, delimiter=";", lineterminator="\r\n")
        for r in data:
            assert len(r) == len(data[0])
            writer.writerow([str(x).replace(".", ",") if isinstance(x, float) else x for x in r])
        content = stream.getvalue().encode("utf-8-sig")
    else:
        assert path.suffix == ".json"
        content = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    if check:
        if path.read_bytes() != content:
            raise ValueError(f"Neshoda {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


def sources():
    images, _ = inv.load_inputs(json.loads(inv.CATALOG.read_text(encoding="utf-8")))
    own = images["own_5WP4326"]
    roms = (images["OK4326"], images["AC4329"], images["TUN_5WP4352"], V3.read_bytes())
    assert hashof(roms[-1]) == "bfc9ea9e417cdd61b6a832918dbfc59bde6d7d86f999e017cb54512cb6c21898"
    assert own[0x10000:] == roms[0][0x10000:]
    assert all(len(r) == 131072 and r[:0x10000] == roms[0][:0x10000] for r in roms)
    return own, roms


def inventory(roms, check):
    catalog = json.loads((inv.OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))
    rows = catalog["inventory"]
    assert len(set(r["offset"] for r in rows)) == len(rows) == 184
    counts = dict(Counter(r["status"] for r in rows))
    assert counts == catalog["counts"]
    names = ("OK4326", "AC4329", "TUN_5WP4352")
    assert all(hashof(r) == catalog["sha256"][n].lower() for n, r in zip(names, roms))
    tables = [["offset", "status_4326", "tvar", "formát", "osy", "počet_buněk",
               "7016_Δ_buněk", "TUN_Δ_buněk", "V3_Δ_buněk", "jiné_osy", "čtení", "funkce_4326"]]
    cells = [["offset", "adresa_buňky", "řádek_od_0", "sloupec_od_0",
              "osa_1_raw_7014", "osa_1_raw_7016", "osa_2_raw", *LABELS]]
    changed = {n: {} for n in LABELS[1:]}
    all_cells, axis_bytes = {}, {}
    for row in rows:
        tag = row["offset"]
        start, stop = int(tag, 16), int(row["byte_span_exclusive"], 16)
        size = {"u8": 1, "u16le": 2}[row["encoding"]]
        shape = [int(x) for x in row["dimensions"].split("×")]
        assert len(row["axis_readback"]) == len(shape)
        assert stop-start == size*prod(shape)
        for n, r in zip(names, roms):
            assert r[start:stop] == bytes.fromhex(row["readback_four_images"][n]["value_hex"])
        axes, changes = [], []
        for dim, axis in zip(shape, row["axis_readback"]):
            a = int(axis["offset"], 16)
            w = {"u8": 1, "u16le": 2}[axis["format"]]
            blocks = [r[a:a+(dim+1)*w] for r in roms]
            assert all(bytes.fromhex(axis["raw_by_image"][n]) == b for n, b in zip(names, blocks))
            assert all(int.from_bytes(b[:w],"little") == dim for b in blocks)
            assert blocks[0] == blocks[2] == blocks[3]
            if len(set(blocks)) > 1:
                changes.append(axis["offset"])
            axes.append([[int.from_bytes(b[i:i+w], "little") for i in range(w,len(b),w)] for b in blocks])
            for i in range(len(blocks[0])):
                axis_bytes[a+i] = axis["offset"]
        assert not changes or (tag == "12498" and changes == ["10B7C"])
        diff = [0, 0, 0]
        for i, p in enumerate(range(start, stop, size)):
            vals = [int.from_bytes(r[p:p+size], "little") for r in roms]
            for j in range(size):
                all_cells[p+j] = tag
            if len(set(vals)) == 1:
                continue
            x, y = divmod(i, shape[1] if len(shape) == 2 else 1)
            cells.append([tag, f"{p:05X}", x, y if len(shape)==2 else "",
                          axes[0][0][x], axes[0][1][x], axes[1][0][y] if len(shape)==2 else "", *vals])
            for j, v in enumerate(vals[1:]):
                diff[j] += int(vals[0] != v)
        for label, amount in zip(LABELS[1:], diff):
            if amount:
                changed[label][tag] = amount
        tables.append([tag, row["status"], row["dimensions"], row["encoding"], row["axes"],
                       prod(shape), *diff, ",".join(changes), row["calls"], row["role"]])
    assert changed["V3"] == {"10C50": 9, "11EAC": 18}
    old = inv.OUTPUT.parent / "RE_2026-11-05/50TUN_three_way_diff.csv"
    with old.open(encoding="utf-8-sig") as src:
        prior = {int(r["file_offset_hex"],16):r for r in csv.DictReader(src, delimiter=";")}
    delta = [["offset", *LABELS, "třída", "objekt"]]
    categories = {n:Counter() for n in LABELS[1:]}
    for p, vals in enumerate(zip(*roms)):
        if len(set(vals)) == 1:
            continue
        if p in prior:
            item = prior.pop(p)
            assert vals[:3] == tuple(int(item[k+"_hex"],16) for k in ("4326","4329","TUN"))
            kind, tag = item["classification"], item["object_offset_hex"]
        else:
            assert len(set(vals[:3])) == 1 and p in all_cells
            kind, tag = "lookup_cell", all_cells[p]
        if kind == "lookup_cell":
            assert p in all_cells and tag == all_cells[p]
        if kind == "lookup_axis":
            assert p in axis_bytes
        for label, val in zip(LABELS[1:],vals[1:]):
            if val != vals[0]:
                categories[label][kind] += 1
        delta.append([f"{p:05X}", *(f"{v:02X}" for v in vals), kind, tag])
    assert not prior
    pairwise = {LABELS[i]+" vs "+LABELS[j]:sum(a!=b for a,b in zip(roms[i],roms[j]))
                for i,j in combinations(range(4),2)}
    for name in LABELS[1:]:
        assert sum(categories[name].values()) == pairwise[LABELS[0]+" vs "+name]
    export(OUT/"tabulky_184.csv", tables, check)
    export(OUT/"rozdilne_bunky.csv", cells, check)
    export(OUT/"rozdilne_bajty.csv", delta, check)
    return dict(counts=counts, changed_cells=changed, changed_bytes=categories, pairwise_bytes=pairwise,
                distinct_offsets=len(delta)-1, distinct_cells=len(cells)-1, distinct_tables=len(set(x[0] for x in cells[1:])))


def software(own, roms, check):
    ref = roms[0]
    spans = [(0x7900,0x7A32),(0x92A6,0x92C8),(0x937A,0x93D6),(0x95DA,0x965E),
             (0x96F8,0x98BC),(0x1517A,0x1517E),(0x174B6,0x17584),(0x17830,0x17844),
             (0x1867A,0x18682),(0x186FE,0x18702),(0x8E64,0x8E70),(0xDDBA,0xDDDA),(0xDF6A,0xDF84),
             (0x98BC,0x9A98),(0x9B4E,0x9B6C),(0x9D80,0x9E82),(0x9EB6,0x9F7E),
             (0xA1EA,0xA2CC),(0xA366,0xA3C2),(0xB006,0xB09C),(0xB1CC,0xB248),
             (0xB7BC,0xB92C),(0xBDF4,0xBEC2),(0xC12A,0xC354),(0xC39E,0xC3F4),
             (0xDA80,0xDAF4),(0xDBEC,0xDC32),(0xDE68,0xDE90),(0x16CE8,0x16D08),
             (0x190F0,0x19100),(0x194A6,0x19540),(0x19886,0x1988E),(0x198BE,0x198E4),
             (0x19A2C,0x19A70),(0x19B5E,0x19B8E),(0x19C28,0x19C44),
             (0x1BEEC,0x1BF16),(0x1C01E,0x1C042),(0x1C214,0x1C22E),(0x1C264,0x1C564),
             (0x4122,0x4140),(0x4244,0x42D2),(0x45A6,0x45D4)]
    spans_report = []
    for a,b in spans:
        assert all(r[a:b] == ref[a:b] for r in roms)
        missing = [k for k in range(a,b) if own[k] != ref[k]]
        assert all(own[k] == 255 for k in missing)
        spans_report.append(dict(start=f"{a:05X}",stop_exclusive=f"{b:05X}",sha256=hashof(ref[a:b]),
                                 different_in_own=[f"{i:05X}" for i in missing]))
    anchors = {0x174B6:"248F10E0",0x1751A:"8A110230EA006876",0x17580:"DA00F896",
               0x17830:"058F26F8F3F826F83D24E12AF7FA26F8DA01AE74",
               0x9748:"F2F402E046F4C409ED67AE17",0x97B6:"F2F410E0684348433D01AF17",
               0x97F0:"E168C2F52CF8E4853FF8",0x1867A:"989A00007A930000",
               0x95DA:"9A093020",0x9634:"8A1704B0DA007899",0x9978:"9A1743A0",
               0x99D6:"9A1810409A180E30",0x9B56:"F2F4A8E0F6F4B4E0C2F53101F6F5E2E0F68EAAE0",
               0x9ED8:"8A0C1CB08A0C0D60",0xA234:"F2F4BCE042F4EA03AD0C",
               0x99B0:"42F416029D02",0x99BC:"C2F4E700",0x99CC:"4045DD02",
               0x99DE:"048FE2E0F2F4E2E03D0D",0x99F0:"C2F23101",0x99FA:"C2F43101",
               0x9F72:"F2F5D0E022F502E0F6F504E0",0xB80E:"42F72002",0xB83C:"42F71E02",
               0xB8DA:"42F82402",0xB906:"42F82202",0xB870:"C4471000",0xB91A:"C4861800",
               0x16CE8:"F3F2E9E2F7F2A2F6",0x19A3C:"F3F6A2F6F7F67CE6",
               0x19C28:"F2F4ACE056F400807C84F7F87BE6F2F4AEE056F400807C84F7F87CE6",
               0x19B5E:"F2F4BCE14840DD08BC74F7F87BE657F8FF00F7F87BE60D05F2F4BCE1BC74F7F87BE6F2F4C2E156F400807C84F7F87CE6"}
    for p, h in anchors.items():
        assert ref[p:p+len(h)//2] == bytes.fromhex(h), (hex(p),ref[p:p+len(h)//2].hex())
    gates = Counter()
    for p in [*range(0x98CA,0x9902,4),0x9914]:
        op,reg,rel,bit = ref[p:p+4]
        assert op == 0x8A and p+4+2*rel == 0x995C
        gates[0xFD00+2*reg] |= 1 << (bit>>4)
    assert dict(gates) == FLAGS
    limits = [["ROM","E0AC_min","E0AC_max","E0AE_min","E0AE_max","E0B0_min","E0B0_max",
               "103E6","103E8","103EA","100E7","10216","10131","E13A_min","E13A_max","E142_min","E142_max"]]
    models = {}
    cases = 0
    for name,r in zip(LABELS,roms):
        bounds = [s16(word(r,a)) for a in (0x103DC,0x103FC,0x103DC,0x103FC,0x103DE,0x103FA)]
        fuel = [word(r,a) for a in (0x10220,0x1021E,0x10224,0x10222)]
        limits.append([name,*bounds,*(s16(word(r,a)) for a in (0x103E6,0x103E8,0x103EA)),
                       r[0x100E7],word(r,0x10216),r[0x10131],*fuel])
        assert fuel == [0x8000-94,0x8000+94,0x6666,0xA666]
        assert [r[p] for p in (0x100B4,0x10106,0x10108,0x10109,0x100F0,0x1019D)] == [32,211,164,164,2,6]
        # Enter at the actual argument loads on both caller paths. Exercise
        # signed saturation, rounding, inclusivity and both limits of 98BC.
        examples = {}
        for ix,(ram,sites) in enumerate([(0xE0AC,(0x9A22,0x9EE0)),(0xE0AE,(0x9A7E,0x9EFA)),(0xE0B0,(0x9A44,0x9F14))]):
            lo,hi = bounds[2*ix:2*ix+2]
            c = C167(r)
            for start in sites:
                assert r[start+16:start+20] == bytes.fromhex("DA00BC98")
                assert r[start+20:start+24] == b"\xF6\xF4"+ram.to_bytes(2,"little")
                for v, residual in product((-32768,lo-1,lo,lo+1,-5780,-2520,0,hi-1,hi,hi+1,32767),
                                           (-32768,-2400,-9,-8,-7,0,7,8,9,2400,32767)):
                    c.put(ram,v)
                    c.put(0xE0AA,residual)
                    c.block(start,start+16)
                    assert [s16(x) for x in c.r[12:16]] == [v,lo,hi,164]
                    c.block(0x98C4,0x98CA)
                    c.block(0x9918,0x993E)
                    expected = max(lo,min(hi,v+int(residual/8)))
                    assert s16(c.r[9]) == expected
                    if v == (-2520 if ix==2 else -5780) and residual == -2400:
                        examples[f"{ram:X}"] = expected
                    cases += 1
        # Independent check of a second clamp of E0BC into E0B2.
        c = C167(r)
        c.put(0xE0BC,-5300)
        c.block(0x9F3A,0x9F48 if -5300 < s16(word(r,0x103E6)) else 0x9F62)
        examples["E0B2"] = s16(c.get(0xE0B2))
        assert examples["E0B2"] == max(-5300,s16(word(r,0x103E6)))
        models[name] = dict(id=r[0x18000:0x18007].decode(),sw=r[0x1007F:0x10083].decode(),sha256=hashof(r),
                            clamp_examples=examples, model=steady_full_load_example(r),
                            counter=counter_tests(r))
    export(OUT/"meze.csv",limits,check)
    return dict(spans=spans_report, own_sha256=hashof(own), limits_cases=cases, sources=models)


def counter_tests(rom):
    # Conditional timing ONLY. Assume <=2500 rpm, permitted scheduler and no
    # skipped/reset callbacks. A transfer to E0AA need not imply learning.
    n = rom[0x10131]
    tol, err = word(rom,0x10216), rom[0x100E7]
    def run(phase, steps, fail=0):
        hits = []
        left, opportunities = n, 0
        for tick in range(1,steps+1):
            if (tick+phase)&3 != 3:
                continue
            opportunities += 1
            if opportunities == fail:
                left = n
                continue
            left = (left-1)&65535
            if not left:
                hits.append(tick)
                left = n
        return hits
    first = []
    for phase in range(4):
        a,b = run(phase,8*n)
        first.append(a)
        assert b-a == 4*n
        assert run(phase,8*n,fail=n)==[b]
    assert sorted(first)==list(range(4*n-3,4*n+1))
    # One at a time, independently check each mask bit and each raw coolant
    # code. Follow the early branch to 995C, without executing the full ISR.
    def gate(temp, flags):
        pc = 0x98CA
        while pc<0x9918:
            op,arg = rom[pc:pc+2]
            if op==0x8A:
                flag = flags.get(0xFD00+2*arg,0) & (1<<(rom[pc+3]>>4))
                pc += 4 + (2*rom[pc+2] if flag else 0)
            elif op==0xF0:
                assert arg==0x4F
                v=rom[0x10108]
                pc+=2
            elif op==0xF3:
                assert word(rom,pc+2)==0xE253
                v=temp
                pc+=4
            elif op==0x43:
                addr=word(rom,pc+2)
                carry=v<(temp if addr==0xE253 else rom[0x10000+addr])
                pc+=4
            else:
                assert op==0x9D
                pc+=2+(0 if carry else 2*arg)
        assert pc in (0x9918,0x995C)
        return pc==0x9918
    assert [t for t in range(256) if gate(t,{})]==list(range(165,211))
    for addr,mask in FLAGS.items():
        for bit in range(16):
            assert gate(170,{addr:1<<bit}) == (not (mask & (1<<bit)))
    return dict(count=n, abs_diff_strict_lt=tol, abs_rpm_error_strict_lt=err,
                first_ticks_10ms=sorted(first), subsequent_ticks_10ms=4*n,
                temp_raw_allowed_if_no_flags=[165,210])


def diagnostic_domains(r, check):
    # Model 19B5E, including the NOT of the shifted low byte on the negative
    # path. 194E2 instead takes half the absolute magnitude, with saturation.
    def field2(x):
        hi = (x >> 7) & 255
        return hi ^ (255 if x < 0 else 0)

    def field6(u):
        mag = u & 0x7fff if u >= 0x8000 else 0x8000-u
        return min(255,mag >> 1)

    assert r[0x194E2:0x1950E].hex() == "f2f83ae146f800808d0366f8ff7f0d04e6f400802048f0847c1846f8ff00fd03f78f7fe60d03f048f7f87fe6"
    assert r[0xC3CC:0xC3D8].hex()=="f2f43ae106f40080f6f4bce1"
    assert r[0xC3EC:0xC3F4].hex()=="f2f342e1f6f3c2e1"
    low, high = word(r,0x10220), word(r,0x1021E)
    lines = [["E13A_raw","odchylka_od_32768","011.2_při_snímku","000.6_při_stejném_stavu"]]
    for u in range(low,high+1):
        signed = s16((u+32768)&65535)
        assert signed == u-32768
        assert field2(signed) == 0 and field6(u) == abs(signed)//2
        lines.append([u,signed,field2(signed),field6(u)])
    assert field2(-129)==field2(128)==1 and field2(-128)==field2(127)==0
    export(OUT/"rozliseni_aditivni.csv",lines,check)
    return {"valid_E13A":len(lines)-1,"011.2":sorted(set(x[2] for x in lines[1:])),
            "000.6_distinct":len(set(x[3] for x in lines[1:]))}


def matched_points(roms, models, check):
    """Isolate the maps with the existing C167 slices. No time continuity between rows."""
    from compare_virtual_4326_2026_12_17 import Comparison
    images,_ = inv.load_inputs(json.loads(inv.CATALOG.read_text(encoding="utf-8")))
    fields = ("base","E291","E0F0","ramp","E0EC","E0E6","pulse","E2C4","E2C5","slot")
    data = [["ot_min","kPa","varianta",*fields,"delta_E0E6","delta_E0E6_pct"]]
    points = [1440,1600,1920,1984,2176,2240,2400,2880,3008,3168,3488,4000,4448,4864,5216,5856]
    for rpm in points:
        results = []
        for label,rom in zip(LABELS,roms):
            lab = Comparison(images,rom)
            for i in range(10):
                last = lab.step(rpm=rpm,map_raw=184,tick=(i==0),
                                interval=round(7500000/rpm),short_interval=round(1920000/rpm))
                if i==8:
                    old = tuple(last[k] for k in fields)
            assert tuple(last[k] for k in fields) == old and last["active"] and not last["E100"]
            results.append(old)
            diff = last["E0E6"]-results[0][5]
            data.append([rpm,92,label,*old,diff,round(100*diff/results[0][5],4)])
            if rpm==4000:
                # The earlier worked example has non-neutral learned terms.
                # Re-enter the fuel calculation at the downstream interface.
                model = models[label]["model"]
                assert last["E0F0"]==model["E0F0"] and last["ramp"]==model["E0FE_ramp"][-1]
                for addr,value in [(0xE0EC,4096),(0xE13E,model["E13E"]),(0xE144,model["E144"])]:
                    lab.c.put(addr,value)
                lab.c.block(0x4508,0x4632)
                assert lab.c.get(0xE0E6)==model["E0E6"]
        assert results[0] == results[1]
        assert len({x[-3:] for x in results}) == 1
        if rpm<2240:
            assert len(set(results))==1
    export(OUT/"model_92kPa.csv",data,check)
    return dict(points=len(points),cases=len(data)-1,steps=(len(data)-1)*10)


def captures():
    sys.path.insert(0,str(inv.ROOT/"09_Diagnostika_C3/pc"))
    from check_trip import inspect
    hashes = {
        "064110":"80292bb5bb6375420d38c36a72a2b97ebf80cf088f5beaf460191f3a5b5bc2ca",
        "064617":"701730c831bd8cfb043eaa66e86148a152b5887dec40c1139322bb9ace6cbac2",
        "070046":"87162776ce21e310ebd2fac1a069816fb6f9002ad8e7fb05d74392e55d1a95a1",
        "075048":"13787b0bd7a189202dd2fd8112fe2dadce51b64b5ad3624826d96139f49ba2c0"}
    summaries, trip = {}, []
    for label, digest in hashes.items():
        folder = LOGS/("Rozbor_20261221_"+label)
        path, = folder.glob(f"Felicia_20261221_{label}_*.zip")
        assert hashof(path.read_bytes()) == digest
        with tempfile.TemporaryDirectory() as td:
            copy = Path(td)/"test.csv"
            meta = inspect(path, export=copy)
            assert meta["source"]=="AUTO" and meta["ecu_ids"]==[["047906030N","SIMOS 2P","7016",""]]
            assert copy.read_bytes() == (folder/"Mereni.csv").read_bytes()
            with copy.open(encoding="utf-8-sig") as src:
                data = list(csv.reader(src,delimiter=";"))[1:]
        rep = summaries[label] = dict(sha256=digest, status=meta["result"], n=len(data))
        assert all(row[6]=="F4" for row in data)
        assert all(row[4]!="000" for row in data)
        for g in ("007","011"):
            subset = [row for row in data if row[4]==g]
            assert all(row[9]=="ROM" for row in subset)
            rep[g]=dict(Counter(row[7][3:8] for row in subset))
        if label == "075048":
            assert meta["spark_btdc"] is None and meta["mechanical_tdc"] is None
            for row in data:
                if row[4] != "018":
                    continue
                assert row[9]=="02"
                raw = bytes.fromhex(row[7])
                trip.append((int(row[1]),int(row[3]),*raw))
    for group,pair,total in [("007","8F 80",565),("011","00 14",176)]:
        assert sum((Counter(r[group]) for r in summaries.values()),Counter()) == {pair:total}
    assert len(trip)==4850 and [r[2] for r in trip[4795:]]==[17,13,10]+[6]*52
    assert all(168 <= b[1]-a[1] <= 182 for a,b in zip(trip,trip[1:]) if a[0]==b[0])
    return summaries,trip[:4795]


def stored_vs_diagnostic(roms):
    # Only the two engine adaptation records. These are historical examples,
    # not snapshots of the drive, and stay outside the tracked project tree.
    from verify_knock_storage_2026_12_15 import EEPROM
    assert all(r[0x10149]==0 for r in roms)
    old = {}
    for key,path in EEPROM.items():
        data = path.read_bytes()
        for offset,length in ((0x80,4),(0xC0,8)):
            assert sum(data[offset:offset+length])+1==word(data,offset+length)
        idle = [word(data,i) for i in (0xC2,0xC4,0xC6)]
        add,mul = word(data,0x80),word(data,0x82)
        assert 32674<=add<=32862 and 26214<=mul<=42598
        old[key] = dict(E0AC_E0AE_E0B0=list(map(s16,idle)),E13A_minus_32768=add-32768,E142=mul,
                        pairs_007_011_if_unchanged=[[(v^32768)>>8 for v in idle[:2]],[0,(mul^32768)>>8]],
                        field_000_6_if_unchanged=abs(add-32768)//2)
    def interval(raw):
        possible=[n for n in range(65536) if ((n^32768)>>8)==raw]
        assert len(possible)==256
        return [min(possible),max(possible)]
    a,b = interval(0x14)
    return dict(historical=old, E0AC=list(map(s16,interval(0x8F))),E0AE=list(map(s16,interval(0x80))),
                E142_at_snapshot=[a,b], E144_if_hot_neutral_E146=[(a>>4)+2048,(b>>4)+2048])


def replay(roms, check):
    captures_info, trip = captures()
    ref, ac, tun, v3 = roms
    tables = json.loads((inv.OUTPUT/"inventar_kalibraci.json").read_text(encoding="utf-8"))
    axes = {int(r["offset"],16):[a["reference_nodes"] for a in r["axis_readback"]] for r in tables["inventory"]}
    rpms, maps = axes[0x11EAC]
    assert rpms == axes[0x10C50][0]
    # Only three distinct base surfaces. The active 10C50 curve has two
    # versions. Compare at the SAME internal RPM for every alternative.
    assert ref[0x11EAC:0x120AC] == ac[0x11EAC:0x120AC]
    assert ref[0x10C50:0x10C60] == ac[0x10C50:0x10C60]
    assert tun[0x10C50:0x10C60] == v3[0x10C50:0x10C60]
    assert all(r[0x111BA:0x112BA] == ref[0x111BA:0x112BA] for r in roms)
    surface = {j:[word(r,i) for i in range(0x11EAC,0x120AC,2)] for j,r in enumerate(roms)}

    @lru_cache(None)
    def gain(n):
        variants = []
        for r in (ref,tun):
            curve = r[0x10C50:0x10C60]
            values = []
            for rpm in range(n*32,n*32+32):
                h = Helper(r)
                h.run(0x1C2B4,0x99A,rpm)
                v = h.run(0x1C3A8,0xC50)
                assert v == interpolate(rpm,rpms,curve)
                values.append(v)
            variants.append(values)
        return bounds(variants)

    def bounds(variants):
        result = []
        for other in variants[1:]:
            delta = [y-x for x,y in zip(variants[0],other)]
            result.extend((min(delta),max(delta)))
        return result

    @lru_cache(None)
    def fuel(n,p):
        variants = []
        for j in (0,2,3):
            vals = surface[j]
            line = [interpolate(p,maps,vals[i:i+16]) for i in range(0,256,16)]
            values = []
            for rpm in range(n*32,n*32+32):
                h = Helper(roms[j])
                h.run(0x1C2B4,0x99A,rpm)
                h.run(0x1C354,0x7A1,p)
                v = h.run(0x1C42C,0x1EAC)
                assert v == interpolate(rpm,rpms,line)
                values.append(v)
            variants.append(values)
        return bounds(variants)

    # Check every raw RPM and every pressure column for the threshold factors.
    # This describes changed lookups only, not a reconstruction of the knock loop.
    discrete = {}
    for a in (0x10DC1,0x10DD1,0x11DA8,0x11950,0x11990):
        width = 2 if a==0x11DA8 else 1
        diffs = set()
        for n in range(256):
            ix = max(0,bisect_right(axes[a][0],n)-1)
            for iy in range(4 if len(axes[a])==2 else 1):
                idx = ix*4+iy if len(axes[a])==2 else ix
                pos = a+width*idx
                if ref[pos:pos+width] != tun[pos:pos+width]:
                    diffs.add((n,iy))
        if len(axes[a])==2:
            assert all((n,k) in diffs for n,_ in diffs for k in range(4))
        discrete[a] = {n for n,_ in diffs}
    union = set.union(*discrete.values())
    assert min(union)==98
    detail = [["vzorek","relace","ms_ESP","ot_min_od","ot_min_do","MAP_kPa","018.3_minus_128","018.4",
               "TUN_11EAC_delta_min","TUN_11EAC_delta_max","V3_11EAC_delta_min","V3_11EAC_delta_max",
               "TUN_V3_10C50_delta_min_pokud_aktivní","TUN_V3_10C50_delta_max_pokud_aktivní",
               "TUN_změněné_tabulky_při_E2E1_rovno_E24E","sousedé_90kPa_64rpm_1kPa"]]
    groups = {}
    active = []
    for i,(session,ms,n,p,k,q) in enumerate(trip):
        assert k<=128
        f = fuel(n,p)
        g = gain(n)
        assert min(f+g)>=0
        flat = (p>=180 and 0<i<len(trip)-1 and all(x[0]==session and x[3]>=180 and abs(x[3]-p)<=2
                    and abs(x[2]-n)<=2 for x in [trip[i-1],trip[i+1]]))
        which = ",".join(f"{a:X}" for a in discrete if n in discrete[a])
        detail.append([i+1,session,ms,n*32,n*32+31,p/2,k-128,q,*f,*g,which,int(flat)])
        metrics = {"TUN_base":f[:2],"V3_base":f[2:],"gain_if_enabled":g,
                   "TUN_knock_index":[int(n in union)]*2,
                   "TUN_knock_after_update":[int(all(m in union for m in (n-1,n,n+1))),
                                             int(any(m in union for m in (n-1,n,n+1)))]}
        conditions = ["all"]
        if k<128:
            conditions.append("negative")
        if p>=180:
            conditions.extend(["high","bin_"+str(bisect_right([62,63,78,98],n))])
            if k<128:
                conditions.append("negative_bin_"+str(bisect_right([62,63,78,98],n)))
            if n<62:
                conditions.append("low_high")
            if flat:
                conditions.append("flat")
                if n<62:
                    conditions.append("low_flat")
            if k<128:
                conditions.append("negative_high")
        for name in conditions:
            c = groups.setdefault(name,Counter())
            c["total"] += 1
            c["negative"] += int(k<128)
            c["min_step"] = min(c["min_step"], k-128)
            for quantity,(lo,hi) in metrics.items():
                c[quantity+"_every"] += int(lo>0)
                c[quantity+"_any"] += int(hi>0)
        active.append((session,p>=180))
    assert (groups["all"]["negative"],groups["high"]["total"],groups["high"]["negative"]) == (155,317,121)
    episodes = [["od","do","relace","vzorků","018.3_záporná","min_kroků","pod_1984","z_nich_záporná",
                 "pod_1984_sousedé","z_nich_záporná","pod_1984_počet_bez_prvních_dvou","z_nich_záporná"]]
    for (sess,high),g in groupby(range(len(active)),key=active.__getitem__):
        if not high:
            continue
        idx = list(g)
        low = [i for i in idx if trip[i][2]<62]
        smooth = [i for i in low if detail[i+1][-1]]
        late = [i for i in idx[2:] if trip[i][2]<62]
        def part(indices):
            return [len(indices),sum(trip[i][4]<128 for i in indices)]
        episodes.append([idx[0]+1,idx[-1]+1,sess,*part(idx),min(trip[i][4] for i in idx)-128,
                         *part(low),*part(smooth),*part(late)])
    assert sum(x[3] for x in episodes[1:])==317 and sum(x[4] for x in episodes[1:])==121
    shape = {str(k):sum(r[k]>0 for r in episodes[1:]) for k in (6,7,8,9,10,11)}
    assert (groups["low_high"]["negative"],groups["low_high"]["total"]) == (47,51)
    assert groups["low_high"]["TUN_base_any"]==groups["low_high"]["V3_base_any"]==0
    assert groups["low_high"]["gain_if_enabled_any"]==groups["negative_high"]["TUN_knock_after_update_any"]==0
    assert sum(x[8] for x in episodes[1:])==groups["low_flat"]["total"]
    assert sum(x[9] for x in episodes[1:])==groups["low_flat"]["negative"]
    assert (groups["negative_high"]["V3_base_every"],groups["negative_high"]["V3_base_any"])==(4,6)
    # Tabulate intersections separately. Whether both occur in the same row
    # cannot be deduced from the two individual percentages.
    bands=[["od_ot_min","do_ot_min","celkem","záporná","minimum","V3_jistá_změna_základu",
            "V3_možná_včetně_jisté","TUN_jistá_změna_základu","TUN_možná_včetně_jisté",
            "V3_průnik_jistý","V3_průnik_možný_včetně_jistého","TUN_průnik_jistý",
            "TUN_průnik_možný_včetně_jistého","10C50_při_aktivaci","10C50_průnik_při_aktivaci"]]
    for j,(lo,hi) in enumerate([(0,1983),(1984,2015),(2016,2495),(2496,3135),(3136,8191),("vše","")]):
        b="high" if j==5 else f"bin_{j}"
        both = groups.get("negative_"+b,Counter())
        c = groups[b]
        assert both["total"] == c["negative"]
        counts = [s[key+lim] for s in (c,both) for key in ("V3_base","TUN_base") for lim in ("_every","_any")]
        bands.append([lo,hi,c["total"],c["negative"],c["min_step"],*counts,
                      c["gain_if_enabled_every"],both["gain_if_enabled_every"]])
    assert all(sum(x[j] for x in bands[1:6])==bands[6][j] for j in [2,3,*range(5,15)])
    info = dict(captures=captures_info, stored_vs_log=stored_vs_diagnostic(roms),
                used=len(trip), excluded=55, groups=groups,
                high_sections=len(episodes)-1, high_sections_by_column=shape,
                grid_points=fuel.cache_info().currsize*32,curve_points=gain.cache_info().currsize*32,
                first_changed_raw={f"{k:X}":min(v) for k,v in discrete.items()})
    export(DRIVE/"vzorky.csv",detail,check)
    export(DRIVE/"useky.csv",episodes,check)
    export(DRIVE/"pasma_90kPa.csv",bands,check)
    export(DRIVE/"kontrola.json",info,check)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jizda",action="store_true")
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    own,roms = sources()
    result = {"inventory":inventory(roms,args.check), "software":software(own,roms,args.check),
              "diagnostics":diagnostic_domains(roms[0],args.check)}
    result["model_92kPa"]=matched_points(roms,result["software"]["sources"],args.check)
    export(OUT/"overeni.json",result,args.check)
    print(result["inventory"]["counts"], result["diagnostics"], flush=True)
    if args.jizda:
        info = replay(roms,args.check)
        print(info["grid_points"],"RPM/MAP",info["curve_points"],"RPM",info["used"],"samples")
    assert sources() == (own,roms)
    print("OK")


if __name__=="__main__":
    main()
