"""Replay the scoped C166 E102 handler and compare it with a separate formula."""
import bisect
import hashlib
import json
import random
from collections import Counter

from inventory_calibration_2026_12_03 import CATALOG, OUTPUT as INVENTORY, load_inputs

OUTPUT = INVENTORY.parent / "RE_2026-12-04"
CODE = (
    (0x432E, 0x4346, "10d7f387b1197dfbf71d5b3dd97148d4c1cb95faa7e4e469da67f358c503581d", False),
    (0x487E, 0x4896, "445cc56074e222f6559fe8bf435c3da14bf6aec340ec84d1b5736ae1c8f946dc", True),
    (0x4D98, 0x50DC, "fb72f8df693df3aa60efe24477e03c87af323f8b4929e2711df82b7d756863e7", False),
    (0x444A, 0x4452, "087d1335aa300397425d9bc8f15a2ef5935e296bb9285e22ff4cd3087e54f4c8", True),
    (0x45EC, 0x4632, "100990b37430546e0cd9d18990b1a3618853e71a5079e4b94e772b504c28ee7a", False),
    (0x4684, 0x46C6, "b4a6f38e5edba2bfafed08b557848d0139e71b8b2c58489881870598814484c1", True),
    (0x1BF46, 0x1BF70, "6dcc86989c646dc7f6b9148a14cebce389cfe70795ef89d3fe8d3120dc51ca86", True),
    (0x1C106, 0x1C11A, "03aee28b2dacc405c75095c502eca43e8f3262f61b9975e95028978304a75ac7", True),
    (0x1BEEC, 0x1BF16, "d40490a460d147d8f4b9e2ab89065dee001f46362862bd4c2917c9e1441ce9ac", True),
    (0x1BFAA, 0x1BFC8, "90a84bf82be3e7a4ee64caf951203c0fdc57e155716545b13928b437796c2a91", True),
    (0x1C42C, 0x1C476, "8d26a2c8d215a5104fd15dfb4236c7b532fbb7d3770feaf6af8bf71df2ca7e1d", True),
    (0x5BA6, 0x5BD2, "b4c881535bfd920f1c1b93cac5704f5d51091eba4aa298fa75c3f1def7ba76e0", True),
    (0x151EA, 0x151F6, "741c6d16ab46f7c2c677413c1a78e51f1101f05c0455a3dfdc57fe30f6a32556", True),
)
TABLES = ("121D8", "11142", "11152", "11162", "11172", "11182", "11192",
          "111A2", "111AA", "111B2", "11AE0")
KEYS = (0xE100, 0xE102, 0xE104, 0xE106, 0xE06A, 0xE06C, 0xE072, 0xFD00)


def s16(value):
    return (value + 32768) % 65536 - 32768


def word(data, address):
    return int.from_bytes(data[address:address + 2], "little")


def saturate(value, lower, upper):
    return min(upper, max(lower, value))


def interpolate(x, nodes, values):
    if x <= nodes[0]:
        return values[0]
    if x >= nodes[-1]:
        return values[-1]
    i = bisect.bisect_right(nodes, x) - 1
    change = values[i + 1] - values[i]
    scaled = abs(change) * (x - nodes[i]) // (nodes[i + 1] - nodes[i])
    return values[i] + (-scaled if change < 0 else scaled)


def c01e(value, gain):
    scaled = abs(value) * gain // 256
    return -scaled if value < 0 else scaled


def read_axis(rom, logical_pointer, width):
    start = logical_pointer + 0x10000
    amount = int.from_bytes(rom[start:start + width], "little")
    return [int.from_bytes(rom[i:i + width], "little")
            for i in range(start + width, start + width * (1 + amount), width)]


def read_cells(rom, base, columns, rows, width):
    start = base + 0x10000
    return [int.from_bytes(rom[i:i + width], "little")
            for i in range(start, start + columns * rows * width, width)]


def read_grid(rom, base, axes):
    (x, xnodes), (y, ynodes) = axes
    columns = len(ynodes)
    cells = read_cells(rom, base, columns, len(xnodes), 2)
    rows = [interpolate(y, ynodes, cells[i:i + columns]) for i in range(0, len(cells), columns)]
    return interpolate(x, xnodes, rows)


class C166Path:
    """Fetch raw caller instructions; known pure helpers use scoped arithmetic stubs."""

    def __init__(self, rom, state, angle):
        self.rom = rom
        self.memory = {byte: (value >> shift) & 255 for address, value in state.items()
                       for byte, shift in ((address, 0), (address + 1, 8))}
        self.r = [0x7000] + [0] * 15
        self.angle = angle
        self.axes = [None, None]
        self.flags = (0, 0)
        self.visited = set()

    def get(self, address):
        if address < 0x4000:
            return word(self.rom, address + 0x10000)
        return self.memory.get(address, 0) | self.memory.get(address + 1, 0) << 8

    def put(self, address, value):
        self.memory[address] = value & 255
        self.memory[address + 1] = (value >> 8) & 255

    def byte(self, register):
        return (self.r[register // 2] >> ((register % 2) * 8)) & 255

    def put_byte(self, register, value):
        shift = (register % 2) * 8
        i = register // 2
        self.r[i] = (self.r[i] & ~(255 << shift)) | ((value & 255) << shift)

    def condition(self, condition):
        a, b = self.flags
        return {0: True, 2: a == b, 3: a != b, 8: a < b, 9: a >= b,
                10: s16(a) > s16(b), 11: s16(a) <= s16(b),
                12: s16(a) < s16(b), 13: s16(a) >= s16(b), 15: a <= b}[condition]

    def helper(self, address):
        first, second = self.r[12:14]
        if address == 0x5BA6:
            result = self.angle
        elif address in (0x1C2B4, 0x1C354, 0x1C264, 0x1C4BA):
            slot = int(address == 0x1C354)
            self.axes[slot] = (second, read_axis(self.rom, first, 2 if address == 0x1C2B4 else 1))
            return
        elif address == 0x1C42C:
            result = read_grid(self.rom, first, self.axes)
        elif address in (0x1C532, 0x1C3A8):
            value, nodes = self.axes[0]
            cells = read_cells(self.rom, first, len(nodes), 1, 1)
            if address == 0x1C532:
                result = cells[max(0, bisect.bisect_right(nodes, value) - 1)]
            else:
                result = interpolate(value, nodes, cells)
        elif address == 0x1BFAA:
            result = saturate(first - second, -32768, 32767)
        elif address == 0x1C01E:
            result = c01e(s16(first), second >> 8)
        elif address == 0x1BEEC:
            result = saturate(s16(first) + s16(second), -32768, 32767)
        elif address == 0x1C106:
            result = min(65535, first * second // 256)
        else:
            raise ValueError(f"Unmodeled helper {address:05X}")
        self.r[4] = result & 0xFFFF

    def run(self):
        pc = 0x4D98
        for _ in range(250):
            self.visited.add(pc)
            opcode, operand, low, high = self.rom[pc:pc + 4]
            a, b = operand >> 4, operand & 15
            value = low + (high << 8)
            following = pc + 2
            if opcode == 0xDB:
                return {addr: self.get(addr) for addr in KEYS}
            if opcode == 0xDA:
                self.helper(value + operand * 0x10000)
                following += 2
            elif opcode in (0x8A, 0x9A):
                bit_set = bool(self.get(0xFD00 + 2 * operand) & (1 << (high >> 4)))
                following += 2
                if bit_set == (opcode == 0x8A):
                    following += 2 * (low if low < 128 else low - 256)
            elif opcode == 0xEA:
                following = value if self.condition(a) else pc + 4
            elif opcode & 15 == 13:
                if self.condition(opcode >> 4):
                    following += 2 * (operand if operand < 128 else operand - 256)
            elif opcode == 0x88:
                self.r[b] -= 2
                self.put(self.r[b], self.r[a])
            elif opcode == 0x98:
                self.r[a] = self.get(self.r[b])
                self.r[b] += 2
            elif opcode == 0xB8:
                self.put(self.r[b], self.r[a])
            elif opcode == 0xA8:
                self.r[a] = self.get(self.r[b])
            elif opcode in (0x08, 0x28):
                self.r[a] = (self.r[a] + (b if opcode == 0x08 else -b)) & 0xFFFF
            elif opcode == 0xE0:
                self.r[b] = a
            elif opcode == 0xE6:
                self.r[b] = value
                following += 2
            elif opcode in (0xF2, 0xF6, 0xC2):
                if opcode == 0xF6:
                    self.put(value, 0 if operand == 0x8E else self.r[b])
                else:
                    self.r[b] = self.get(value) & (0xFF if opcode == 0xC2 else 0xFFFF)
                following += 2
            elif opcode == 0xF0:
                self.r[a] = self.r[b]
            elif opcode == 0xF1:
                self.put_byte(a, self.byte(b))
            elif opcode == 0xC0:
                self.r[b] = self.byte(a)
            elif opcode == 0x5C:
                self.r[b] = (self.r[b] << a) & 0xFFFF
            elif opcode == 0x81:
                self.r[a] = -self.r[a] & 0xFFFF
            elif opcode in (0x42, 0x46, 0x48):
                if opcode == 0x48:
                    self.flags = (self.r[a], b)
                else:
                    self.flags = (self.r[b], self.get(value) if opcode == 0x42 else value)
                    following += 2
            elif opcode & 15 == 15:
                address = 0xFD00 + 2 * operand
                self.put(address, self.get(address) | (1 << (opcode >> 4)))
            else:
                raise ValueError(f"Unsupported opcode at {pc:05X}: {opcode:02X}")
            pc = following
        raise ValueError("E102 path did not return")


def expected(rom, state, angle):
    def gain(table):
        nodes = read_axis(rom, 0x0803, 1)
        return rom[0x10000 + table + max(0, bisect.bisect_right(nodes, state[0xE24E]) - 1)]

    def temperature_gain(table):
        nodes = read_axis(rom, 0x0814, 1)
        return interpolate(state[0xE253], nodes, read_cells(rom, table, len(nodes), 1, 1))

    result = state.copy()
    result[0xE06A] = result[0xE06C] = angle
    angle_step = saturate(angle - state[0xE06C], -32768, 32767)
    result[0xE072] = angle_step & 0xFFFF
    result[0xE106] = read_grid(rom, 0x21D8, [(state[0xE002], read_axis(rom, 0x099A, 2)),
                                            (angle >> 8, read_axis(rom, 0x07F2, 1))])
    change = saturate(result[0xE106] - state[0xE106], -32768, 32767)
    prev = s16(state[0xE102])
    result[0xE102], result[0xE104] = change & 0xFFFF, state[0xE102]
    if not state[0xFD00] & 0x40:
        result[0xFD00] |= 0x40
        return result, "prime"

    throttle_bit = 1 if state[0xFD48] & 4 else 2
    if state[0xFD34] & throttle_bit:
        first, second = (0x1142, 0x1172) if prev >= 0 else (0x1152, 0x1162)
        temp, path = 0x11B2, "balanced"
    elif angle_step > 164 or change > 125:
        first, second = 0x1142, 0x1172
        if angle_step > 164 and prev <= 0:
            prev = result[0xE104] = 0
        temp, path = (0x1AE0 if state[0xFD28] & 8 else 0x11A2), "positive"
    elif angle_step < -164:
        first, second = 0x1152, 0x1162
        if prev >= 0:
            prev = result[0xE104] = 0
        temp, path = 0x11AA, "negative"
    else:
        first = second = temp = None
        path = "zero"

    addition = 0
    if temp is not None:
        value = saturate(c01e(change, gain(first)) - c01e(prev, gain(second)), -32768, 32767)
        if path == "positive":
            value = max(0, value)
        elif path == "negative":
            value = min(0, value)
        magnitude = abs(value) * temperature_gain(temp) // 2
        addition = saturate(-magnitude if value < 0 else magnitude, -32768, 32767)
    last = s16(state[0xE100])
    retention = gain(0x1182 if last >= 0 else 0x1192)
    result[0xE100] = saturate(addition + c01e(last, retention), -32768, 32767) & 0xFFFF
    return result, path


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images["OK4326"]
    for start, stop, digest, own_matches in CODE:
        assert all(hashlib.sha256(data[start:stop]).hexdigest() == digest
                   for name, data in images.items() if name != "own_5WP4326")
        own = images["own_5WP4326"][start:stop]
        assert (own == reference[start:stop]) == own_matches
        assert all(x == y or x == 0xFF for x, y in zip(own, reference[start:stop]))
    inventory = {row["offset"]: row for row in
                 json.loads((INVENTORY / "inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]}
    for offset in TABLES:
        row = inventory[offset]
        start, stop = int(offset, 16), int(row["byte_span_exclusive"], 16)
        for blob in images.values():
            assert blob[start:stop] == reference[start:stop]
            assert (word(blob, 0x103F6), s16(word(blob, 0x103F8)), word(blob, 0x10402)) == (164, -164, 125)
            assert (word(blob, 0x10226), blob[0x1009B], blob[0x10194]) == (288, 128, 0)
            for axis in row["axis_readback"]:
                start_axis = int(axis["offset"], 16)
                raw_axis = bytes.fromhex(axis["raw_by_image"]["OK4326"])
                assert blob[start_axis:start_axis + len(raw_axis)] == raw_axis

    # Clear adjacent high bytes of the byte inputs in the emulated RAM snapshot.
    cases = Counter()
    visited = set()
    rng = random.Random(121)
    sample_bank = [0, 124, 125, 126, 575, 800, 935, 1835, 32767, 32768, 65535]
    for _ in range(5000):
        angle, old_angle = (rng.choice(sample_bank + [rng.randrange(65536)]) for _ in range(2))
        rpm = rng.choice((448, 800, 2500, 5856, rng.randrange(8192)))
        state = {0xE002: rpm, 0xE24E: rpm // 32, 0xE253: rng.randrange(256),
                 0xE06C: old_angle, 0xE102: rng.choice(sample_bank), 0xE106: rng.choice(sample_bank),
                 0xE100: rng.choice(sample_bank), 0xFD00: rng.choice((0x40, 0x40, 0)),
                 0xFD34: rng.randrange(4), 0xFD48: rng.choice((0, 4)), 0xFD28: rng.choice((0, 8))}
        model = C166Path(reference, state, angle)
        actual = model.run()
        target, path = expected(reference, state, angle)
        assert all(value == target.get(addr, 0) for addr, value in actual.items()), (state, angle, actual, target)
        cases[path] += 1
        visited.update(model.visited)
    assert {0x4E32, 0x4E48, 0x4F0C, 0x4F24, 0x4F8A, 0x4FA0, 0x4FDC, 0x4FEA,
            0x5002, 0x504A, 0x508E, 0x50B0, 0x50CE}.issubset(visited)

    example = {0xE002: 448, 0xE24E: 14, 0xE253: 91, 0xE06C: 4 * 256,
               0xE100: 0, 0xE102: 0, 0xE106: 800, 0xFD00: 0x40, 0xFD34: 2, 0xFD48: 0}
    target, _ = expected(reference, example, 10 * 256)
    assert target[0xE106] == 935 and target[0xE102] == 135 and target[0xE100] == 196
    result = {"source_sha256": source_hashes, "code_checked": CODE, "tested_paths": dict(cases),
              "unique_instruction_offsets_executed": len(visited), "example_change_E100_counts": 196}
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "e102_model_audit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key not in {"code_checked", "source_sha256"}}))


if __name__ == "__main__":
    main()
