# Diagnostic units: RAM-to-measuring-block cross-check

> Update 2026-11-04: the actual F4 diagnostic group builders have now been located. The historical blanket statement below does not describe all current findings. See [the new diagnostic chain](../../RE_2026-11-03/diagnostic_value_chain.md) and [the combined result](../../RE_2026-11-03/VYSLEDEK_ROZBORU.md).

Date: 2026-10-23. Scope: read-only comparison of local Simos 2P service-manual text, existing Ghidra exports, and raw-byte occurrences in the available 128 KiB images. No ECU, programmer, live diagnostic session, or original file was operated or changed.

## Finding

No supported physical unit can yet be assigned to map `0x11EAC` or to `E0E6`, `E0EA`, `E0F0`, `E0EE`, or `E002`. The manual identifies physical units for V.A.G. measuring-block fields, but the inspected binary evidence does not connect those fields to these RAM addresses or to a KWP response formula. Keep the map as `u16LE / unknown raw counts`; do not label it injection time, pressure, voltage, or fuel quantity.

## What the vehicle manual establishes

`02_Stazene_podklady/MPI_Simos_2P_extracted.txt`, printed pages `01-20` and `01-21`, describes V.A.G. 1552 function `08` (“Načtení bloku naměřených hodnot”) and decimal display groups for the Felicia engine controller. Its group 000 table includes engine speed, injection duration (`1.02–3.06 ms`), throttle angle, lambda state/adaptation, lambda-probe voltage (`0–1 V` in the extracted table), absolute intake-manifold pressure (`0.030–0.055 MPa`), coolant temperature (`80–115 °C`), battery voltage (`12.8–14.4 V`), and intake-air temperature (`15–60 °C`). The group 004 table explicitly labels injection duration as `1.02–3.06 ms`; group 011 also lists injection duration in ms. The PDF text extraction damages some table layout, so the group/field labels and ranges are safer evidence than trying to infer a binary field order from the flattened text.

These are units of diagnostic display fields. The manual does not name firmware addresses `E0E6`, `E0EA`, `E0F0`, `E0EE`, or `E002`, and it does not provide the ROM map's raw-count conversion.

## What the existing firmware analysis establishes

The read-only Ghidra export `ghidra_consumers_v2` is for `OK4326` (`run.json` SHA-256 `c852f0d413a6c8b5bdb2dda33b7c1fd7010ce78a486fbec67e8ca70bec179fa7`). Its decompiler output shows a calculation chain, not a diagnostic-unit definition:

- At `0x004110`, `E0EE` receives the result of the bilinear lookup `FUN_01C42C(0x1EAC)`. The caller then passes `E0EE` and `2*u8(E291)` to `FUN_01C106`; the independently checked helper arithmetic is `E0F0 = min(65535, floor(E0EE * (2*u8(E291)) / 256))`. This is scalar multiply/shift with saturation, not another interpolation. The result is in `scalar_helper_checks.json` (`01:C106`, 10,121 cases); it validates raw arithmetic under the cited C166 ISA model, not physical units. Existing map evidence identifies the 16×16 `u16LE` image table at file offset `0x11EAC`; DPP context remains unknown, so that does not by itself prove the exact runtime pointer mapping.
- At `0x004354`, the program computes `E0E6` from a lookup around `0x1E9C` and control variables. At `0x004442`, it recomputes `E0E6` using `E0F0` and other inputs, then copies `E0E6` into `E0EA` in both visible branches. This supports a control-path intermediate/copy relationship, not a unit.
- Functions at `0x00B7BC` and `0x00B996` also read `E0EE` as an input to arithmetic/interpolation. The inspected output does not show a measuring-group response serializer or a formula-byte selection associated with those reads.
- `E002` is read in several control routines; one branch compares it with `0x09C4` (2500 decimal). That threshold is consistent with an RPM-related quantity, but a threshold alone does not prove its unit or connect it to the manual's RPM display field.

The associated sources are `03_Analyzy/RE_2026-10-23/offline_next/ghidra_consumers_v2/decompiled_UNVERIFIED.c.txt`, `selected_listing.tsv`, and `scalar_helper_checks.json`. Treat decompiler text as a navigation aid; the C106 arithmetic check does not add a physical unit.

## Pointer-table and protocol check

I searched the raw bytes of `AM27C010@PLCC32(0).BIN`, `OKSkodn___S.4326`, and the named AC4329 image for the little-endian byte pairs corresponding to these addresses. Counts (`own_0 / OK4326 / AC4329`) were: `E0E6 73/78/78`, `E0EA 18/20/20`, `E0F0 6/7/7`, `E0EE 4/4/4`, and `E002 75/79/83`. Many hits are the operands of already identified C166 instructions. Other hits lie in bytes that the current Ghidra listings mark `.byte`; a raw pair or a linear-disassembler rendering there is not sufficient to call it a pointer-table entry. This pass found no validated table mapping RAM address → measuring group/cell → formula/unit. It is not proof that no such table exists: much of the ROM has not been semantically disassembled around a confirmed diagnostic request handler.

Open-source KW1281 implementations describe a common measuring-group exchange as request block `0x29`, response block `0xE7`, with up to four 3-byte cells (`formula/type`, `A`, `B`). See [muki01/VAG_KW1281](https://github.com/muki01/VAG_KW1281) and its [measurement-response implementation](https://github.com/mnaberez/vwradio/blob/main/kwp1281_tool/firmware/kwp1281.c). These are community reverse-engineering implementations, not an official Simos 2P specification; one project explicitly says Volkswagen did not publish the protocol details. They do not establish that the manual's ten-field decimal group 000 uses this same response path. They show what evidence is needed for any applicable normalized group (the ECU's formula byte and raw `A/B` values), but do not identify any of these RAM addresses. The SAE J2818 protocol record is [here](https://saemobilus.sae.org/standards/j2818_201905-keyword-protocol-1281); its detailed standard text was not accessible in this check and was not used to infer a unit.

## Evidence needed to assign a unit

A defensible assignment needs a confirmed path from the ECU's measuring-block request/response code to a cell, including the cell's formula/type byte and source value or conversion routine. Then the corresponding group/cell must match the local manual and its displayed range. Until that chain is found, keep all five RAM names symbolic and the map unit unknown. No live readings were used in this report.
