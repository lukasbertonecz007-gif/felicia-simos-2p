"""Screen the five ROM gaps and FD1A.2 for proven static references.

The local address propagation stops at control transfers and unknown operations.
It does not treat an unbounded index or an unknown DPP override as proof.
"""
import json

from inventory_calibration_2026_12_03 import (
    CATALOG, DISASSEMBLY, OUTPUT as INVENTORY, load_inputs, parse_disassembly,
)

OUTPUT = INVENTORY.parent / "RE_2026-12-04"
GAPS = ((0x10C48, 0x10C50), (0x10D2D, 0x10D31), (0x10D79, 0x10D87),
        (0x10F5C, 0x10F68), (0x11DC8, 0x11DE0))
REG_READ = {0xA8: 2, 0xA9: 1, 0x98: 2, 0x99: 1, 0xD4: 2, 0xF4: 1}
REG_WRITE = {0xB8: 2, 0xB9: 1, 0xC4: 2, 0xE4: 1}
MEM_READ = {0xF2: 2, 0xF3: 1, 0xC2: 1, 0xD2: 1, 0x42: 2, 0x43: 1}
MEM_WRITE = {0xF6: 2, 0xF7: 1, 0x04: 2, 0x05: 1, 0x24: 2, 0x25: 1,
             0x54: 2, 0x55: 1, 0x64: 2, 0x65: 1, 0x74: 2, 0x75: 1}


def mapping(direct_address, width, store):
    if store and direct_address <= 0xFD1A < direct_address + width:
        return "FD1A_low_byte"
    if not store and 0 <= direct_address < 0x4000:
        file_address = 0x10000 + direct_address
        if any(start < file_address + width and file_address < stop for start, stop in GAPS):
            return "gap"
    return None


def main():
    images, source_hashes = load_inputs(json.loads(CATALOG.read_text(encoding="utf-8")))
    reference = images["OK4326"]
    registers = {}
    prior_end = None
    hits = []
    bit_refs = []
    mapped_indirect_operations = 0
    for row in parse_disassembly(DISASSEMBLY):
        offset, raw, mnemonic = row["offset"], row["raw"], row["mnemonic"]
        if 0x10000 <= offset < 0x15000 or offset >= 0x18000:
            registers.clear()
            prior_end = None
            continue
        assert reference[offset:offset+len(raw)] == raw
        if prior_end != offset:
            registers.clear()
        prior_end = offset + len(raw)
        opcode = raw[0]
        immediate = int.from_bytes(raw[2:], "little")
        # All listed forms which can modify bit 2 of the low byte.
        if (len(raw) == 2 and raw[1] == 0x0D and opcode in (0x2E, 0x2F)
                or len(raw) == 4 and opcode == 0x0A and raw[1] == 0x0D and (raw[2] | raw[3]) & 4
                or len(raw) == 4 and opcode in (0xAA, 0xBA) and raw[1] == 0x0D and raw[3] >> 4 == 2
                or len(raw) == 4 and opcode in (0x4A, 0x3A, 0x5A, 0x6A, 0x7A)
                and raw[2] == 0x0D and raw[3] & 15 == 2):
            bit_refs.append((f"{offset:05X}", raw.hex().upper()))

        if len(raw) == 4 and opcode in MEM_READ | MEM_WRITE:
            store = opcode in MEM_WRITE
            width = (MEM_WRITE if store else MEM_READ)[opcode]
            label = mapping(immediate, width, store)
            if label:
                hits.append({"instruction": f"{offset:05X}", "raw": raw.hex().upper(),
                             "address": f"{immediate:04X}", "kind": label, "form": "literal"})
        if len(raw) >= 2 and opcode in REG_READ | REG_WRITE:
            register = raw[1] & 15
            if register in registers:
                mapped_indirect_operations += 1
                direct = (registers[register] + immediate) & 0xFFFF
                store = opcode in REG_WRITE
                width = (REG_WRITE if store else REG_READ)[opcode]
                label = mapping(direct, width, store)
                if label:
                    hits.append({"instruction": f"{offset:05X}", "raw": raw.hex().upper(),
                                 "address": f"{direct:04X}", "kind": label,
                                 "form": "local constant propagation"})

        if len(raw) == 2 and opcode == 0xE0:
            registers[raw[1] & 15] = raw[1] >> 4
        elif len(raw) == 4 and opcode == 0xE6 and raw[1] >= 0xF0:
            registers[raw[1] & 15] = immediate
        elif len(raw) == 4 and opcode in (0x06, 0x26) and raw[1] >= 0xF0:
            register = raw[1] & 15
            if register in registers:
                registers[register] = (registers[register] + (immediate if opcode == 0x06 else -immediate)) & 0xFFFF
        elif len(raw) == 2 and opcode in (0xF0, 0x00, 0x20):
            dest, src = raw[1] >> 4, raw[1] & 15
            if src in registers and (opcode == 0xF0 or dest in registers):
                initial = registers.get(dest, 0)
                value = registers[src]
                registers[dest] = (value if opcode == 0xF0 else
                                   initial + (value if opcode == 0x00 else -value)) & 0xFFFF
            else:
                registers.pop(dest, None)
        elif opcode in REG_READ:
            base, dest = raw[1] & 15, raw[1] >> 4
            width = REG_READ[opcode]
            if opcode in (0x98, 0x99) and base in registers:
                registers[base] = (registers[base] + width) & 0xFFFF
            registers.pop(dest if width == 2 else dest // 2, None)
        elif len(raw) == 4 and opcode in (0xF2, 0xF3, 0xC2, 0xD2) and raw[1] >= 0xF0:
            tag = raw[1] & 15
            registers.pop(tag // 2 if opcode == 0xF3 else tag, None)
        elif opcode in REG_WRITE or opcode in MEM_WRITE or mnemonic in ("CMP", "CMPB", "NOP"):
            pass
        else:
            # Deliberately discard address state on operations not modeled.
            registers.clear()

    inventory = json.loads((INVENTORY / "inventar_kalibraci.json").read_text(encoding="utf-8"))
    assert inventory["sha256"] == source_hashes
    neighbors = {}
    for start, end in GAPS:
        before = next(row for row in inventory["inventory"] if int(row["byte_span_exclusive"], 16) == start)
        after = next(row for row in inventory["inventory"] if int(row["offset"], 16) == end)
        assert all(blob[start:end] == reference[start:end] for blob in images.values())
        neighbors[f"{start:05X}"] = {"bytes": reference[start:end].hex(" ").upper(),
                                    "previous": before["offset"], "previous_end_exclusive": before["byte_span_exclusive"],
                                    "previous_dimensions": before["dimensions"], "previous_calls": before["calls"],
                                    "next": after["offset"]}
    OUTPUT.mkdir(exist_ok=True)
    result = {"source_sha256": source_hashes, "hits": hits, "gaps": neighbors, "direct_FD1A_2_bit_refs": bit_refs,
              "modeled_local_pointer_reads_and_writes": mapped_indirect_operations,
              "limit": "Unknown register indices, EXTP/EXTS paths, indirect calls and unmodeled instructions are outside this result."}
    (OUTPUT / "neprime_cteni_a_FD1A.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "source_sha256"}))


if __name__ == "__main__":
    main()
