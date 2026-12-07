# Nezávislá kontrola AC copy-list bloků

Datum: 4. 11. 2026. Pouze čtení existujících dumpů a uloženého C166 disassembly; bez ECU, programátoru, headless běhu nebo zápisu do původních BINů.

## Výsledek

Ve čtyřech blocích `0x10404`, `0x1047C`, `0x104F4`, `0x1056C` je krok přesně **120 desetinných bajtů (`0x78`)**. V OK4326 a vlastním standardním 5WP4326 jsou všechny čtyři 120B bloky nulové. AC4329 a validní `50.TUN` obsahují v každém bloku `u16le count` a dále `count` slov s logickými adresami zdrojů; AC a TUN jsou v těchto blocích byte-for-byte shodné.

Celý OK4326 vs AC4329 má znovu spočteno **383 rozdílných bajtů**. Tyto čtyři bloky přispívají **298** bajty (298 z 383); mimo ně zbývá 85 rozdílů. Podle stávajícího identity rozdělení jsou to 82 dalších bajtů v CRC vstupu, 2 bajty uloženého CRC a 1 ASCII ID znak.

| Blok | Počet AC/TUN | Použité bajty `2+2*n` | Nulový zbytek bloku | Rozdíly OK→AC |
|---|---:|---:|---:|---:|
| `0x10404` | 38 | 78/120 | 42 B | 77 |
| `0x1047C` | 37 | 76/120 | 44 B | 75 |
| `0x104F4` | 35 | 72/120 | 48 B | 71 |
| `0x1056C` | 37 | 76/120 | 44 B | 75 |

Parser přesně dodržuje `end = 2 + 2*count` a kontrolu `end <= 120`. Maximální využitá délka je 78 B (38 položek), takže žádný záznam nepřetéká do dalšího bloku. AC/TUN mají po posledním záznamu nuly; v každém bloku se proti nulovému OK mění jeden bajt count a oba bajty každé adresy. Proto příspěvky jsou `1+2*n`: 77, 75, 71 a 75 bajtů.

## Kód, který seznamy používá

Předchozí byte-faithful listing pro `0x600A–0x6031` dává tento tok:

```text
0000600A  C2 F4 F6 E3 MOVBZ    R4,0xE3F6
0000600E  F0 54       MOV      R5,R4
00006010  5C 45       SHL      R5,#4
00006012  20 54       SUB      R5,R4
00006014  5C 35       SHL      R5,#3
00006016  E6 FC 04 04 MOV      R12,#0x0404
0000601A  00 C5       ADD      R12,R5
0000601C  DA 01 A8 6C CALLS    0x01,0x6CA8
00006020  C2 F4 F6 E3 MOVBZ    R4,0xE3F6
00006024  F4 A4 27 81 MOVB     RL5,[R4+#0x8127]
00006028  F7 FA F6 E3 MOVB     0xE3F6,RL5
0000602C  F7 FA F0 3F MOVB     0x3FF0,RL5
00006030  DB 00       RETS
```

Výpočet v calleru je `R12 = 0x0404 + 120 * u8(E3F6)`: instrukce posune index o 4 bity, odečte původní index a posune výsledek o 3. Při běžném `DPP0=4` odpovídají tyto logické ukazatele čtyřem uvedeným file blokům. `R12` je zde **kurzor na count + seznamy adres**, nikoli vlastní cílový buffer. Po návratu se `E3F6` načte z tabulky indexované přes logické `0x8127`; raw bajty na file offsetu `0x18127` jsou `01 02 03 00`. Jejich přiřazení k tomuto logickému ukazateli předpokládá běžné `DPP2=6`.

Segment `01:6CA8` je file offset `0x16CA8`. Po předchozích pevných kopírovacích instrukcích bez `RETS` pokračuje do smyčky `0x16D28–0x16D3E`:

```text
00016D28  98 DC       MOV      R13,[R12+]
00016D2A  0D 07       JMPR     CC_UC,0x00016D3A
00016D2C  98 EC       MOV      R14,[R12+]
00016D2E  F0 2E       MOV      R2,R14
00016D30  F0 F2       MOV      R15,R2
00016D32  66 FF FF 3F AND      R15,#0x3FFF
00016D36  C9 FE       MOVB     [R15],[R14]
00016D38  28 D1       SUB      R13,#1
00016D3A  48 D0       CMP      R13,#0
00016D3C  ED F7       JMPR     CC_UGT,0x00016D2C
00016D3E  DB 00       RETS
```

Smyčka načte u16 count do R13, potom pro každou položku načte u16 zdrojovou logickou adresu do R14, spočítá `R15 = R14 & 0x3FFF` a provede `MOVB [R15],[R14]`. To dokládá kopírovací/mirror seznam: každé slovo je zde používáno jako zdrojový ukazatel a jeho dolních 14 bitů jako cílový logický operand. Nevyvozuji fyzickou adresu sběrnice, banku DPP pro jednotlivé zdroje ani záměr typu debug.

### Parsované dvojice `(zdrojový logical, cílový logical)`

#### `0x10404` — 38 záznamů

`E010→2010`, `E011→2011`, `E275→2275`, `E022→2022`, `E023→2023`, `E0E8→20E8`, `E0E9→20E9`, `E24F→224F`, `E254→2254`, `E253→2253`, `E2C5→22C5`, `E002→2002`, `E003→2003`, `FD34→3D34`, `FD35→3D35`, `E24E→224E`, `FD2E→3D2E`, `FD2F→3D2F`, `E430→2430`, `E431→2431`, `E258→2258`, `FD16→3D16`, `FD17→3D17`, `F606→3606`, `F607→3607`, `FDF0→3DF0`, `FDF1→3DF1`, `F604→3604`, `F605→3605`, `FD18→3D18`, `FD1A→3D1A`, `FD1B→3D1B`, `E251→2251`, `F691→3691`, `FD0E→3D0E`, `FD0F→3D0F`, `FD26→3D26`, `FD27→3D27`

#### `0x1047C` — 37 záznamů

`E010→2010`, `E011→2011`, `E275→2275`, `E022→2022`, `E023→2023`, `E0E8→20E8`, `E0E9→20E9`, `E24F→224F`, `E2C5→22C5`, `E002→2002`, `E003→2003`, `FD34→3D34`, `FD35→3D35`, `E24E→224E`, `FD2E→3D2E`, `FD2F→3D2F`, `E236→2236`, `E237→2237`, `E430→2430`, `E431→2431`, `E258→2258`, `FD16→3D16`, `FD17→3D17`, `F606→3606`, `F607→3607`, `FDF0→3DF0`, `FDF1→3DF1`, `F604→3604`, `F605→3605`, `FD18→3D18`, `FD1A→3D1A`, `FD1B→3D1B`, `F691→3691`, `FD0E→3D0E`, `FD0F→3D0F`, `FD26→3D26`, `FD27→3D27`

#### `0x104F4` — 35 záznamů

`E010→2010`, `E011→2011`, `E275→2275`, `E022→2022`, `E023→2023`, `E0E8→20E8`, `E0E9→20E9`, `E24F→224F`, `E2C5→22C5`, `E002→2002`, `E003→2003`, `FD34→3D34`, `FD35→3D35`, `E24E→224E`, `FD2E→3D2E`, `FD2F→3D2F`, `E430→2430`, `E431→2431`, `E258→2258`, `FD16→3D16`, `FD17→3D17`, `F606→3606`, `F607→3607`, `FDF0→3DF0`, `FDF1→3DF1`, `F604→3604`, `F605→3605`, `FD18→3D18`, `FD1A→3D1A`, `FD1B→3D1B`, `F691→3691`, `FD0E→3D0E`, `FD0F→3D0F`, `FD26→3D26`, `FD27→3D27`

#### `0x1056C` — 37 záznamů

`E010→2010`, `E011→2011`, `E275→2275`, `E022→2022`, `E023→2023`, `E0E8→20E8`, `E0E9→20E9`, `E238→2238`, `E239→2239`, `E24F→224F`, `E2C5→22C5`, `E002→2002`, `E003→2003`, `FD34→3D34`, `FD35→3D35`, `E24E→224E`, `FD2E→3D2E`, `FD2F→3D2F`, `E430→2430`, `E431→2431`, `E258→2258`, `FD16→3D16`, `FD17→3D17`, `F606→3606`, `F607→3607`, `FDF0→3DF0`, `FDF1→3DF1`, `F604→3604`, `F605→3605`, `FD18→3D18`, `FD1A→3D1A`, `FD1B→3D1B`, `F691→3691`, `FD0E→3D0E`, `FD0F→3D0F`, `FD26→3D26`, `FD27→3D27`

## Kontroly bajtů a meze

- Vlastní 5WP4326 a OK4326: každý z těchto bloků je 120×`00`.
- AC4329 a validní `50.TUN`: každý blok je byte-for-byte shodný, včetně nulového paddingu.
- Uložené hash manifesty: own `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06`; OK `C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7`; AC `5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056`; TUN `268FF44E09C289ED3A6F39BA6A553B568F96AEF7EBBEE24053702D86D609B762`.
- Ghidra-final pro `0x600A` a `0x16D28` exportuje `.byte`; dekódovací řádky výše jsou ze staršího C166 disassembly a jejich bajty sedí se všemi čtyřmi zdrojovými obrazy. Uložené code window hashe:
  - `caller_00600A_006032` SHA-256 `A6834259C18E7F66EFF59277C7D62FC947D9605B8143E03296A6FC749D9C2EB7`; raw `C2 F4 F6 E3 F0 54 5C 45 20 54 5C 35 E6 FC 04 04 00 C5 DA 01 A8 6C C2 F4 F6 E3 F4 A4 27 81 F7 FA F6 E3 F7 FA F0 3F DB 00`.
  - `copy_helper_016CA8_016D40` SHA-256 `9CC949FE6B5DCD2D65C535CC38B8334863FDED855B3179F0A6F3EB20B188AA4E`; raw `F2 F4 F0 E1 F6 F4 76 F6 F2 F5 F2 E1 F6 F5 78 F6 F2 F2 F4 E1 F6 F2 7A F6 F2 F3 F6 E1 F6 F3 7C F6 F3 F8 1F F8 F7 F8 9E F6 F3 FA 20 F8 F7 FA 9F F6 F3 F6 21 F8 F7 F6 A0 F6 F3 F4 22 F8 F7 F4 A1 F6 F3 F2 E9 E2 F7 F2 A2 F6 F3 F8 EA E2 F7 F8 A3 F6 F3 F8 EB E2 F7 F8 A4 F6 F3 F8 EC E2 F7 F8 A5 F6 F3 F8 F0 E2 F7 F8 AA F6 F3 F8 F1 E2 F7 F8 AB F6 F3 F8 F2 E2 F7 F8 AC F6 F3 F8 F3 E2 F7 F8 AD F6 98 DC 0D 07 98 EC F0 2E F0 F2 66 FF FF 3F C9 FE 28 D1 48 D0 ED F7 DB 00`.
  - `cycle_018127_01812B` SHA-256 `1666D9845B241586380FE85194C47F1D1868C4D7D30BA806ECC6D581DF9EEADC`; raw `01 02 03 00`.

Surové adresní seznamy tedy vysvětlují 298 AC rozdílů jako copy/mirror metadata; nejsou to 147 samostatných kalibračních hodnot motoru. Zda kopírování běží při konkrétním runtime eventu, které fyzické banky odpovídají logickým operandům a jaký je zamýšlený debug/diagnostický účel z těchto bajtů samotných určeno není.

Původní vstupní soubory zůstaly nezměněné.
