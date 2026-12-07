# Numeric audit of checksum candidate 0x125EA

Date: 24 October 2026. This is a bounded numeric hypothesis test over four local ROM images; it does not verify ECU checksum logic.

## Observed field and source images

The candidate field is two bytes at file offset `0x125EA`. Its byte order is tested both ways: little-endian word and big-endian word.

| Image | Bytes at 0x125EA | LE word | BE word | Length | SHA-256 |
|---|---:|---:|---:|---:|---|
| own_5WP4326 | `CB A3` | `0xA3CB` | `0xCBA3` | 131072 | `67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06` |
| OK4326 | `CB A3` | `0xA3CB` | `0xCBA3` | 131072 | `c852f0d413a6c8b5bdb2dda33b7c1fd7010ce78a486fbec67e8ca70bec179fa7` |
| AC4329 | `06 60` | `0x6006` | `0x0660` | 131072 | `5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056` |
| 50TUN_valid | `4B D5` | `0xD54B` | `0x4BD5` | 131072 | `268ff44e09c289ed3a6f39ba6a553b568f96aef7ebbee24053702d86d609b762` |

The valid archived `50.TUN` image contains bytes `4B D5`, which decode as LE `0xD54B` (not `0x054B`). The numeric audit uses the bytes present in the file.

## Ranges and tested operations

All ranges are `[start, end)`: start included, end excluded. The first three end at `0x125EA`, so they do not include the candidate field. The whole-ROM pass concatenates `[0,0x125EA)` and `[0x125EC,0x20000)`, omitting exactly the two field bytes.

| Range | Included bytes per image |
|---|---:|
| `rom_10000_to_125ea` = `[0x10000,0x125EA)` | 9706 |
| `rom_10060_to_125ea` = `[0x10060,0x125EA)` | 9610 |
| `rom_00000_to_125ea` = `[0x0,0x125EA)` | 75242 |
| `whole_rom_00000_to_20000_excluding_checksum` = `[0x0,0x20000)` | 131070 |

Tested families: sum8 modulo 256; byte and 16-bit word sums with one's/two's-complement forms; LE/BE 16-bit word sums; end-around-carry one's-complement checksums; XOR8 and LE/BE XOR16 words, including complements; and 14 named CRC-16 parameter sets. CRC code passed each published `123456789` check vector recorded in the JSON. All selected ranges have even byte counts, so no odd-byte padding was needed.

CRC parameters are explicit in the JSON and follow the normal polynomial representation. For example, `CRC-16/ARC` uses poly `0x8005`, init `0x0000`, reflected input/output, xorout `0x0000`; `CRC-16/CCITT-FALSE` uses poly `0x1021`, init `0xFFFF`, no reflection, xorout `0x0000`; `CRC-16/X25` uses poly `0x1021`, init `0xFFFF`, reflected input/output, xorout `0xFFFF`.
The named CRC profile parameters and `123456789` check values were cross-checked against the [RevEng CRC-16 catalogue](https://reveng.sourceforge.io/crc-catalogue/16.htm); this only validates the numeric implementations used here, not firmware usage.

## Numeric outcome

**No tested algorithm/range matched the stored word on three distinct full-image hashes** in either byte order.

Best observed numeric hit counts (included to show partial coincidences, not as validation):

| Range | Algorithm | LE matches | BE matches |
|---|---|---:|---:|
| rom_10000_to_125ea | sum8_mod_256_zero_extend | 0/4 | 0/4 |
| rom_10000_to_125ea | sum8_ones_complement_zero_extend | 0/4 | 0/4 |
| rom_10000_to_125ea | sum8_twos_complement_zero_extend | 0/4 | 0/4 |
| rom_10000_to_125ea | sum_bytes_mod_65536 | 0/4 | 0/4 |
| rom_10000_to_125ea | sum_bytes_ones_complement_16 | 0/4 | 0/4 |
| rom_10000_to_125ea | sum_bytes_twos_complement_16 | 0/4 | 0/4 |
| rom_10000_to_125ea | sum16_le_words_mod_65536 | 0/4 | 0/4 |
| rom_10000_to_125ea | sum16_le_words_ones_complement | 0/4 | 0/4 |
| rom_10000_to_125ea | sum16_le_words_twos_complement | 0/4 | 0/4 |
| rom_10000_to_125ea | sum16_le_ones_complement_end_around | 0/4 | 0/4 |
| rom_10000_to_125ea | xor16_le_words | 0/4 | 0/4 |
| rom_10000_to_125ea | xor16_le_words_ones_complement | 0/4 | 0/4 |

## Limits

This search only tests the listed common algorithms and exact ranges. It does not brute-force arbitrary ranges, polynomial values, initial registers, xorouts, reflection combinations, post-transforms, or checksum-field locations. A partial or even multi-image numeric match can be coincidental or arise from shared image regions. Confirmation requires a matching routine in the actual firmware and evidence for its checked bytes, field byte order, and update/validation path.

The script read local files only and wrote only `checksum_hypotheses.json` and this report. No source image was modified, and no chip or ECU hardware was accessed.

Machine-readable results: `03_Analyzy/RE_2026-10-24/checksum_hypotheses.json`.
