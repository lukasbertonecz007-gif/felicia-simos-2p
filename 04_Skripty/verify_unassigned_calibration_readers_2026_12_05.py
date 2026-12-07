"""Replay neighbouring Simos 2P lookup addresses and screen three ROM gaps."""

import json
from hashlib import sha256

from inventory_calibration_2026_12_03 import CATALOG, DISASSEMBLY, OUTPUT, fmt, load_inputs, parse_disassembly


OUT = OUTPUT.parent / "RE_2026-12-04/neprirazene_cteci_meze_raw.json"
GAPS = ((0x10D2D, 0x10D31), (0x10D79, 0x10D87), (0x11DC8, 0x11DE0))
CODE_WINDOWS = ((0, 0x10000), (0x15000, 0x18000), (0x18800, 0x20000))
WORD_READ = {0x82, 0x84, 0x92, 0xA2, 0xB2, 0xD4, 0xF2} | {bank + mode for bank in range(0, 0x80, 16) for mode in (2, 4)}
BYTE_READ = {0xA4, 0xC2, 0xD2, 0xF3} | {bank + mode for bank in range(0, 0x80, 16) for mode in (3, 5)}
BASE_FORMS = {0x06, 0xD4, 0xE6, 0xF4}
HELPERS = ((0x1C264, 0x1C2B4), (0x1C3A8, 0x1C3DE), (0x1C476, 0x1C498),
           (0x1C4BA, 0x1C50A), (0x1C532, 0x1C54A))
INTERPOLATION_TAIL = bytes.fromhex("F2F56AF6 F2FB6CF6 2024 9D06 8120 1B25 7BBB 22F40EFE DB00 1B25 7BBB 02F40EFE DB00")
# Site, first axis call, axis file address, optional second axis call, cell base, cell reader.
CALLS = (
    (0x169D4, 0x169CC, 0x1064C, None, 0x10D24, 0x1C532),
    (0x1598A, 0x15982, 0x10657, None, 0x10D29, 0x1C532),
    (0x09734, 0x0972C, 0x10652, None, 0x10D31, 0x1C3A8),
    (0x1567C, 0x15668, 0x1067E, None, 0x10D71, 0x1C3A8),
    (0x15670, 0x15668, 0x1067E, None, 0x10D75, 0x1C3A8),
    (0x0A758, 0x0A744, 0x106EB, 0x0A750, 0x11DA8, 0x1C53E),
    (0x157D6, 0x15796, 0x10673, None, 0x11DE0, 0x1C3C4),
    (0x157E6, 0x15796, 0x10673, None, 0x11DEC, 0x1C3C4),
)


def word(data, addr):
    return int.from_bytes(data[addr:addr + 2], "little")


class LookupAddressTrace:
    """Run only the helper opcodes needed to record lookup address reads."""

    def __init__(self, rom):
        self.rom = rom
        self.r = [0] * 16
        self.ram = {}
        self.end_bin = False
        self.carry = self.zero = False
        self.reads = []

    def load(self, logical, width):
        if logical < 0x4000:
            file_address = 0x10000 + logical
            self.reads.extend(range(file_address, file_address + width))
            return int.from_bytes(self.rom[file_address:file_address + width], "little")
        assert 0xF666 <= logical and logical + width <= 0xF671
        return sum(self.ram.get(logical + i, 0) << (8 * i) for i in range(width))

    def store(self, logical, value, width):
        assert 0xF666 <= logical and logical + width <= 0xF671
        for i in range(width):
            self.ram[logical + i] = value >> (8 * i) & 255

    def byte(self, code):
        return self.r[code // 2] >> ((code & 1) * 8) & 255

    def set_byte(self, code, value):
        shift = (code & 1) * 8
        self.r[code // 2] = (self.r[code // 2] & ~(255 << shift)) | ((value & 255) << shift)

    def run(self, pc, pointer, argument=0):
        self.r[12:14] = [pointer, argument]
        for _ in range(90):
            assert any(start <= pc < end for start, end in HELPERS), fmt(pc)
            op, operand = self.rom[pc:pc + 2]
            hi, lo = operand >> 4, operand & 15
            imm = word(self.rom, pc + 2)
            next_pc = pc + 2
            if op == 0xDB:
                return
            if op == 0xDA:
                # The remaining helper reads only RAM and MDL, after the cell fetches.
                assert self.rom[pc:pc + 4] == bytes.fromhex("DA0176C4"), fmt(pc)
                return
            if op in (0x2E, 0x2F):
                assert operand == 6
                self.end_bin = op == 0x2F
            elif op == 0x9A:
                assert operand == 6 and self.rom[pc + 3] == 0x20
                next_pc = pc + 4 + (0 if self.end_bin else 2 * self.rom[pc + 2])
            elif op in (0x9D, 0x3D):
                if not (self.carry if op == 0x9D else self.zero):
                    next_pc += 2 * int.from_bytes(bytes((operand,)), signed=True)
            elif op == 0xF0:
                self.r[hi] = self.r[lo]
            elif op == 0x00:
                self.r[hi] = (self.r[hi] + self.r[lo]) & 65535
            elif op == 0x28:
                self.r[hi] = (self.r[hi] - lo) & 65535
            elif op == 0x29:
                self.set_byte(hi, self.byte(hi) - lo)
                self.zero = self.byte(hi) == 0
            elif op == 0xE1:
                self.set_byte(lo, hi)
            elif op in (0x99, 0xA9):
                self.set_byte(hi, self.load(self.r[lo], 1))
                if op == 0x99:
                    self.r[lo] += 1
            elif op == 0xA8:
                self.r[hi] = self.load(self.r[lo], 2)
            elif op == 0x49:
                assert 8 <= lo < 12
                self.carry = self.byte(hi) < self.load(self.r[lo & 3], 1)
            elif op in (0x43, 0x25, 0xB4, 0xC2, 0xC5, 0xD4, 0xF4, 0xF7):
                next_pc = pc + 4
                if op == 0x43:
                    self.zero = self.byte(lo) == self.load(imm, 1)
                elif op == 0x25:
                    self.store(imm, self.load(imm, 1) - self.byte(lo), 1)
                elif op == 0xB4:
                    self.store(imm, self.load(self.r[lo], 1), 1)
                elif op == 0xC2:
                    self.r[lo] = self.load(imm, 1)
                elif op == 0xC5:
                    self.store(imm, self.byte(lo), 2)
                elif op == 0xF7:
                    self.store(imm, self.byte(lo), 1)
                elif op == 0xD4:
                    self.r[hi] = self.load(self.r[lo] + imm, 2)
                else:
                    self.set_byte(hi, self.load(self.r[lo] + imm, 1))
            else:
                raise ValueError(f"{pc:05X}: unexpected helper opcode {op:02X}")
            pc = next_pc
        raise ValueError("lookup trace exceeded the instruction limit")


def far_call(rom, pc):
    assert rom[pc] == 0xDA
    return (rom[pc + 1] << 16) | word(rom, pc + 2)


def trace_calls(rom, inventory_rows):
    traces = {}
    for site, axis_call, axis, second_call, base, reader in CALLS:
        assert rom[axis_call - 8:axis_call - 6] == b"\xe6\xfc"
        assert rom[site - 4:site - 2] == b"\xe6\xfc"
        assert word(rom, axis_call - 6) == axis - 0x10000
        assert word(rom, site - 2) == base - 0x10000 and far_call(rom, site) == reader
        selector = far_call(rom, axis_call)
        if second_call:
            assert far_call(rom, second_call) == 0x1C4E0
            assert rom[second_call - 8:second_call - 6] == b"\xe6\xfc"
            second = word(rom, second_call - 6)
            # C4E0 writes F66E/F670. Sweeping all its inputs separately suffices
            # because its address selection does not read or write F66F.
            for value in range(256):
                trace = LookupAddressTrace(rom)
                trace.ram[0xF66F] = 15
                trace.run(0x1C4E0, second, value)
                assert trace.ram[0xF66F] == 15
        fetches = set()
        at_extremes = {}
        for value in range(256):
            trace = LookupAddressTrace(rom)
            trace.run(selector, axis - 0x10000, value)
            if second_call:
                trace.run(0x1C4E0, second, 0)
            trace.reads.clear()
            trace.run(reader, base - 0x10000)
            fetches.update(trace.reads)
            if value in (0, 255):
                at_extremes[value] = [fmt(address) for address in trace.reads]
        end = int(inventory_rows[fmt(base)]["byte_span_exclusive"], 16)
        assert fetches == set(range(base, end))
        assert not any(start <= address < stop for address in fetches for start, stop in GAPS)
        traces[fmt(site)] = {"selector": fmt(selector), "axis": fmt(axis), "axis_count": rom[axis],
                             "axis_input_cases": 256, "reader": fmt(reader), "byte_reads_at_input_extremes": at_extremes,
                             "cell_bytes_read_range_exclusive": [fmt(base), fmt(end)]}
        if second_call:
            traces[fmt(site)]["second_selector_256_cases_preserves_F66F"] = fmt(second_call)
    return traces


def screen_operands(rom, rows, calls):
    findings = {fmt(start): {"direct_or_index_base_hits": [], "nearby_bases": []} for start, _ in GAPS}
    for lo, hi in CODE_WINDOWS:
        for pc in range(lo, min(hi, len(rom) - 3), 2):
            op = rom[pc]
            width = 2 if op in WORD_READ else int(op in BYTE_READ or op in BASE_FORMS)
            if not width:
                continue
            address = word(rom, pc + 2)
            physical_alias = 0x10000 + (address & 0x3FFF)
            row = rows.get(pc)
            boundary = bool(row and row["raw"] == rom[pc:pc + 4])
            for start, stop in GAPS:
                record = {"pc": fmt(pc), "raw": rom[pc:pc + 4].hex(" "), "operand": fmt(address),
                          "matches_reference_instruction_boundary": boundary}
                if not boundary and pc - 2 in rows and len(rows[pc - 2]["raw"]) == 4:
                    containing = rows[pc - 2]["raw"]
                    if containing == rom[pc - 2:pc + 2]:
                        record["lies_inside_instruction_at"] = fmt(pc - 2)
                if start < physical_alias + width and physical_alias < stop:
                    findings[fmt(start)]["direct_or_index_base_hits"].append(record)
                elif op in BASE_FORMS and start - 48 <= physical_alias < start:
                    linked = calls.get(fmt(pc + 4), ())
                    record["known_lookup_table"] = fmt(physical_alias) if fmt(physical_alias) in linked else None
                    findings[fmt(start)]["nearby_bases"].append(record)
    return findings


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images["OK4326"]
    inventory = json.loads((OUTPUT / "inventar_kalibraci.json").read_text(encoding="utf-8"))
    assert inventory["sha256"] == source_hashes
    by_base = {row["offset"]: row for row in inventory["inventory"]}
    calls = {}
    for row in inventory["sites"]:
        calls[row["call"]] = (row["pointer_screen"], row.get("strict_context_pointer"))
    rows = {row["offset"]: row for row in parse_disassembly(DISASSEMBLY)}
    for rom in images.values():
        assert rom[0x17A9E:0x17AA2] == bytes.fromhex("E6000400")
        assert rom[0x1C476:0x1C498] == INTERPOLATION_TAIL
        for start, end in GAPS + HELPERS:
            assert rom[start:end] == reference[start:end], fmt(start)
        for site, axis_call, _, _, _, _ in CALLS:
            assert rom[axis_call - 8:site + 4] == reference[axis_call - 8:site + 4], fmt(site)
    traces = {name: trace_calls(rom, by_base) for name, rom in images.items()}
    assert all(value == traces["OK4326"] for value in traces.values())
    probes = {name: screen_operands(rom, rows, calls) for name, rom in images.items()}
    assert all(value == probes["OK4326"] for value in probes.values())
    for (start, _), group in zip(GAPS, probes["OK4326"].values()):
        assert all(row.get("lies_inside_instruction_at") for row in group["direct_or_index_base_hits"])
        for row in group["nearby_bases"]:
            base = row["known_lookup_table"]
            if base is None:
                assert row.get("lies_inside_instruction_at"), row
            else:
                end = by_base[base]["byte_span_exclusive"]
                assert int(end, 16) <= start
                row["known_lookup_end_exclusive"] = end
    report = {
        "sha256": source_hashes, "code_windows_exclusive": [[fmt(a), fmt(b)] for a, b in CODE_WINDOWS],
        "gap_bytes_identical_all_four": {fmt(a): reference[a:b].hex(" ") for a, b in GAPS},
        "lookup_address_traces_identical_all_four": traces["OK4326"],
        "operand_candidates_identical_all_four": probes["OK4326"],
        "helper_sha256_identical_all_four": {fmt(a): sha256(reference[a:b]).hexdigest() for a, b in HELPERS},
        "interpolation_tail_raw": INTERPOLATION_TAIL.hex(" "),
        "limit": "Normal DPP0=4 for the lookup traces. Literal/displacement screening does not resolve arbitrary runtime bases or all page/segment overrides.",
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(CALLS) * 256 * len(images)} caller/input address traces plus the second-axis sweep in four ROMs.")


if __name__ == "__main__":
    main()
