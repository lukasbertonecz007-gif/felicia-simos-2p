"""Replay the C167 lookup routines on the stock data. Never modify a source image."""
import csv
import json
from collections import Counter
from hashlib import sha256
from itertools import product

from inventory_calibration_2026_12_03 import (
    CATALOG, DISASSEMBLY, FIRST_MAP, DATA_END, OUTPUT, fmt, load_inputs, parse_disassembly,
)
from verify_unassigned_calibration_readers_2026_12_05 import (
    CODE_WINDOWS, BASE_FORMS, BYTE_READ, WORD_READ, LookupAddressTrace, word,
)

OUT = OUTPUT.parent / "RE_2026-12-15"
OWN = "own_5WP4326"
REF = "OK4326"
AXIS = {(False, 1): (0x1C264, 0x1C354), (False, 2): (0x1C2B4, 0x1C302),
        (True, 1): (0x1C4BA, 0x1C4E0), (True, 2): (0x1C50A, None)}
READERS = {(False, 1, 1): 0x1C3A8, (False, 1, 2): 0x1C3C4,
           (False, 2, 1): 0x1C3DE, (False, 2, 2): 0x1C42C,
           (True, 1, 1): 0x1C532, (True, 1, 2): 0x1C53E, (True, 2, 1): 0x1C54A}


def inputs():
    images, hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    inv = json.loads((OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))
    assert hashes == inv["sha256"]
    assert all(rom[0x1C264:0x1C564] == images[REF][0x1C264:0x1C564] for rom in images.values())
    return images, inv


class Helper(LookupAddressTrace):
    """Only the instructions in 1C264..1C563. Record every DPP0 data fetch.

    The inherited memory interface accepts just the ROM page and F666..F670.
    The MDL product and quotient at FE0E are kept separate from those regions.
    """
    def __init__(self, rom):
        super().__init__(rom)
        self.ends = {2: False, 3: False}
        self.mdl = 0

    def run(self, pc, pointer, argument=0):
        self.r[12:14] = [pointer, argument]
        r, stack = self.r, []
        for _ in range(400):
            assert 0x1C264 <= pc < 0x1C564, fmt(pc)
            op, arg = self.rom[pc:pc+2]
            hi, lo = arg >> 4, arg & 15
            imm = word(self.rom, pc + 2)
            nxt = pc + 2
            if op == 0xDB:
                if not stack:
                    return r[4]
                nxt = stack.pop()
            elif op == 0xDA:
                assert arg == 1 and imm in (0xC476, 0xC498)
                stack.append(pc+4)
                nxt = 0x10000 + imm
            elif op in (0x2E, 0x2F, 0x3E, 0x3F):
                assert arg == 6
                self.ends[op >> 4] = bool(op & 1)
            elif op in (0x8A, 0x9A):
                assert arg == 6 and imm >> 12 in (2, 3)
                take = self.ends[imm >> 12] == (op == 0x8A)
                nxt = pc + 4 + (2 * (imm & 255) if take else 0)
            elif op in (0x9D, 0x3D):
                if not (self.carry if op == 0x9D else self.zero):
                    nxt += 2 * (arg if arg < 128 else arg - 256)
            elif op == 0xF0:
                r[hi] = r[lo]
            elif op == 0xF1:
                self.set_byte(hi, self.byte(lo))
            elif op == 0xE1:
                self.set_byte(lo, hi)
            elif op == 0x00:
                r[hi] = (r[hi] + r[lo]) & 65535
            elif op == 0x28:
                r[hi] = (r[hi] - lo) & 65535
            elif op == 0x29:
                self.set_byte(hi, self.byte(hi) - lo)
                self.zero = self.byte(hi) == 0
            elif op in (0x98, 0x99, 0xA8, 0xA9):
                width = 2 - (op & 1)
                value = self.load(r[lo], width)
                if width == 1:
                    self.set_byte(hi, value)
                else:
                    r[hi] = value
                if op < 0xA0:
                    r[lo] += width
            elif op in (0x48, 0x49):
                assert 8 <= lo < 12
                self.carry = (r[hi] if op == 0x48 else self.byte(hi)) < self.load(r[lo & 3], 2 - (op & 1))
            elif op == 0x20:
                self.carry = r[hi] < r[lo]
                r[hi] = (r[hi] - r[lo]) & 65535
            elif op == 0x81:
                r[hi] = -r[hi] & 65535
            elif op == 0x1B:
                self.mdl = r[hi] * r[lo]
            elif op == 0x7B:
                assert arg == 0xBB and r[11] > 0
                self.mdl //= r[11]
            elif op in (0x02, 0x22, 0x24, 0x25, 0x43, 0x94, 0xB4, 0xC2,
                        0xC5, 0xD4, 0xF2, 0xF4, 0xF6, 0xF7):
                nxt += 2
                if op in (0x02, 0x22):
                    assert imm == 0xFE0E
                    r[lo] = (r[lo] + (self.mdl if op == 2 else -self.mdl)) & 65535
                elif op in (0x24, 0x25):
                    w = 2 - (op & 1)
                    self.store(imm, self.load(imm, w) - (r[lo] if w == 2 else self.byte(lo)), w)
                elif op == 0x43:
                    self.zero = self.byte(lo) == self.load(imm, 1)
                elif op in (0x94, 0xB4):
                    w = 2 if op == 0x94 else 1
                    self.store(imm, self.load(r[lo], w), w)
                elif op in (0xC2, 0xF2):
                    r[lo] = self.load(imm, 1 if op == 0xC2 else 2)
                elif op == 0xD4:
                    r[hi] = self.load(r[lo]+imm, 2)
                elif op == 0xF4:
                    self.set_byte(hi, self.load(r[lo]+imm, 1))
                else:
                    self.store(imm, r[lo] if op == 0xF6 else self.byte(lo), 1 if op == 0xF7 else 2)
            else:
                raise ValueError(f"{pc:05X}: {op:02X}")
            pc = nxt
        raise ValueError("lookup did not return")


def runs(indices):
    result = []
    for i in sorted(indices):
        if result and result[-1][1] == i:
            result[-1][1] += 1
        else:
            result.append([i, i+1])
    return result


def nodes_at(rom, base, w):
    get = lambda p: int.from_bytes(rom[p:p+w], "little")
    return [get(base+i*w) for i in range(1, get(base)+1)]


def one_axis(rom, base, w, discrete, pos):
    nodes = nodes_at(rom, base, w)
    assert nodes == sorted(nodes) and 1 <= len(nodes) <= 16
    limit = (1 << (8*w)) - 1
    # The only data-dependent splits are unsigned comparisons with the knots.
    domain = range(256) if w == 1 else sorted({0, limit} | {
        n+d for n in nodes for d in (-1, 0, 1) if 0 <= n+d <= limit})
    states = {}
    for x in domain:
        t = Helper(rom)
        t.run(AXIS[discrete, w][pos], base - 0x10000, x)
        index = t.ram[0xF66F - pos]
        assert index == max((i for i, n in enumerate(nodes) if n <= x), default=0)
        if pos:
            assert t.ram[0xF670] == len(nodes)
        assert min(t.reads) == base and max(t.reads) < base + w*(1+len(nodes))
        end = discrete or x < nodes[0] or x >= nodes[-1]
        if not discrete:
            assert t.ends[2+pos] == end
        states.setdefault((index, end), x)
    return nodes, states, len(domain)


def classify_calls(images, inv):
    rom = images[REF]
    sites, intact, literal = {}, Counter(), Counter()
    helpers = set()
    for s in inv["sites"]:
        pc, addr, routine = [int(s[k], 16) for k in ("call", "pointer_screen", "helper")]
        assert pc not in sites and rom[pc:pc+4] == bytes.fromhex(s["opcode"])
        mov = b"\xe6\xfc" + (addr-0x10000).to_bytes(2, "little")
        distance = next(d for d in range(4, 16, 2) if rom[pc-d:pc-d+4] == mov)
        assert s["type"] == "axis" or distance == 4
        literal[(s["type"], distance)] += 1
        for key, image in images.items():
            if image[pc-distance:pc+4] == rom[pc-distance:pc+4]:
                intact[key, s["type"]] += 1
            else:
                assert key == OWN
        sites[pc] = (addr, routine)
        helpers.add(routine)
    assert len(helpers) == 14 and len(sites) == 416
    # Check aligned direct far calls in the usual code windows, including calls
    # into the interiors. The eight interpolation calls are internal to the library.
    extra = {}
    for key, image in images.items():
        hits = {p: 0x10000+word(image, p+2) for lo, hi in CODE_WINDOWS for p in range(lo, hi-3, 2)
                if image[p:p+2] == b"\xda\x01" and 0xC264 <= word(image, p+2) < 0xC564}
        unexpected = {p: dest for p, dest in hits.items() if p not in sites}
        assert len(unexpected) == 8 and all(0x1C3A8 <= p < 0x1C476 and
                                           v in (0x1C476, 0x1C498) for p, v in unexpected.items())
        assert all(hits[pc] == sites[pc][1] for pc in hits.keys() & sites.keys())
        extra[key] = {"direct_calls_excluding_interpolation": len(hits)-len(unexpected),
                      "intact_pointer_and_call": {t: intact[key, t] for t in ("value", "axis")}}
    return set(sites.values()), {"by_image": extra,
        "pointer_distance_bytes": {f"{t}_{d}": n for (t, d), n in sorted(literal.items())}}


def replay(rom, inv, sites):
    axes, all_reads, mapped, details = {}, set(), set(), []
    for row in inv["inventory"]:
        base, end = int(row["offset"], 16), int(row["byte_span_exclusive"], 16)
        discrete = row["lookup_mode"] == "discrete"
        size = 1 if row["encoding"] == "u8" else 2
        configs, choices, shape = [], [], []
        for pos, a in enumerate(row["axis_readback"]):
            addr = int(a["offset"], 16)
            w = 1 if a["format"] == "u8" else 2
            pc = AXIS[discrete, w][pos]
            assert (addr, pc) in sites
            if (addr, pc) not in axes:
                axes[addr, pc] = one_axis(rom, addr, w, discrete, pos)
            nodes, states, _ = axes[addr, pc]
            configs.append((pc, addr - 0x10000))
            choices.append(states.items())
            shape.append(len(nodes))
        reader = READERS[discrete, len(shape), size]
        assert (base, reader) in sites
        assert end-base == shape[0]*(shape[1] if len(shape)>1 else 1)*size
        assert not mapped.intersection(range(base, end))
        mapped.update(range(base, end))
        read, count = set(), 0
        for sample in product(*choices):
            count += 1
            t = Helper(rom)
            coords = []
            for (pc, ptr), ((idx, edge), x) in zip(configs, sample):
                t.run(pc, ptr, x)
                coords.append([idx] if edge else [idx, idx+1])
            t.reads.clear()
            v = t.run(reader, base - 0x10000)
            assert v <= (1 << (8*size)) - 1
            expected = []
            for xy in product(*coords):
                i = xy[0] if len(xy) == 1 else xy[0]*shape[1]+xy[1]
                expected.extend(range(base+i*size, base+(i+1)*size))
            assert t.reads == expected, (row["offset"], sample, t.reads, expected)
            read.update(t.reads)
        assert set(range(base, end)) >= read
        all_reads.update(read)
        details.append([fmt(base), fmt(end), fmt(reader), row["axes"], row["dimensions"],
                        count, len(read), end-base, fmt(min(read)), fmt(max(read))])
    assert len(details) == 184 and len(mapped) == 5620
    return axes, all_reads, mapped, details


def axis_residue(rom, inv, used):
    pointers, area = set(), set()
    for s in inv["sites"]:
        if s["type"] != "axis":
            continue
        addr, pc = int(s["pointer_screen"], 16), int(s["helper"], 16)
        w = 1 if s["encoding"] == "u8" else 2
        pointers.add((addr, pc))
        area.update(range(addr, addr+w*(1+len(nodes_at(rom, addr, w)))))
    distinct = {a for a, _ in pointers}
    assert distinct - {a for a, _ in used} == {0x10948, 0x10959}
    assert pointers - set(used) == {(0x10948, 0x1C4BA), (0x10959, 0x1C4E0), (0x106A2, 0x1C264)}
    leftover = {}
    for start, end in runs(set(range(0x105E8, FIRST_MAP))-area):
        p = start
        while p < end:
            w = 1 if p < 0x1099A else 2
            nodes = nodes_at(rom, p, w)
            assert 1 <= len(nodes) <= 16
            leftover[fmt(p)] = {"width": w, "knots_if_axis": nodes}
            p += w*(1+len(nodes))
        assert p == end
    assert len(leftover) == 14 and {k for k,v in leftover.items() if any(v["knots_if_axis"])} == {"1066A","1068A"}
    return {"unique_referenced": len(distinct), "unique_used_by_rom_tables": len({a for a, _ in used}),
            "ram_axes": ["10948", "10959"], "setup_without_matching_value_family": "0A3FA/106A2",
            "unreferenced_candidates_only": leftover}


def operand_screen(images, holes, candidates):
    rows = {r["offset"]: r["raw"] for r in parse_disassembly(DISASSEMBLY)}
    findings = {fmt(lo): set() for lo, _ in holes}
    literals = {a: set() for a in candidates}
    near_calls = set()
    for im, rom in images.items():
        for start, stop in CODE_WINDOWS:
            for pc in range(start, stop-3, 2):
                op = rom[pc]
                if op in (0xCA, 0xBB) and rows.get(pc) == rom[pc:pc+(4 if op==0xCA else 2)]:
                    dest = ((pc & 0x10000) + word(rom,pc+2)) if op == 0xCA else (
                        pc+2+2*int.from_bytes(rom[pc+1:pc+2], "little", signed=True))
                    if dest in (0x6032,0x16998) or 0x1C264 <= dest < 0x1C564:
                        near_calls.add((fmt(pc),fmt(dest),im))
                w = 2 if op in WORD_READ else int(op in BYTE_READ | BASE_FORMS)
                if not w or rows.get(pc) != rom[pc:pc+4]:
                    continue
                # Direct DPP0 form or a base constant. No assumption about other DPPs.
                a = 0x10000 + word(rom, pc+2)
                if 0x105E8 <= a < FIRST_MAP and fmt(a) in literals:
                    literals[fmt(a)].add((fmt(pc),rom[pc:pc+4].hex(),im))
                if FIRST_MAP-1 <= a < DATA_END:
                    for lo, hi in holes:
                        if lo < a+w and a < hi:
                            findings[fmt(lo)].add((fmt(pc), rom[pc:pc+4].hex(), im))
    return {"aligned_dpp0_operands_or_constants": {key: sorted(v) for key, v in findings.items()},
            "candidate_axis_start_operands": {key: sorted(v) for key,v in literals.items()},
            "CALLA_CALLR_to_lookup_or_6032_or_16998":sorted(near_calls)}


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    images, inv = inputs()
    sites, calls = classify_calls(images, inv)
    axes, reached, mapped, details = replay(images[OWN], inv, sites)
    holes = runs(set(range(FIRST_MAP, DATA_END)) - mapped)
    assert len(holes) == 12 and mapped-reached == set(range(0x10E45, 0x10E4B))
    assert all(len({rom[a:b] for rom in images.values()}) == 1 for a, b in holes)
    for name in ("AC4329", "TUN_5WP4352"):
        assert replay(images[name], inv, sites)[1:3] == (reached, mapped)
    assert images[REF][0x10000:] == images[OWN][0x10000:]
    axis_info = axis_residue(images[OWN], inv, axes)
    screen = operand_screen(images, holes, axis_info["unreferenced_candidates_only"])
    assert not screen["CALLA_CALLR_to_lookup_or_6032_or_16998"]
    assert all(not screen["aligned_dpp0_operands_or_constants"][fmt(a)] for a,b in holes if any(images[OWN][a:b]))
    sheet = {"rom_sha256": inv["sha256"], "direct_calls": calls,
             "lookup_code_sha256": sha256(images[OWN][0x1C264:0x1C564]).hexdigest(),
             "axis_screen": axis_info,
             "unique_axis_and_helper_pairs_tested_for_rom": len(axes),
             "axis_samples_for_rom": sum(v[2] for v in axes.values()),
             "table_address_cases_per_replay": sum(d[5] for d in details),
             "declared_bytes": len(mapped), "reached_bytes": len(reached),
             "within_objects_not_addressed": [[fmt(a), fmt(b)] for a, b in runs(mapped-reached)],
             "outside_objects": {fmt(a): {"end_exclusive": fmt(b), "length": b-a,
                                  "zero": not any(images[OWN][a:b])} for a, b in holes},
             **screen}
    OUT.mkdir(exist_ok=True)
    (OUT/"pokryti_adres.json").write_text(json.dumps(sheet, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    with (OUT/"cteni_184.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";", lineterminator="\n")
        writer.writerow(["offset", "end_exclusive", "reader", "axes", "dimensions", "address_cases",
                         "bytes_read", "bytes_declared", "min_read", "max_read_inclusive"])
        writer.writerows(details)
    print(len(details), len(mapped), len(reached), len(holes), sheet["table_address_cases_per_replay"])


if __name__ == "__main__":
    main()
