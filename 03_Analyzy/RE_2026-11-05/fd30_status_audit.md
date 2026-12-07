# FD30.0: status bit consumers and copy checks

5. 11. 2026. Separate read-only audit; no main report, BIN, ECU or hardware changes.

## Confirmed bit-0 path and downstream routine

| Address | Operation | Effect |
|---|---|---|
| `00:96F4` | `BSET FD30.0` | Timer-bank callback sets the bit when F6E8 expires. |
| `00:971A` | `JB FD30.0,9748` | If set, skips the RPM-curve reload path. |
| `00:9746` | `BCLR FD30.0` | Clears it on the reset branch from `9712/9716`. |
| `00:7342` | `BCLR FD30.0` | Reset routine `00:722A` clears it. |

`00:9748–981E` then compares `E002` with `0x09C4`. In the `E002≤0x09C4` branch it clears state bit `0x17.10`, writes event IDs `3` and `4` to ring `F83F`, conditionally sets `0x17.10` from `E010&3==3`, then writes IDs `5` and `6` and returns. No further `FD30.0` read or word-valued `FD30` operand occurs in this routine. Bit 0’s observed role here is a timed state latch that gates the reload branch; its physical meaning is unresolved. The countdown itself is documented in [software_timers.md](../RE_2026-11-04/software_timers.md).

## Other bits in the FD30 RAM word

The same 16-bit RAM word has other direct bit users, separate from bit 0:

- `00:99B6/99BA` set/clear bit 4 from a comparison result; `99D0/99D4` set/clear bit 3 from another comparison. `99D6/99DA` require both bits to be set before changing `E0E2`; that logic does not test bit 0.
- `00:722A` uses `BMOVN FD30.5,FD16.3`; `00:7286` clears `FD30.6`.

No direct whole-word load/store of RAM address `FD30` was found in the raw OK4326 listing. The full-word `MOV PW0,...` instructions at `00:C8F0`, `C918`, `C934`, and `C94C` target the PWM SFR at `FE30`; those are distinct from the RAM bit page `FD30.0`. The old Perl alias `PW0.0` on low bit offset `0x18` is corrected to RAM `FD30.0` by the project's bit-address erratum.

## Status-copy and data false positives

- The four explicit source-address lists in [ac_copy_lists.json](../RE_2026-11-04/ac_copy_lists.json) contain no `0xFD30` entry. They do include `0xFD2E/0xFD2F`; the adjacent bytes in their packed record block are not a source-address entry for `FD30`.
- [diagnostic_bindings.json](../RE_2026-11-03/diagnostic_bindings.json) has no `FD30` binding.
- Raw linear disassembly prints `BCLR PW0.0` at `0x10804` and `BAND ...,PW0.0` at `0x11D98`, but the Ghidra listing marks these locations `.byte`. The latter bytes `6A 18 2F 0D` are the little-endian u16 lookup values `0x186A` and `0x0D2F`; `C3C4` reads that table using logical pointers `0x1D98` and `0x1D88` at `0x7C84/0x7CA0`. Thus the apparent bit instruction at `0x11D98` is data, not an established status read. The `0x10804` occurrence is likewise not decoded as executable code in the existing listing.

These checks rule out a direct whole-word or listed-diagnostic copy in the inspected code and copy tables. They do not rule out a runtime-computed pointer or an external generic memory-read request. No physical signal, timer compare output, or actuator has been assigned to `FD30.0`.

## Evidence

- [Raw OK4326 disassembly](../RE_2026-10-22/disassembly/OK4326.disassembly.txt), `96F4–981E`, `722A–7342`, and `99B0–99DA`.
- [Cílený Ghidra výpis](../RE_2026-11-04/fuel_factor_probe/targeted_listing.tsv), which confirms the executed low-bit operands at `FD30.0`, `.3`, `.4`, `.5`, and `.6` in its seeded ranges.
- [Bit-address erratum](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md).
