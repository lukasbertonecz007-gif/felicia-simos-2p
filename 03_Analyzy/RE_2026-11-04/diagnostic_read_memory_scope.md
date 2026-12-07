# Diagnostic read-memory scope near the F4 group dispatcher

Date: 2026-11-04. Offline, read-only code inspection of the existing AC4329/C166 listings and ROM images. No ECU, K-line, COM port, diagnostic application, or hardware was accessed. No firmware bytes or existing report were modified.

## Result

The inspected stock diagnostic code contains a statically decoded builder for fixed F4 telemetry groups. It does **not** show a generic RAM/SFR read-by-address operation in the inspected dispatcher. The F4 path consumes a one-byte group selector and copies fixed, compile-time-selected operands into a response buffer. I found no address field forwarded into a memory-copy/read routine and no direct operand reference to SFR address `0xF108` (`RP0H`) in this diagnostic path.

This is evidence about the inspected dispatcher and its selected response builders, not a proof that every code path in the full firmware lacks an undocumented memory-read command. The static evidence does not establish live protocol reachability, nor does it test any command against a vehicle.

## F4 group selector and fixed response fields

In `03_Analyzy/RE_2026-11-03/ghidra_full_value_chain/targeted_listing.tsv` and the expanded copy `03_Analyzy/RE_2026-11-04/ghidra_extended_groups/targeted_listing.tsv`:

- At `019824`, firmware reads a byte from `[R0+0x12]` and dispatches the `0x28`/`0x29` case to `019848`.
- At `019848`, it sets `E677 = 0x07` and `E679 = 0xF4`.
- At `019856`, it reads the group selector from `[R0+0x04]` into `RL3`.
- The comparisons at `01985A–019904` explicitly route group IDs `0x01–0x15` and `0x61–0x63` to dedicated payload blocks. An unknown ID goes to the fallback at `019DFC`.
- The payload blocks load fixed RAM/SFR operands or fixed derived values into `E67A–E67D`; e.g. group 005 at `019C74` copies `E24E`, `E252`, `E253`, and `E254`. Extended group examples are visible at `01990C` (`E24E`, `E253`, `E2AE` plus a helper result), `019930` (fixed `F7AC/F7A4` values and flags), and `019974` (`E056/E054/E05A/E058`).
- Common continuation `019E00` sets internal state bytes `E40B = 0x07`, `E40A = 0x28`, then transfers control to `01A676`. That continuation advances `E650`, records the next count in `E678`, appends marker byte `0x03` at the payload-length offset, restores the caller registers, and returns. This is the statically visible buffer/response preparation path; no live serial transmission was observed.

The special group-000 builder at `0194A6` sets `E677 = 0x0D`, `E679 = 0xF4`, fills `E67A–E683` from fixed RAM operands/transforms, and selects the internal `0x90` state. The existing [diagnostic value-chain report](../RE_2026-11-03/diagnostic_value_chain.md) documents the field mapping.

These selectors are group identifiers, not a memory-address allowlist. The payload builder never treats `[R0+0x04]` as a pointer. Its numeric value selects a branch with fixed source operands.

## Shared helpers and other command states

`01A6F2` is a generic copy helper: it copies `R14` bytes from `[R12]` to `[R13]`. A navigation scan of the AC4329 linear listing found 55 call sites with an immediate `MOV R12,#...` within the previous eight instructions, including `0x006C`, `0x0078`, `0x007F`, `0x8014`, and `0x8242–0x84D9`. Proximity alone does not establish the value at a call: intervening branches, writes, calls or temporary segmentation must also be tracked. This scan is therefore **not** a whole-program proof that every helper source is constant or that no request-derived pointer can ever occur. The conclusion here rests on the individually inspected fixed F4 builders. Under the documented normal startup context, `DPP0=4` and `DPP2=6` permit conditional mapping of fixed logical offsets; the existing [DPP context audit](dpp_context_audit.md) also records alternate-context evidence. Neither a whole-program invariant nor physical bus mapping is inferred from an uninjected Ghidra context.

The separate `E40A == 0x10` branch at `0192E2` parses an index through helpers `01A72C` and `01A70A`, applies range checks, rejects indices above `0x0A`, then dispatches through a fixed table at `0x84E8`. Its selected handlers manipulate a fixed state/bit field; the branch does not copy data from an address supplied by the request into the F4 response buffer. Its application-level meaning is not assigned here, and the Ghidra DPP context remains unknown.

The `0x28`/`0x29` command-state path at `019540` also uses a fixed selector: it reads `E652`, compares against a finite list of IDs, and copies fixed message/data blocks from addresses such as `0x84D9`, `0x84A8`, and `0x848A` into `E677` using `01A6F2`. No user-supplied address reaches that copy path. Their physical mapping remains DPP-dependent.

## RP0H / F108 and limits

The targeted group listings contain no operand referencing `0xF108`. A text search of the existing linear disassembly only returns addresses `0000F108`/`0001F108` decoded over `FF FF` as `BSET R15.15`; those are linear-disassembly locations, not decoded memory operands to RP0H. This supports “not exposed by the inspected fixed F4 groups,” not “no possible read path exists anywhere.”

To make RP0H visible through this stock F4 mechanism, firmware would need a new group field that explicitly samples it or another separately identified route. The inspected group paths do not provide such a field. A separate existing, general-purpose diagnostic RAM/SFR read service remains **unproven** because this pass did not fully decompile every protocol state and indirect callback in the ROM. No newer KWP service names are assigned to raw state values such as `0x10`, `0x28`, or `0x29`.

## Evidence files

- F4 builder and group handler listing: `RE_2026-11-03/ghidra_full_value_chain/targeted_listing.tsv`.
- Extended group payload listing and status: `RE_2026-11-04/ghidra_extended_groups/targeted_listing.tsv`, `status.txt`.
- Raw linear listing for command/state branches and `01A6F2`: `RE_2026-10-22/disassembly/AC4329.disassembly.txt`.
- Conditional normal startup DPP mapping and alternate-state caveat: `dpp_context_audit.md`.
- The existing diagnostic value-chain report records AC4329/own 4326/OK4326 instruction-slice equality for the measurement builders; this note does not claim live execution or wire-level reachability.
