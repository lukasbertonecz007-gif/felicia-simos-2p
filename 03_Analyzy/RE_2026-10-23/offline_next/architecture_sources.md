# C167SR-LM architecture and address mapping — verified notes

Date: 2026-10-23. Scope: read-only analysis of the local 128 KiB image and Infineon-authored documentation. No ECU, programmer, or GUI was operated for this research.

## Confirmed device and internal ROM

The user explicitly confirmed the processor marking as **SAK-C167SR-LM**; this is no longer a guess from the photograph. Infineon's combined C167CR/C167SR data sheet (V3.3, 2005-02, printed p. 6, derivative table) lists SAK-C167SR-LM with no program ROM and 2 KiB XRAM. The same table distinguishes C167CR-16RM, which has 128 KiB on-chip ROM. The C167CR derivatives manual (V3.1, 2000-03, printed p. 1-1) lists C167SR-LM as a supported ROMless version.

Therefore the ECU's 128 KiB AM27C010 image is consistent with external code memory; the C167SR-LM itself does not contain a 128 KiB internal ROM. The data sheet's EA pin definition (printed p. 14) says EA low during/after reset starts execution from external memory and that ROMless parts must tie EA low. This is the family behavior; the exact ECU board straps and connections remain board-specific.

The manual's internal-ROM mapping description (printed pp. 3-2–3-3) applies to derivatives that actually have internal ROM: ROMEN enables/disables it, ROMS1 maps the *lower 32 KiB* internal ROM area at segment 0 (00:0000–7FFF) or segment 1 (01:0000–7FFF), and ROM larger than 32 KiB expands from 01:8000. This is not a general low-64-KiB alias rule and does not apply as internal ROM remapping on the confirmed ROMless SAK-C167SR-LM.

## Reset, bus mode, segments, and CALLS

The C167CR/SR manual (printed p. 5-5) places the reset vector at 00:0000. In the normal reset mode the first code fetch is from that location; EA determines internal versus external start where internal ROM exists. For external start, PORT0 strap bits initialize BUSCON0: P0L.7/.6 select bus width and multiplexed/demultiplexed mode (manual printed pp. 19-7, 19-17). Other PORT0 straps select how many high segment address lines Port 4 presents; the default without pulldowns is A17–A16, giving 256 KiB of direct address space (printed p. 9-9). A board can also decode chip-selects or external banks. These settings affect the external bus and memory selection, not the immediate arithmetic of a CALLS target.

C167 code addresses use CSP:IP. The manual (printed pp. 4-19–4-20) says CSP selects one of 256 64-KiB code segments, IP is the intra-segment offset, and the physical code address is formed by extending IP with CSP. With segmentation disabled, IP is used directly as the 16-bit address. The C166 Family instruction-set manual (printed p. 62) defines CALLS as an absolute branch: it pushes CSP/IP, then sets CSP to operand 1 and IP to operand 2; encoding is DA SS MM MM. Thus CALLS 00:4110 means CPU code address 00:4110 (physical 0x004110 in segmented mode; also offset 0x4110 in non-segmented mode). It is a byte address; DPP does not participate in instruction fetches.

Whether CPU address 0x004110 equals byte offset 0x4110 in this EPROM file depends on the board wiring and dump geometry. With a straightforward 8-bit external ROM mapping, A0–A16 connected in order and no bank/window translation, it does. The CPU manual alone cannot prove the ECU's actual chip-select decode, address wiring, bank selection, or whether the programmer dump is arranged as one byte lane. For this ROMless CPU, an on-chip ROMS1 remap cannot explain a different target file offset. External glue logic or a non-linear dump layout could, but neither is established here.

## Testable observations in own_0.bin

The analyzed image is 131,072 bytes (128 KiB), SHA-256 `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06`. The three 2026-10-23 live XGPro read files have the same size and SHA-256.

At file offset 0 the bytes are `FA 01 98 7A`: JMPS segment 01, offset 0x7A98. Under a straightforward linear mapping this branches to physical code address / file offset 0x17A98. That location contains `E6 08 10 F6 ...`, which the existing Ghidra listing decodes as startup instructions; file offset 0x7A98 instead begins `F6 F4 FA F6 ...` and is different. This is consistent with a ROMless external image wired to expose the segment-1/A16 address line. It is a BIN consistency check, not proof of the ECU board's pin wiring or reset strap state.

The existing Ghidra listing has reachable code at 0x41AE with bytes `DA 01 B4 C2` and target 0x1C2B4; the target bytes exist at that file offset and begin a helper routine. This is an example where the segmented target and direct linear file offset agree.

The only raw byte occurrence found for `DA 00 10 41` is at file offset 0x151EA. If decoded in isolation it resembles CALLS 00:4110, but the current Ghidra listing marks these four bytes as `.byte`, not a function/instruction, and shows no code reference to 0x4110. Under direct linear mapping, file offset 0x4110 contains `FF` bytes. So this is not a confirmed executed call site; the raw pattern alone must not be interpreted as one. If later control-flow evidence proves it is executed, then the direct-map assumption or chip/bank mapping would need independent validation.

For 0x30C0–0x4F3F inclusive there are 244 aligned 32-byte blocks; 64 are all `FF` (2,048 bytes total). The blank blocks repeat in a regular 0x100-byte pattern, with phase changing at 0x4000. Their exact contents recur in the three live reads and in the matching own_0.bin hash. The user's confirmation that this original ECU/EPROM operated normally corroborates that these are stable bytes in a working image; it does not establish what each blank span does or prove that the CPU fetches any one of them.

## Independent bit-address check

At code address 0x1C2B4, raw bytes `2E 06` decode per the Infineon C166 instruction-set opcode table (printed p. 24) as `BCLR bitoff.2`. The addressing table (printed p. 133) maps bitoff 0x00–0x7F to `0xFD00 + 2 * bitoff`; therefore bitoff 0x06, bit 2 is `0xFD0C.2`. The C167 user manual (printed p. 3-5) confirms that the upper 256 bytes of internal RAM, including 0xFD00–0xFDFF, are bit-addressable.

The same C167 manual lists MDH at physical address 0xFE0C with short register address 0x06 (printed p. 22-8, Table 22-3). That is a separate `reg` mapping: the C166 instruction-set manual distinguishes `reg` from `bitoff`. A Perl decoder rendering this `BCLR bitoff.2` as `MDH.2` is wrong for this encoding. Ghidra's `0xFD0C.2` matches Infineon's bitoff rule.

## Source documents

- [Infineon C167CR/C167SR Data Sheet, V3.3, Feb. 2005](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf) — printed pp. 6, 14, 27–28: derivative ROM sizes, EA behavior, memory organization/external memory.
- [Infineon C167CR/SR derivatives manual record](https://www.infineon.com/gated/c167cr-um-v3.2-2003-05-pdf_90b80cf5-7bd3-4e7f-b126-0ac9dfd36945) — official Infineon download record for the V3.2 manual. The accessible earlier [Infineon User's Manual V3.1 copy hosted by Keil](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf) is the source for printed pp. 1-1, 3-2–3-3, 3-5, 4-19–4-20, 5-5, 9-9–9-10, 19-7, 19-16–19-17, and 21-16.
- [Official Infineon C166 instruction-set manual record](https://www.infineon.com/gated/c166-ism-v2.0-2001-03_7001a149-68a4-4ff4-8cd6-4982810f53b8) — V2.0, Mar. 2001. The accessible [Infineon-authored manual copy hosted by ManualLib](https://www.manuallib.com/download/2023-10-26/C166%20Instruction%20Set%20Manual.pdf) provides CALLS semantics/format at printed p. 62, BCLR opcode at p. 24, and bitoff/bitaddr rules at pp. 132–133.

These CPU documents establish architecture and instruction semantics. They do not establish the SIMOS ECU schematic, exact reset straps, external ROM wiring, or the final physical mapping of every CPU address to an EPROM file offset.