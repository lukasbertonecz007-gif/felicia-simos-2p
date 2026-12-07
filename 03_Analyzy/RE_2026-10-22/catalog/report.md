# Lookup helper callsite candidates

This is a callsite index for review, not a map definition. Every catalog row is marked HEURISTIC_CANDIDATE; it does not assign function semantics, units, dimensions, or axis meanings.

Byte-faithful listings pass exact byte/address validation: True.
Ghidra listing source: C:\Users\Lukasbertone\Desktop\Škoda felicia ECU DUMP\03_Analyzy\RE_2026-10-22\ghidra_final. Its status records DPP_context=UNKNOWN_NOT_INJECTED.

| Dump | Raw CALLS opcodes | Targeted rows | Ghidra confirms | Ghidra target rows |
|---|---:|---:|---:|---:|
| own_0 | 1529 | 268 | 38 | 38 |
| OK4326 | 1577 | 286 | 49 | 49 |
| AC4329 | 1577 | 286 | 49 | 49 |

| Helper target | Requested group | own_0 candidates | OK4326 candidates | AC4329 candidates | Ghidra confirmations own/OK/AC |
|---|---|---:|---:|---:|---|
| 0x01C264 | axis-candidate | 62 | 66 | 66 | 6/7/7 |
| 0x01C2B4 | axis-candidate | 30 | 33 | 33 | 9/12/12 |
| 0x01C302 | axis-candidate | 9 | 9 | 9 | 0/0/0 |
| 0x01C354 | axis-candidate | 29 | 33 | 33 | 5/8/8 |
| 0x01C3A8 | u8-1D-candidate | 63 | 66 | 66 | 8/9/9 |
| 0x01C3C4 | u16-1D-candidate | 27 | 27 | 27 | 4/4/4 |
| 0x01C3DE | u8-2D-candidate | 40 | 44 | 44 | 5/8/8 |
| 0x01C42C | u16-2D-candidate | 8 | 8 | 8 | 1/1/1 |

Across dumps: 286 unique offsets; 268 have the same raw CALLS target in all three; 0 Ghidra-only target rows.

Callsite presence: OK4326+AC4329: 18, own_0+OK4326+AC4329: 268.

Ghidra export verification: True for all three dumps, with {'own_0': 9, 'OK4326': 9, 'AC4329': 9} recorded probe counts.

The nearby E6 FC imm16 is associated only when it begins within 16 bytes before the call and the interval has no decoded control transfer, visible R12 destination write, or undecoded record. The DPP0=4 physical address column is conditional arithmetic only.

The cRw two-bit register-operand bug remains unpatched; indirect-register operand text may be wrong.

Linear listings may include bytes from tables as apparent instructions. Ghidra disagreement can reflect code/data classification or different instruction boundaries. Review CSV rows and Ghidra status before treating any site as code.
