# E002: capture period to RPM-scale value

Date: 3 November 2026. Static, read-only analysis of the own 5WP4326, OK4326, and AC4329 ROM images. No programmer, ECU, live diagnostics, sensor, or vehicle operation was used. Raw source bytes and C166/C167 primary documentation are the basis; existing disassembly text is only a navigation aid where its operand labels are known to be wrong.

## Result

**Update, 4 November:** the capture setup's static startup entry is now established: `17D7E -> 1705E -> TRAP#0x60 -> vector0180 -> 0C4A -> return17060`. The six-state capture path and steady D timestamps were decoded in a new probe. See [capture_state_chain.md](../RE_2026-11-04/capture_state_chain.md). This resolves the earlier narrow search for a direct entry at 17060; it does not constitute a live clock or sensor observation.

The firmware writes a quotient to `E002`, then makes `E24E = min(255, E002 >> 5)`. A separate diagnostic serializer sends `E24E` into measuring-block field 10; the Felicia Simos 2P manual labels field 10 as engine speed (`1/min`) and field 9 as injection duration. This now identifies `E002` as the firmware's intended RPM-scale value, rather than relying only on the plausibility of the ROM axes. The diagnostic serializer is visible at `0x01951E–0x01952C` in `RE_2026-11-03/ghidra_full_value_chain/targeted_listing.tsv`; the field names and display units are on `RE_2026-11-03/manual_pages/groups-26.png` (manual page 01-20, group 000).

The constant in the reciprocal is exactly `0x007270E0 = 7,500,000`. If the denominator is an unscaled interval of T1 timer ticks and there are `N` capture intervals per crankshaft revolution, the physical relation is:

```text
fT1 = fCPU / 64                         (T1I = 3, timer mode)
RPM = 60 × fT1 / (N × ΔT1)
    = 60 × fCPU / (64 × N × ΔT1)
E002 ≈ 7,500,000 / ΔT1
```

Thus the firmware coefficient is dimensionally consistent with RPM when `fCPU / N = 8,000,000 Hz`. This is a constraint, not a measured clock mode or a tooth-count claim. With an active nominal 8 MHz crystal, possible CPU modes still depend on reset-latched straps; see `RE_2026-10-24/clock_mode_evidence.md`. If a separate 4 µs T1-tick finding is confirmed, it would conditionally imply `fCPU=16 MHz` and `N=2`; this report does not read `RP0H` or the electrical reset straps.

## E002 quotient and scaling code

The common writer bytes `0x16E72–0x16F29` are identical in all three images. The relevant raw C166 sequence in the own image is:

```text
16E7A  F2 F4 C0 F7       MOV R4,0xF7C0       ; period low word
16E7E  F2 F5 C2 F7       MOV R5,0xF7C2       ; period high word
16E82  B8 40             MOV [R0],R4
16E84  C4 50 02 00       MOV [R0+2],R5
16EAA  D4 40 02 00       MOV R4,[R0+2]
16EAE  2D 21             branch if high word is zero
16EB0  2B 54             PRIOR R5,R4         ; leading-zero count of high word
16EB2  E6 F9 10 00       MOV R9,#0x0010
16EB6  20 95             SUB R9,R5           ; s = 16 - PRIOR(high)
16EB8  A8 C0             MOV R12,[R0]
16EBA  D4 D0 02 00       MOV R13,[R0+2]
16EBE  F0 E9             MOV R14,R9
16EC0  DA 01 2E C2       CALLS 01:C22E        ; normalize 32-bit period to 16 bits
16EC4  88 40             push normalized divisor
16EC6  E6 FC E0 70       MOV R12,#0x70E0
16ECA  E6 FD 72 00       MOV R13,#0x0072      ; numerator R13:R12 = 0x007270E0
16ECE  F0 E9             MOV R14,R9
16ED0  DA 01 4C C2       CALLS 01:C24C        ; right-shift numerator by s
16ED4  F0 C4             MOV R12,R4
16ED6  F0 D5             MOV R13,R5
16ED8  98 E0             MOV R14,[R0+]       ; normalized period divisor
16EDA  DA 01 48 C1       CALLS 01:C148        ; unsigned 32/16 division
16EDE  F6 F4 02 E0       MOV 0xE002,R4
...
16EF2  E6 FC E0 70       ; high-word-zero path: divide unshifted 0x007270E0
16EF6  E6 FD 72 00
16EFA  A8 E0             MOV R14,[R0]
16EFC  DA 01 48 C1       CALLS 01:C148
16F00  F6 F4 02 E0       MOV 0xE002,R4
16F10  F2 F4 02 E0       MOV R4,0xE002
16F14  46 F4 E0 1F       CMP R4,#0x1FE0
16F1A  F7 8F 4E E2       MOVB 0xE24E,ONES    ; saturation when > 0x1FE0
16F20  F2 F4 02 E0       MOV R4,0xE002
16F24  7C 54             SHR R4,#5
16F26  F7 F8 4E E2       MOVB 0xE24E,RL4
```

`C148` writes R12/R13 to MDL/MDH, runs `DIVLU R14`, and returns the unsigned quotient in R4. On divide/quotient overflow it executes `MOV R4,0xFF1E`; `0xFF1E` is the C166 `ONES` SFR, whose value is `0xFFFF`, so the sentinel is **`0xFFFF`**, not `0xFF1E`. `C22E` computes the low word of `(R13:R12) >> R14` and rejects a remaining high word; `C24C` forms the 32-bit right-shifted numerator. For nonzero F7C2, `PRIOR` supplies the leading-zero count of that high word and `s=16-PRIOR(high)` is its bit length. Both numerator and denominator are shifted by that same `s`; because these are integer shifts before `DIVLU`, this branch is a normalized integer approximation, not a full-precision rational division. No rounding-to-nearest operation occurs.

The direct formula is therefore:

```text
K = 0x007270E0 = 7,500,000
D = (F7C2 << 16) | F7C0
if F7C2 == 0:       E002 = floor(K / F7C0)
otherwise:          s = bit_length(F7C2)
                    E002 = floor((K >> s) / (D >> s))
```

`E24E` is the saturated 8-bit `E002 >> 5` transport value. The main map call passes E002 directly to the 16-bit axis at `0x1099A`; the separate 8-bit axis at `0x10652` receives E24E. Its raw knots are `[38,78,100,153]`, so multiplying those by 32 gives `[1216,2496,3200,4896]`, consistent with the full-resolution E002 axis `[448,768,1088,1408,1696,1920,2144,2240,2528,2880,3168,3488,4000,4448,5216,5856]`.

## Capture, timer, and period candidates

The raw vector table contains `0x007C: FA 00 00 02` and `0x0084: FA 00 58 3B`. Infineon's interrupt table identifies `0x007C` as CC15INT and `0x0084` as T1INT. The CC15 handler at `0x0200` dispatches through `[R0]`; its handler paths read the capture register `CC15=FE9E`, read the current T1 timer `FE52` to resolve a wrap race, combine the result with `F6BC`, and store 32-bit timestamps in `F7C4:F7C6`. The T1 overflow vector enters `0x3B58`, where raw `SUB F6BC,ONES` increments that high-word counter. This supports a timestamp-difference period path, while leaving runtime dispatch state unobserved.

The startup path calls `01:744E` from `0x17D48`. At `0x1746A`, raw `BFLDH 1A A8 43 4F` has **data `0x43`, mask `0x4F`** (BFLDH format), setting T1 run, timer mode, and `T1I=3`; the C167 manual gives `fT1=fCPU/2^(T1I+3)=fCPU/64`. This uses the corrected BFLD field order from `RE_2026-10-24/ERRATA_DEKODERU_A_TABULEK.md`.

A coherent setup block at `0x17060–0x1709E` contains `1A AC B0 F0` followed by `MOV CC15IC,#0x0073`. Under the manual's CCM3 layout, BFLDH data `B0`/mask `F0` sets `ACC15=1` (allocate CC15 to T1) and `CCMOD15=011` (capture both transitions); the interrupt control word also enables CC15. The bytes are identical across own/OK/AC. The later targeted probe establishes the function entry at **1705E**, which begins with TRAP#60 and returns into this setup. Startup directly calls that entry from 17D7E. Thus the prior lack of a direct call to the interior address17060 no longer leaves the static setup route open. The analysis still does not observe the sensor waveform, actual interrupt acceptance, or reset straps.

Three distinct code paths write the period workspace F7C0:F7C2:

| Raw location | Byte-derived operation | Bound |
|---|---|---|
| `0x000632` | `MULU R12,#0x002D` then MDL/MDH → F7C0/F7C2 | The branch has earlier capture/timestamp arithmetic and additions; `45` is a literal multiplier, not identified as degrees, teeth, or pulses/revolution. |
| `0x00078A` | 32-bit `F7C4:F7C6 - F7F8:F7FA` → F7C0:F7C2 | Direct timestamp difference in this path. |
| `0x000928` | 32-bit `F7F8:F7FA - F7F4:F7F6` → F7C0:F7C2 | Direct timestamp difference in this path. |

`F87C` is incremented modulo 4 and used to select the adjacent parameter bytes beginning at logical `0x8127` (physical `0x18127` with DPP2=6); those bytes begin `01 02 03 00 01 02 03 00`. `F87D` is a separate saturating event counter. These are state/index facts only: neither a four-slot selector nor the multiplier 45 proves a crankwheel tooth count or angular spacing. The specific runtime branch that last populated F7C0:F7C2 is not established by a static image, so the formula above is exact in the stored variable's raw units, while conversion of that variable to a raw T1 period remains branch-dependent.

The repair-manual excerpt for Felicia G28, page 28-5, describes supply and wiring checks for the speed sensor but does not state a trigger-wheel tooth count or edge count. No wheel geometry is assumed here.

## Physical scaling constraint, not a strap reading

For the unscaled timestamp-difference path, if `D` is the number of T1 ticks between relevant capture events and `N` is the effective number of those intervals per crankshaft revolution, then:

```text
RPM = 60 × (fCPU / 64) / (N × D)
E002 ≈ 7,500,000 / D
```

Equating the firmware coefficient to the physical formula gives `fCPU / N = 8 MHz`. This constrains a pair of quantities; it does not select a reset-latched clock mode or a sensor tooth count. If an independent 4 µs T1 tick is later confirmed, it conditionally gives `fCPU=16 MHz`; under the unscaled path that would imply `N=2`. Neither statement is presented as an electrical RP0H measurement. Any use of the `×45` producer branch must instead start from its actual pre-multiply raw value and its active dispatch condition.

The independent measuring-block evidence strengthens the intended unit: the Ghidra full-value-chain probe maps `E0E8 >> 8` to field 9 and E24E to field 10 at `0x01951E–0x01952C`; the Felicia manual page 01-20, group 000, labels field 9 injection duration and field 10 engine speed (760–820 1/min at idle). That confirms the firmware's intended RPM presentation but does not reveal the active clock strap or capture events/revolution. The diagnostic group's field 9/10 metadata is cross-checked in `RE_2026-11-03/ghidra_full_value_chain/targeted_listing.tsv` and `manual_pages/groups-26.png`.

## Image identity

These relevant code slices are byte-identical across own 5WP4326, OK4326, and AC4329. This verifies that the interpretation is not relying on an AC-only or OK-only implementation; it does not prove runtime reachability in each ECU.

| File range `[start,end)` | Bytes | SHA-256 (common to all three) |
|---|---:|---|
| `0x00200–0x00AA0` CC15 ISR/capture window | 2208 | `739e91c6df2d097c879bd16b9c19d24ddbd3697d8916daaaca02080f52f141d6` |
| `0x016E72–0x016F2A` E002 writer | 184 | `71dafdf449091b8a650827362886be949620f078180c8df302adb8048be33d7d` |
| `0x017060–0x01709F` CC15 setup candidate | 63 | `c25e40755fae165a6d95ee52a66465472e2370c3e90bb6aec8fedefabcda4386` |
| `0x017436–0x017474` T1 setup | 62 | `2d8c9d08b8b3998e452a58a7b879740b8f84bfdd51c69eb8d941ae4368e9a4d4` |
| `0x01C148–0x01C263` division/shift helpers | 283 | `def27144c254c0b161fc6fce42ff431639a1d2d8b4060f2f841af876de5e1d9e` |

Full image SHA-256 values: own 5WP4326 `67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06`; OK4326 `c852f0d413a6c8b5bdb2dda33b7c1fd7010ce78a486fbec67e8ca70bec179fa7`; AC4329 `5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056`.

## Remaining limits

- `E002` is identified as intended RPM by the diagnostic field mapping; its physical input scale is conditional on the active timer mode and selected capture/period branch.
- The active 8 MHz crystal connection and reset-latched `RP0H.CLKCFG` remain unobserved; see `RE_2026-10-24/clock_mode_evidence.md`.
- The setup has a verified static startup route through1705E; no runtime trace shows which capture branch last writes F7C0:F7C2. The acquisition and steady branches are now separated explicitly in the linked update.
- The `×45` literal is proven as an arithmetic factor only. No crankwheel tooth count, pulse interval, 45-degree meaning, or physical trigger pattern is inferred.
- Ghidra final leaves some relevant code areas `.byte`; raw slices and the primary manual formats are used here. No ECU behavior or calibration safety is asserted.

## References

- [Infineon C167CR/SR Derivatives User's Manual](https://community.infineon.com/gfawx74859/attachments/gfawx74859/LegacyMicrocontrollers/6434/1/2594108.pdf): CAPCOM capture and allocation (`CC15`/`ACC15`/`CCMOD15`), T1/T0 timer control and prescaler, T1INT vector `0x0084`.
- [Infineon C167CR/SR Data Sheet V3.3](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf): CAPCOM capture behavior and timer input clocks.
- [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf): `BFLDH`/`BFLDL` immediate field order and arithmetic instruction semantics. The local `ERRATA_DEKODERU_A_TABULEK.md` records the corrected BFLDL interpretation.
- Local Felicia reference: `02_Stazene_podklady/MPI_Simos_2P_extracted.txt`, repair section 28-5 (G28 electrical checks only; no trigger-wheel geometry).
- Local RPM serializer: `03_Analyzy/RE_2026-11-03/ghidra_full_value_chain/targeted_listing.tsv`; group 000 field descriptions: `03_Analyzy/RE_2026-11-03/manual_pages/groups-26.png`.
