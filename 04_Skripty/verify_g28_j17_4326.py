"""Offline check of the first G28 capture, T6 timeout and J17 command.

Read-only input via the inventory. Execute the existing first-capture slice.
Translate the checked relay and scheduler paths only, without modelling
the relay hardware, driver feedback, other tasks, or interrupt latency.
"""
import json
from hashlib import sha256

from verify_g28_first_edges_136m import OUT, Slice, capture, check_code, exact
from virtual_4326 import OWN, inputs, word


PATTERNS = {
    0x17A9E: "e6000400 e6010500 e6020600",
    # J17 and N80 in the ordered actuator test. Output bits are SFR bits.
    0x185F0: "00900100 0cff",
    0x19000: "e7f82200 c2f52ef8 e4854ff8",
    0x17A76: "c0c4 f4a44ff8 c0a4 5c24 f0a4 d44a6686 d45a6886 da01ec7f",
    0x1A50A: "e6f2eb04 f6f21ee2 0d20 f2f41ee2 46f4eb04 3d05 e6f5df04 f6f51ee2",
    0x186EE: "32900100",
    0x19032: "e6f42800 f6f4f4f6 3a0404aa f2f51ee2 46f5eb04 3d05 8a0402a0 2ee4 0d01 2fe4",
    0x19052: "f2f41ee2 46f4df04 3d05 8a0402a0 1fe0 db00 1ee0 db00",
    0x1EEAA: "e6e40000 e6e54f00",
    # Initialization is a separate path. No assumption about its duration.
    0x08DE4: "e7f8fe00 65f8f8e3 f3f8f8e3 3d02 2fe4 0d01 2ee4 e6f42800 f6f4f6f6",
    0x08E98: "f78e24f8",
    # Both edges enabled, FD6E.3 before polarity test, FD6E.1 on both exits.
    0x1705E: "9bc0 3e37 4e37 0e37 1e37 2e37 6e37 f78e7df8",
    0x17070: "e6a48400 e6240000 e6b47600 1aacb0f0 e6cb7300",
    0x00200: "c6087ef8 cc00 9c00 3f37",
    0x0023E: "8ae006f0 6ea4 e6240417 e011 6fa4 0d05 6ea4 e6244cff e021 6fa4 1f37",
    0x00270: "e6f07802 ea00200c",
    # Same CP as the CC15 handler. R1 is the count of *extra* timer cycles.
    0x00098: "fa00240c",
    0x00C24: "c6087ef8 cc00 2811 9d0c 6f78 0acb4000 6eb4 6ea4 6ea8 6e90 0f37 4f37",
    0x00C46: "fc08 fb88",
    # Periodic event 10h and state dispatch. No queue overflow in this model.
    0x03AA2: "f3f25ff8 4924 3d04 5f26 f78e5ff8 0d02 258f5ff8",
    0x179C4: "9a261750 5e26 da01ea77",
    0x17830: "058f26f8 f3f826f8 3d24 e12a f7fa26f8 da01ae74",
    0x174EA: "e7f81000 c2f52af8 e4852ff8",
    0x17A16: "c0c4 f4a42ff8 c0a4 5c24 f0a4 d44a6686 d45a6886 da01ec7f",
    0x17FEC: "ecf5 ecf4 db00",
    0x186A6: "8e7e0100",
    0x17E8E: "f3f824f8 4985 eae0ac7f c084 5c14 06f43887 a844 9c04",
    0x18738: "a47e fc7e 3e7f",
    0x17EA4: "da01c0bc 8a260940",
    0x1BCC0: "9a370c30 f68ef6f6 e7f8fe00 65f8f8e3 f3f8f8e3 3d02 2fe4 db00 2ee4 db00",
    0x17EBE: "9a371010 da0176ba 9a370720 da0194ba e128 f7f824f8 ea00c47f e118 f7f824f8 ea00c47f",
    0x17EE2: "8a370200 ea00c47f",
    0x1BA76: "f68e06f7 f68ef6f6 e7f8fe00 65f8f8e3 f3f8f8e3 3d02 2fe4 db00 2ee4 db00",
    # Timeout while waiting for synchronization. Slot 0 of bank F6F6.
    0x17EFC: "da01debc 8a260840",
    0x1BCDE: "db00",
    0x17F14: "9a370620 da0156bb e128 f7f824f8 0d50 9a374e00 da015e70 da016872 da019a71 da015cbb f78e24f8 0d43",
    0x1BB5C: "da01dc72 e024 f6f406f7 f2f55802 f6f5f6f6 db00",
    0x17882: "058f27f8 f3f827f8 3d25 e7fa1400 f7fa27f8 da016a76 e10c 0d1a",
    0x1789C: "c0c4 5c14 d494f6f6 2d14 2891 3d0e c0c4 5c14 c494f6f6 c0c4 5c24 f0a4 d44af685 d45af885 da01ec7f",
    0x178C6: "c0c4 5c14 c494f6f6 09c1 43fc3a86 8de3",
    0x185F6: "2c7b0000",
    0x07B2C: "e118 75f8f8e3 f3f8f8e3 3d02 2fe4 db00 2ee4 f3f8db01 f7f8f9e3 db00",
}


def timer_limit(rom, level):
    cpu = Slice(rom)
    cpu.r[0] = word(rom, 0xC52)
    assert capture(cpu, 0, level, 0x1234) is None
    assert cpu.r[0] == 0x278 and cpu.m[0xF87D] == 1
    control = word(rom, 0x17072)
    assert control == 0x84  # T6UD=1, T6UDE=T6SR=T6M=0, T6I=4
    start, count = cpu.m[0xFE48], cpu.r[1]
    ticks, t, r = 0, start, count
    # 0C2A SUB R1,#1. 0C2C branches past the stop if there is no borrow.
    while True:
        ticks += t + 1
        t = 0xFFFF
        r = (r - 1) & 0xFFFF
        if r == 0xFFFF:
            break
    assert ticks == start + 1 + 65536 * count
    return dict(initial_T6=start, initial_R1=count, underflows=count+1, ticks=ticks)


def command(rom, pc, mask):
    # Execute MOVB immediate, ANDB/ORB, MOVB, JMPR NZ, BSET/BCLR P4.2.
    imm = rom[pc+2] if rom[pc] == 0xE7 else rom[pc+1] >> 4
    pc += 4 if rom[pc] == 0xE7 else 2
    assert word(rom, pc+2) == word(rom, pc+6) == 0xE3F8
    assert rom[pc] in (0x65, 0x75) and rom[pc+8] == 0x3D
    mask = mask & imm if rom[pc] == 0x65 else mask | imm
    target = pc + 10 + (2 * rom[pc+9] if mask else 0)
    assert rom[target+1] == 0xE4 and rom[target] in (0x2F, 0x2E)
    return mask, int(rom[target] == 0x2F)


def branch(rom, pc, flags):
    op, reg, distance, index = rom[pc:pc+4]
    assert reg == 0x37 and op in (0x8A, 0x9A) and not (index & 15)
    taken = bool(flags & (1 << (index >> 4))) == (op == 0x8A)
    return pc + 4 + (2*distance if taken else 0)


def waiting(rom, mask, out, flags):
    # Event 10h, F824=0, FD4C.4=1, no fault and no lock.
    assert not (flags & 5)
    if branch(rom, 0x1BCC0, flags) == 0x1BCC4:
        mask, out = command(rom, 0x1BCC8, mask)
    if branch(rom, 0x17EBE, flags) == 0x17EE2:
        assert branch(rom, 0x17EE2, flags) == 0x17EE6
        return mask, out, 0
    mask, out = command(rom, 0x1BA7E, mask)
    assert branch(rom, 0x17EC6, flags) == 0x17ED8
    return mask, out, rom[0x17ED9] >> 4


def verify(rom):
    for pc, pattern in PATTERNS.items():
        exact(rom, pc, pattern)
    assert word(rom, 0x19044) == 1259 and word(rom, 0x19058) == 1247
    assert 0x18666 + 4*rom[0x19002] == 0x186EE
    assert 0x18666 + 4*rom[0x174EC] == 0x186A6
    assert 0x10000 + word(rom, 0x17E9E) == 0x18738
    assert rom[0x1863A] == 17
    reload = word(rom, 0x10000 + word(rom, 0x1BB68))
    assert reload == 15
    limits = [timer_limit(rom, level) for level in (0, 1)]
    configs = {k: [] for k in ('low', 'high')}
    for pc in range(0x200, 0xC20, 2):
        if rom[pc:pc+2] != bytes.fromhex("e624"):
            continue
        key = {5892:'low', 65356:'high'}[word(rom,pc+2)]
        exact(rom, pc+4, 'e011 6fa4' if key == 'low' else 'e021 6fa4')
        configs[key].append(f'{pc:05X}')
    assert [len(v) for v in configs.values()] == [7,7]
    # Each isolated edge starts with F824=0, FD4C.4=1, FD6E.2=0, relay
    # command low after callback 07B2C. Enumerate even unreachable masks
    # as a truth table only. Leave unrelated mask bits unchanged.
    allowed = []
    for mask in range(256):
        a = command(rom, 0x1BCC8, mask)
        b = command(rom, 0x1BA7E, a[0])
        assert a == b == (mask & 0xFE, int(mask in (0,1)))
        assert command(rom, 0x7B2C, b[0]) == (mask | 1, 0)
        if a[1]:
            allowed.append(mask)
    # Model 1 -> timeout -> 0. No intervening edge, diagnostic test or other writer.
    examples = []
    for level in (0, 1):
        mask, out = command(rom, 0x7B2C, 0)
        assert (mask,out) == (1,0)
        assert waiting(rom, mask, out, 0) == (1,0,0)  # no capture
        flags = sum(1 << (rom[pc] >> 4) for pc in (0x208,0x258))
        mask, out, state = waiting(rom, mask, out, flags)
        assert (mask,out,state) == (0,1,1)
        assert branch(rom, 0x17F14, flags) == 0x17F24
        assert branch(rom, 0x17F24, flags) == 0x17FC4
        flags |= 1 << (rom[0xC3C] >> 4)
        assert branch(rom, 0x17F24, flags) == 0x17F28
        samples = [out]
        for remaining in reversed(range(reload)):
            if not remaining:
                mask, out = command(rom, int.from_bytes(rom[0x185F6:0x185FA],'little'), mask)
            samples.append(out)
        assert samples == [1]*reload + [0]
        assert waiting(rom, mask, out, 0) == (1,0,0)
        assert waiting(rom, mask, out, 10) == (0,1,1)
        examples.append(dict(P2_15_after_first_edge=level, T6_to_timeout=limits[level]['ticks'],
                             P4_2_from_reload_through_expiry=samples))
    low, high = [v['ticks'] for v in limits]
    return dict(limits=limits, T6_load_sites=configs, normalized_low_deg=180*low/(low+high),
                normalized_high_deg=180*high/(low+high), E3F8_masks_allowing_on=allowed,
                reload_after_loss=reload, examples=examples)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    images, _ = inputs()
    check_code(images)
    gap = slice(0x3AC0, 0x3B00)
    assert images[OWN][gap] == bytes([255])*64
    assert all(r[gap] == images["OK4326"][gap] != images[OWN][gap]
               for label,r in images.items() if label != OWN)
    results = {label:verify(rom) for label,rom in images.items()}
    assert all(v == results[OWN] for v in results.values())
    report = dict(sha256={k:sha256(v).hexdigest() for k,v in images.items()},
                  anchors={f'{a:05X}':h for a,h in PATTERNS.items()}, results=results,
                  cadence_limit="Own CC26 gap 03AC0-03AFF. Complete handler only in reference images.",
                  scope="Partial software model. No static sensor startup test or physical TDC reference.")
    (OUT/'G28_J17.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(len(results), "images,", len(PATTERNS), "anchors each.", results[OWN]['normalized_low_deg'])


if __name__ == '__main__':
    main()
