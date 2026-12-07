# Firmware comparison: OK4326 reference vs own AC4329

Date: 24. 10. 2026. Read-only byte comparison; no original BIN, ECU, or hardware was modified or operated.

## Compared images and method

| Image | Local source | Size | SHA-256 |
|---|---|---:|---|
| OK4326 reference | `02_Stazene_podklady/OKSkodn___S.4326` | 131,072 B | `C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7` |
| Own AC4329 | `01_Originalni_dumpy/AM27C010@PLCC32(1.3MPI 50kw)(klimatizace)(5WP4329 06)(047 906 030 N)(Benzin SIMONS2.3D.BIN` | 131,072 B | `5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056` |

I compared the two 128 KiB images byte by byte, then grouped adjacent changed offsets into contiguous runs. The exact old/new bytes for every run are in [ac_vs_standard_software.csv](ac_vs_standard_software.csv).

## Counts by range

| Offset range | Meaning used here | Changed bytes | Contiguous runs |
|---|---|---:|---:|
| `0x00000–0x0FFFF` | Outside the calibration CRC span, lower 64 KiB | 0 | 0 |
| `0x10000–0x125E9` | CRC-covered range, inclusive | 380 | 40 |
| `0x125EA–0x125EB` | Stored CRC/checkword | 2 | 1 |
| `0x125EC–0x1FFFF` | Rest of image after the checkword | 1 | 1 |
| **Whole image** |  | **383** | **42** |

Thus the entire lower half (`0x00000–0x0FFFF`) is byte-identical. The 512-byte main matrix `0x11EAC–0x120AB` is also byte-identical. The previously verified CRC covers only `0x10000–0x125E9`; the checkword changes from `CB A3` (`0xA3CB`, little-endian) in OK4326 to `06 60` (`0x6006`) in AC4329. The existing independent CRC analysis reports matching calculations for both images in [checksum_candidates.md](../checksum_candidates.md). The rest-of-image difference is one byte at `0x18006`: OK4326 `36`, AC4329 `39`.

The “CRC-covered range” is an address range established by the checksum routine, not proof that every changed byte in it is a map cell. Raw differences alone do not identify axes, units, map roles, or the intended calibration change.

The narrow claim “only the maps changed” is compatible with the identical lower 64 KiB and the absence of decoded instruction differences, but it is not proven: the 40 changed runs in the CRC-covered range have not all been assigned to identified tables. The byte at `0x18006` is identified by its ASCII context: `[0x18000:0x18007]` is `5WP4326` in OK4326 and `5WP4329` in AC4329. It changes the final character of the software identifier.

## All contiguous difference runs

| Range | Bytes | Region |
|---|---:|---|
| `0x10007` | 1 | CRC-covered |
| `0x10082` | 1 | CRC-covered |
| `0x100E7` | 1 | CRC-covered |
| `0x10131` | 1 | CRC-covered |
| `0x1020E` | 1 | CRC-covered |
| `0x10216–0x10217` | 2 | CRC-covered |
| `0x10296` | 1 | CRC-covered |
| `0x10298` | 1 | CRC-covered |
| `0x1029A` | 1 | CRC-covered |
| `0x1029C` | 1 | CRC-covered |
| `0x1029E` | 1 | CRC-covered |
| `0x102A0` | 1 | CRC-covered |
| `0x102A2` | 1 | CRC-covered |
| `0x102A4–0x102A6` | 3 | CRC-covered |
| `0x102A8` | 1 | CRC-covered |
| `0x102B2–0x102C3` | 18 | CRC-covered |
| `0x103CC` | 1 | CRC-covered |
| `0x103DD` | 1 | CRC-covered |
| `0x103DF` | 1 | CRC-covered |
| `0x103E6–0x103EB` | 6 | CRC-covered |
| `0x10404` | 1 | CRC-covered |
| `0x10406–0x10451` | 76 | CRC-covered |
| `0x1047C` | 1 | CRC-covered |
| `0x1047E–0x104C7` | 74 | CRC-covered |
| `0x104F4` | 1 | CRC-covered |
| `0x104F6–0x1053B` | 70 | CRC-covered |
| `0x1056C` | 1 | CRC-covered |
| `0x1056E–0x105B7` | 74 | CRC-covered |
| `0x10B90` | 1 | CRC-covered |
| `0x10D31–0x10D34` | 4 | CRC-covered |
| `0x10D38–0x10D3B` | 4 | CRC-covered |
| `0x10D40–0x10D43` | 4 | CRC-covered |
| `0x10D48–0x10D4A` | 3 | CRC-covered |
| `0x10D58` | 1 | CRC-covered |
| `0x10E66–0x10E67` | 2 | CRC-covered |
| `0x1151C–0x1151E` | 3 | CRC-covered |
| `0x11571–0x11577` | 7 | CRC-covered |
| `0x1157A–0x1157B` | 2 | CRC-covered |
| `0x12558–0x1255C` | 5 | CRC-covered |
| `0x1255E` | 1 | CRC-covered |
| `0x125EA–0x125EB` | 2 | Checkword |
| `0x18006` | 1 | Outside CRC/checkword |

## Instruction and hardware limits

The existing Ghidra `OK4326` and `AC4329` listings mark every changed-byte location as `.byte`; no changed byte overlaps an instruction decoded in those exports. That is evidence of no *currently decoded* instruction difference, not proof that every byte is non-executable under all indirect control flows. The one byte at `0x18006` is also listed as `.byte` in both exports and is part of the ASCII identifier described above.

Comparing OK4326 with own AC4329 is the relevant firmware baseline for this question. The separate own-standard-4326 (`01_Originalni_dumpy/AM27C010@PLCC32(0).BIN`, SHA-256 `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06`) vs AC4329 difference count (2,420 bytes) includes `FF` gaps in the own 4326 read and must not be interpreted as 2,420 AC feature changes. These BIN comparisons cannot establish whether the two physical PCBs are identical, nor whether the observed firmware differences are limited to maps.

