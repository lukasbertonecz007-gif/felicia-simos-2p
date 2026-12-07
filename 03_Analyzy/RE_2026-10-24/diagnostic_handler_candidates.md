# KWP1281 diagnostic-handler candidates (bounded offline pass)

Date: 2026-10-24. This was a bounded, read-only static pass over the existing `OK4326` Ghidra project and byte-identical code regions in the available images. No ECU, K-Line, diagnostic program, COM port, programmer, or GUI was operated. No original BIN was modified or imported. The only new code is the uniquely named probe script `04_Skripty/ghidra_re_2026/ProbeKwpHandlerCandidates2410.java`; its output is in `03_Analyzy/RE_2026-10-24/kwp_probe/`.

## Finding

There is a credible C167 ASC0 serial transport and receive-buffer path in the reference `OK4326` image. I did not find a confirmed path in that code to a KWP1281 measuring-block request `0x29`, response `0xE7`, or any group-000 field. The identified serial path stores received bytes in a small staging area and also contains a separate block/checksum routine. Its protocol role remains unproven; do not treat it as the measuring-value serializer.

The manual `02_Stazene_podklady/MPI_Simos_2P_extracted.txt` describes V.A.G. 1552 measuring groups and decimal group 000 fields, but contains no raw K-Line frame or map from a field to RAM. Therefore the 10 group-000 displayed fields and their units cannot yet be traced to `E0E6`, `E0EA`, `E0EE`, `E0F0`, or `E002`.

## Confirmed ASC0 references in the reference image

Infineon’s C167CR/C167SR datasheet identifies `S0RBUF` at `0xFEB2` and `S0TBUF` at `0xFEB0` ([official datasheet](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf)). Ghidra 12.1.2 on the existing read-only `OK4326` project decodes these references at the following offsets:

- `0x003FEA`: receive interrupt routine. At `0x3FF0` it reads `S0RBUF`. In one state it appends bytes to `E64F + E6AF`, capped at three bytes; other branches test `S0CON` status, compare received bytes with `E6B1` or `E64E`, and set status bits in `E6B2` / `FD50`.
- `0x0040B4`: error interrupt routine. It checks `S0CON` error flags and updates `E6B2`.
- `0x01D086`: writes `0x80F1` to `S0CON`, configures the `P3.10` transmit pin, then calls `0x01D104`.
- `0x01D0C0`: polling receive helper. It waits for the receive flag, clears status as needed, then returns `S0RBUF`.
- `0x01D0E2`: transmit loop. It writes bytes from a caller-provided buffer to `S0TBUF` and calls the receive helper between bytes.

These are code-level UART facts. The current project does not establish a caller path from a diagnostic measuring-group request to these functions.

## Separate block and checksum routine

The candidate routine at `0x01D104` initializes RAM buffers, then creates a short block at `F700`: length `3`, counter `1`, and a status/result byte returned by `0x01D192`. It computes an XOR with `0x01D304`, stores the result at the block end, and passes the buffer to the transmit loop. `0x01D192` reads bytes into `F600`, applies a timeout, calls the same XOR helper, and returns status values including `0xA0` and `0xB2`–`0xB5`.

`0x01D228` searches 8-byte records beginning at logical address `0x3800`; the code compares two record bytes, then reads a pointer, length, and expected checksum from the rest of a matched record and validates copied data. This looks like a command/record validation table, but its active physical mapping depends on DPP state. The earlier startup analysis indicates DPP0 is set to 4; **if DPP0 remains 4 at this use**, logical `0x3800` maps to file offset `0x13800`, which is all zero in own_0, OK4326, and AC4329. That would terminate the record scan immediately. DPP0 at the moment `0x01D228` runs is not proven, so the condition does not establish the table’s runtime contents.

The decoded block-building and checksum code contains no `0x29` measuring-group request or `0xE7` measurement response in the examined ranges. The `0x3800` records have not been tied to a `group, cell, formula, RAM source` tuple. No physical unit is assigned from this candidate path.

## Own-image FF hole

The own image `AM27C010@PLCC32(0).BIN` has SHA-256 `67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06`; bytes `0x3FE0–0x403F` are all `FF`. That removes the `0x003FEA` receive routine and the first part of the following shared ISR region under direct file-offset mapping. The `0x0040B4` error handler remains in the own image. In OK4326 and AC4329, `0x003FEA–0x0040D8` are byte-identical; the own image is not byte-identical there. This is a firmware-image difference, not proof of how the ROM is mapped on the vehicle.

## Protocol and unit boundary

Open-source KW1281 implementations describe the common normalized measuring-group path as tester request `0x29` and ECU response `0xE7`, with up to four cells of `type/formula, A, B`; see [muki01/VAG_KW1281](https://github.com/muki01/VAG_KW1281) and the [vwradio receive/parser implementation](https://github.com/mnaberez/vwradio/blob/main/kwp1281_tool/firmware/kwp1281.c). These are community reverse-engineering sources, not an official Simos 2P specification. The manual’s decimal group 000 has ten displayed fields; this pass did not establish that it uses the same normalized response path.

The local Simos 2P manual lists diagnostic field labels and ranges (including injection duration in ms, lambda-probe and battery voltage, and absolute intake pressure), but no serialized bytes or firmware variable names. No raw group-000 K-Line capture or source for the user’s diagnostic program is present in the workspace, so there is no defensible way in this pass to connect those units to the map or the listed RAM addresses.

## Evidence files

- Read-only Ghidra exports: `kwp_probe/candidate_listing.tsv`, `kwp_probe/decompiled_candidates_UNVERIFIED.c.txt`, and `kwp_probe/status.txt`.
- Unique script: `04_Skripty/ghidra_re_2026/ProbeKwpHandlerCandidates2410.java`.
- Original project processed: `03_Analyzy/RE_2026-10-22/ghidra_final/projects/OK4326.gpr`, with `-process OK4326.bin -readOnly -noanalysis`; no save was requested.
- Existing manual text: `02_Stazene_podklady/MPI_Simos_2P_extracted.txt`, printed pages `01-20` and `01-21`.

The specific command `0x29` → response `0xE7`, the group-000 wire payload, any pointer table for `E0E6/E0EA/E0EE/E0F0/E002`, and all engineering-unit assignments remain unconfirmed pending the user's diagnostic-program source or an already-saved K-Line trace.