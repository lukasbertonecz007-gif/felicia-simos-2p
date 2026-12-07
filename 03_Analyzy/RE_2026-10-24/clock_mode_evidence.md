# C167SR clock mode from 8 MHz crystal marking

Date: 2026-10-24. Scope: read-only review of Infineon C167CR/SR primary documentation and existing EPROM/Ghidra artifacts. No PCB, reset pins, ECU, oscilloscope, programmer, COM port, or live diagnostic session was touched.

## Result

An `8.0000` crystal marking alone does not determine CPU frequency. If it is the active 8.000 MHz crystal on `XTAL1`/`XTAL2`, the C167SR clock mode is selected by reset-latched `P0.15–P0.13` (`P0H.7–5`, `CLKCFG`). The documented no-pulldown default `111` would give the arithmetic result `fCPU = 4 × fOSC = 32 MHz`; however, the confirmed exact part is `SAK-C167SR-LM`, rated for a maximum operating frequency of 25 MHz in Infineon’s product table. Thus 32 MHz is above the specified speed grade for this ECU and must not be treated as its valid/default operating frequency. The board’s reset strap levels have not been observed.

The mode is captured in read-only `RP0H` (`F108H/84H`) from the Port 0 reset-pin levels. The manual says software cannot change `RP0H`, though it can read it to inspect the latched configuration. The existing decoded OK4326 Ghidra listing contains no instruction reference to `F108H`; that is a search result over the currently decoded listing, not proof that no un-decoded code reads it. The EPROM cannot reveal the electrical reset-pin levels by itself.

## Conditional CPU frequencies for nominal fOSC = 8.000 MHz

Infineon defines `fOSC` as the oscillator/input clock and `fCPU` as the internal clock after direct-drive, prescaler, or PLL selection. Applying the C167CR/C167SR clock table to a nominal 8 MHz input gives:

| `P0.15–P0.13` / `CLKCFG` | Mode from Infineon table | Arithmetic `fCPU` if `fOSC = 8 MHz` | Input range and confirmed LM speed-grade note |
|---|---|---:|---|
| `111` | PLL ×4; documented no-pulldown default | 32 MHz | Input is within 2.5–8.25 MHz, but 32 MHz exceeds the `SAK-C167SR-LM` 25 MHz maximum; not specified for this part |
| `110` | PLL ×3 | 24 MHz | Input within 3.33–11 MHz; output is within LM 25 MHz maximum |
| `101` | PLL ×2 | 16 MHz | Input within 5–16.5 MHz; output is within LM 25 MHz maximum |
| `100` | PLL ×5 | 40 MHz arithmetic result | 8 MHz is outside the listed 2–6.6 MHz input range; output exceeds LM 25 MHz and family 33 MHz; not specified |
| `011` | Direct drive ×1 | 8 MHz | Input within 1–33 MHz; output is within LM 25 MHz maximum, subject to clock duty-cycle limit |
| `010` | PLL ×1.5 | 12 MHz | Input within 6.66–22 MHz; output is within LM 25 MHz maximum |
| `001` | Prescaler ÷2 | 4 MHz | Input within the listed 2–66 MHz range; output is within LM 25 MHz maximum |
| `000` | PLL ×2.5 | 20 MHz | Input within 4–13.2 MHz; output is within LM 25 MHz maximum |

These are nominal arithmetic results conditioned on an active 8 MHz input; the input-range notes come from the family clock table, while the confirmed LM maximum is a separate product speed-grade constraint. Crystal tolerance, actual XTAL circuitry, reset straps, and any oscillator-watchdog fallback can affect the running clock. The manual specifies an oscillator watchdog fallback to the PLL base-frequency range if the input clock fails; there is no evidence here that this happened in the car.

`P0H.7–5` are the clock-mode pins (`P0.15–P0.13`). They must not be confused with `P0L.7–6` (`P0.7–P0.6`), which select external bus width/address multiplexing when external start is selected, or with `EA`, which selects internal/external start. The marking on a crystal also does not prove it is connected to the oscillator: Infineon identifies `XTAL1` as oscillator/input-clock input and `XTAL2` as oscillator-amplifier output; an external clock source instead drives `XTAL1` with `XTAL2` left open.

## Reset latch, RP0H, and SYSCON

The Infineon user manual states that the clock mode is latched at reset from `P0H.7–5` into `RP0H.CLKCFG`; `RP0H` is read-only and exists so software can check the selected mode. Thus a running diagnostic program could report those bits if it reads `RP0H` after reset, but the current EPROM export has no decoded read of `F108H`, and no live program source or diagnostic output was supplied in this pass.

`SYSCON` is a different register (`FF12H/89H`). It includes `CLKEN` in bit 7 of the low byte, which enables the `CLKOUT` pin on `P3.15`; `CLKOUT` then reflects `fCPU`. It does not contain the `CLKCFG` clock-source selection. The startup writes are raw `1A 89 E2 FF` at `0x017AAA` and `0A 89 FF 04` at `0x017AAE`, both addressing `SYSCON` via bit offset `0x89`. The Infineon C166 instruction-set manual specifies different immediate-byte orders: `BFLDH` is `1A QQ ## @@` (data then mask; p. 52), while `BFLDL` is `0A QQ @@ ##` (mask then data; p. 53). Therefore the second instruction has mask `0xFF` and data `0x04`, and forces the low byte of `SYSCON` to `0x04`; `CLKEN` bit 7 is clear. The existing Ghidra listing displays the BFLDL operands in the opposite order, so its decoded operand labels are not used for this instruction. These startup writes do not enable CLKOUT. The code listing does not show another decoded `CLKEN` update.

## What this EPROM says about the ASC0 divider

The read-only OK4326 Ghidra export confirms a startup call chain through `0x01:7D48`: at file offset `0x17D58` the instruction is `CALLS 01:7FC8`. The target at `0x17FC8` decodes as:

```text
17FC8  E6 5A 33 00   MOV S0BG, #0x0033
17FCC  E6 D8 01 00   MOV S0CON, #0x0001
```

`S0BG=0x0033` is a serial baud-rate reload value, not an `fCPU` setting. In the initial `S0CON=0x0001`, the mode field is asynchronous 8-bit (`S0M=001`), `S0BRS=0`, and the baud generator run bit `S0R` is still clear. A separate ASC0 setup candidate at `0x01D086` writes `S0CON=0x80F1` (asynchronous 8-bit, `S0BRS=0`, receiver/run enabled). At `0x01D192`, firmware writes `S0BG` from runtime variable `F804` and changes `S0BRS` according to a `PSW` bit. Another code path writes `F804` from a lookup at `0x00A4B6`. Therefore the startup `0x0033` is not proof of the steady-state baud or that this ASC0 path is the K-Line measurement path.

Infineon gives the asynchronous ASC0 divider as

```text
B = fCPU / (16 × (2 + S0BRS) × (S0BRL + 1))
```

For the verified startup `S0BG=0x0033` (`S0BRL=51`) and `S0BRS=0`, the denominator is `1664`. Conditional rates are:

| `fCPU` | ASC0 rate if `S0BG=0x33`, `S0BRS=0` |
|---:|---:|
| 4 MHz | 2,403.85 baud |
| 8 MHz | 4,807.69 baud |
| 12 MHz | 7,211.54 baud |
| 16 MHz | 9,615.38 baud |
| 20 MHz | 12,019.23 baud |
| 24 MHz | 14,423.08 baud |
| 32 MHz | 19,230.77 baud |

The 32 MHz row is an arithmetic baud result only and exceeds the confirmed `SAK-C167SR-LM` 25 MHz operating-frequency maximum. If one assumes a target of 10,400 baud with that same reload, the required `fCPU` would be 17.3056 MHz for `S0BRS=0`, or 25.9584 MHz for `S0BRS=1`; neither is an exact output of the listed clock modes with an 8 MHz input, and 25.9584 MHz would also exceed the confirmed LM speed grade. This comparison is conditional only: the expected baud, the live `S0BRS`, runtime reload `F804`, crystal connection, and reset straps are not established by this EPROM-only pass. In particular, the 9,615 baud result at 16 MHz is close to 9,600 baud, but cannot be used to claim the board is strapped for 16 MHz.

## Firmware evidence and limits

- Validated startup target: `0x17D58` calls `0x17FC8`; the Ghidra read-only listing decodes the `S0BG=0x0033` and `S0CON=0x0001` writes.
- Later driver candidate: `0x01D086` sets `S0CON=0x80F1`; `0x01D192` loads `S0BG` from `F804` and conditionally changes `S0BRS`.
- `SYSCON` startup writes are raw `1A 89 E2 FF` (`BFLDH`) and `0A 89 FF 04` (`BFLDL`): the latter uses mask `0xFF`, data `0x04`, forcing the low byte to `0x04` and leaving `CLKEN` bit 7 clear. The Ghidra BFLDL operand order is wrong here; `SYSCON` is not the clock-mode latch.
- No decoded code reference to the read-only latch `RP0H` at `0xF108` was found in the existing OK4326 export. Undecoded regions remain, so this is not a whole-ROM proof that software never reads it.
- The direct `S0BG=0x0033` bytes occur at `0x17FC8` in own_0, OK4326, and AC4329. The separate `0x01D192` assignment means runtime serial rate remains conditional.

## Conclusion

To know the actual `fCPU`, the reset-latched `RP0H.CLKCFG` bits (or the electrical state of `P0.15–P0.13` at reset) must be observed; the 8 MHz marking alone and the EPROM’s baud-divider constants are insufficient. The default `111` arithmetic result of 32 MHz exceeds the confirmed `SAK-C167SR-LM` 25 MHz rating (Infineon lists the `SAK-C167SR-L33M` variant at 33 MHz), so it is not a supported frequency assumption for this exact ECU. This report does not perform that observation and does not assert an engine/diagnostic clock rate.

## Sources

- [Infineon C167CR/C167SR Data Sheet V3.3](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf?fileId=db3a304412b407950112b4361fac649a), Table 1 on printed p. 6 (PDF p. 7) lists `SAK-C167SR-LM` at 25 MHz and `SAK-C167SR-L33M` at 33 MHz; see also printed pp. 66–68 for oscillator/CPU distinction and clock table, and pp. 7–8/15–16 for oscillator pins.
- [Infineon C167CR Derivatives User’s Manual V3.1](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf), especially §§6.1–6.2 (printed pp. 6-2–6-7), §4.5 (SYSCON/CLKEN), and §9.5 (RP0H and reset clock straps, printed pp. 9-26–9-27). The PDF is Infineon-authored and hosted by Keil; an [official Infineon V3.2 manual record](https://www.infineon.com/gated/c167cr-um-v3.2-2003-05-pdf_90b80cf5-7bd3-4e7f-b126-0ac9dfd36945) is also listed in the existing `architecture_sources.md`.
- The serial-divider equation and S0CON fields are in the same manual, §11.4, printed pp. 11-10–11-13.
- BFLDH/BFLDL raw operand formats and mask operation: [Infineon C166 Family Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf), BFLDH p. 52 and BFLDL p. 53. BFLDH encodes data then mask (`1A QQ ## @@`); BFLDL encodes mask then data (`0A QQ @@ ##`). The local rendered BFLDL p. 53 is `03_Analyzy/RE_2026-10-24/BFLDL_manual_p53.png`.
- Local firmware evidence: `03_Analyzy/RE_2026-10-24/kwp_probe/candidate_listing.tsv`, `decompiled_candidates_UNVERIFIED.c.txt`, and `status.txt`; startup path reference `03_Analyzy/RE_2026-10-23/offline_next/code_mapping.md`.