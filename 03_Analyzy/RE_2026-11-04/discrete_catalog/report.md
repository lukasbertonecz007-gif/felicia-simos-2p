# Lookup helper callsite candidates

This is a callsite index for review, not a map definition. Every catalog row is marked HEURISTIC_CANDIDATE; it does not assign function semantics, units, dimensions, or axis meanings.

Byte-faithful listings pass exact byte/address validation: True.
Ghidra listing source: C:\Users\Lukasbertone\Desktop\Škoda felicia ECU DUMP\03_Analyzy\RE_2026-10-22\ghidra_final. Its status records DPP_context=UNKNOWN_NOT_INJECTED.

| Dump | Raw CALLS opcodes | Targeted rows | Ghidra confirms | Ghidra target rows |
|---|---:|---:|---:|---:|
| own_0 | 1529 | 117 | 58 | 58 |
| OK4326 | 1577 | 130 | 58 | 58 |
| AC4329 | 1577 | 130 | 58 | 58 |

| Helper target | Requested group | own_0 candidates | OK4326 candidates | AC4329 candidates | Ghidra confirmations own/OK/AC |
|---|---|---:|---:|---:|---|
| 0x01C4BA | discrete-first-axis-u8-candidate | 38 | 42 | 42 | 16/16/16 |
| 0x01C4E0 | discrete-second-axis-u8-candidate | 11 | 11 | 11 | 7/7/7 |
| 0x01C50A | discrete-first-axis-u16-candidate | 2 | 2 | 2 | 0/0/0 |
| 0x01C532 | discrete-1D-u8-candidate | 30 | 35 | 35 | 10/10/10 |
| 0x01C53E | discrete-1D-u16-candidate | 10 | 14 | 14 | 3/3/3 |
| 0x01C54A | discrete-2D-u8-candidate | 26 | 26 | 26 | 22/22/22 |

Across dumps: 130 unique offsets; 117 have the same raw CALLS target in all three; 0 Ghidra-only target rows.

Callsite presence: own_0+OK4326+AC4329: 117, OK4326+AC4329: 13.

Ghidra export verification: True for all three dumps, with {'own_0': 9, 'OK4326': 9, 'AC4329': 9} recorded probe counts.

The nearby E6 FC imm16 is associated only when it begins within 16 bytes before the call and the interval has no decoded control transfer, visible R12 destination write, or undecoded record. The DPP0=4 physical address column is conditional arithmetic only.

The cRw two-bit register-operand bug remains unpatched; indirect-register operand text may be wrong.

Linear listings may include bytes from tables as apparent instructions. Ghidra disagreement can reflect code/data classification or different instruction boundaries. Review CSV rows and Ghidra status before treating any site as code.
