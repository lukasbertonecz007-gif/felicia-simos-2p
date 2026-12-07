# CAPCOM compare: potvrzené ISR větve a hranice vlastního obrazu

Datum: 24. 10. 2026. Read-only rozbor vlastního obrazu 5WP4326 `01_Originalni_dumpy/AM27C010@PLCC32(0).BIN`, SHA-256 `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06`. Raw instrukční výpisy byly znovu získány z BIN přes lokální `c166-dis.pl` s `PERLIO=:raw`. Nebyl připojen hardware ani změněn jiný soubor než tento report.

## Kotvy E0F0 a F740 v own obrazu; souvislá cesta není prokázána

Vlastní obraz obsahuje potvrzené instrukční ostrovy kolem `0x4442`, `0x45B8` a `0x46A0`, ale neúplné bloky nedovolují z těchto míst sestavit souvislou runtime cestu. Na `0x44E0` zachované bajty předají `E0F0` helperu `1:C160` a na `0x44EE` uloží návrat do `E0E6`. Další zachované bajty v `0x45B8–0x45EC` znovu pracují s `E0F0/E0E6`; helpery zde nepojmenovávám.

```text
4442  88 60 88 70 88 80 88 90   ; prologue: uloží R6–R9
444A  F2 F8 E6 E0               MOV R8,0xE0E6
44E0  F2 FC F0 E0               MOV R12,0xE0F0
44E4  F0 D9                     MOV R13,R9
44E6  E6 FE 00 08               MOV R14,#0x0800
44EA  DA 01 60 C1               CALLS 01:C160
44EE  F6 F4 E6 E0               MOV 0xE0E6,R4
...
45B8  F2 FC F0 E0               MOV R12,0xE0F0
45BC  D4 D7 1A 00               MOV R13,[R7+#0x001A]
45C0  DA 01 CA C0               CALLS 01:C0CA
45C4  F6 F4 E6 E0               MOV 0xE0E6,R4
...
46A0  DA 01 46 BF               CALLS 01:BF46
46A4  F6 F4 E8 E0               MOV 0xE0E8,R4
46A8  F0 C4                     MOV R12,R4
46AA  F2 FD 46 F7               MOV R13,0xF746
46AE  DA 01 6A BF               CALLS 01:BF6A
46B2  F6 F4 42 F7               MOV 0xF742,R4
46B6  F2 FC E6 E0               MOV R12,0xE0E6
46BA  F2 FD 46 F7               MOV R13,0xF746
46BE  DA 01 6A BF               CALLS 01:BF6A
46C2  F6 F4 40 F7               MOV 0xF740,R4
```

Přímá kontrola vlastního BIN potvrzuje tři celé 64bajtové mezery uvnitř této oblasti. V každém z nich má vlastní obraz všech 64 bajtů `FF`; v referenčním OK4326 jsou ve stejných rozsazích kódové bajty:

| Rozsah souboru | Own 5WP4326 | OK4326 |
|---|---|---|
| `0x4500–0x453F` | `FF` × 64 | 64 bajtů od `F6 F5 F4 E0 EA 00 1A 46 …` |
| `0x4600–0x463F` | `FF` × 64 | 64 bajtů od `E6 E0 DA 01 46 BF F6 F4 …` |
| `0x4700–0x473F` | `FF` × 64 | 64 bajtů bez výplně `FF` |

Proto jsou následné volání `1:BF6A` a zápisy `E0E8/E0E6 → F742/F740` prokázané jako zachované vlastní instrukce, ale jejich návaznost na vstup `0x4442` v own obrazu prokázaná není. Úplnější reference OK4326 dovoluje studovat souvislý referenční control flow; sama o sobě nedokazuje, že stejná cesta proběhne v own jednotce. Ani provozuschopnost vlastního čipu nedoplňuje chybějící bajty ani neprokazuje fyzické mapování ROM za jízdy. Z instrukcí samotných nelze ztotožnit `F740` s fyzikální veličinou ani jednotkou.

## CC3 a CC0 obsluhují F740 přes T1 a CAPCOM

Vlastní vektorová tabulka obsahuje na `0x004C` bajty `FA 00 86 1F` (`JMPS 00:1F86`). Infineon uvádí vektorovou adresu `0x004C` jako `CC3INT`; jeho číselný seznam uvádí `0x0040` jako `CC0INT`. Vlastní obraz na `0x0040` má `FA 00 C4 21` (`JMPS 00:21C4`). To je důkaz statického ISR entry/dispatch, nikoli trace, že se daný request při konkrétním běhu vyvolal.

Reset raw bytes `FA 01 98 7A` jump to `1:7A98`; startup sets `DPP2=6` at `0x17AA6`. Later `0x17D42` jumps to `00:DF88`; that bootstrap reads far pointer `1:7D48` from physical table offset `0x1856E`. At `0x17D48` the startup code directly calls `1:744E`, so its T1 initialization is on the static boot path. (The bootstrap details are also documented in [code_mapping.md](../RE_2026-10-23/offline_next/code_mapping.md).)

`0:1F86` begins with the CC3 ISR prologue and reads selector byte `F86C`. It uses this as a **byte offset** into jump table `0x808C` (there is no index multiply). Startup instruction `17AA6 E6 02 06 00` sets `DPP2=6`, so the table bytes are at physical offset `0x1808C`. When `F86C=0x0A`, the item at `0x18096` is `D4 20`, target `0x20D4`:

```text
004C  FA 00 86 1F               JMPS 00:1F86        ; CC3INT vector
1F86  C6 88 00 B8               SCXT PSW,#0xB800
1F8A  C6 08 BE F8               SCXT CP,#0xF8BE
1F92  C2 F0 6C F8               MOVBZ R0,0xF86C
1F96  06 F0 8C 80               ADD R0,#0x808C
1F9A  A8 00                     MOV R0,[R0]
1F9C  9C 00                     JMPI [R0]

18096  D4 20                     selector 0x0A -> offset 0x20D4
20E8  F2 F2 40 F7               MOV R2,0xF740
20EC  2D 17                     JMPR Z,0x211C        ; nulová hodnota: přeskočí compare zápis
20EE  0A BF 80 00               BFLDL (raw mask/data fields not named)
20F2  F0 32                     MOV R3,R2
20F4  D1 20                     ATOMIC #2
20F6  3E E0                     BCLR bitoff E0.3      ; P2.3, fyzicky FFC0.3
20F8  02 F2 52 FE               ADD R2,0xFE52        ; přičte T1
20FC  F6 F2 86 FE               MOV 0xFE86,R2        ; CC3
2100  1A A9 D0 F0               BFLDH bitoff A9, mask F0, data D0 ; CCM0 high byte
```

Handler `0x20D4` má před `0x20E8` několik podmínek a k přepisu compare registru se dostane jen v příslušné větvi a při nenulovém `F740`. Nízké `bitoff` popisky v místním Perl výpisu nejsou použity jako názvy podmínek; oprava jejich adresování je v [ERRATA_BIT_ADRESY.md](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md). Pro `BCLR bitoff E0.3` je mapování na `P2.3` bezpečné: C166 pravidlo pro `bitoff 0x80–0xEF` dává adresu `FF00 + 2×(bitoff & 0x7F)`, tedy pro `E0` `FFC0`; instrukční pole vybírá bit 3.

CC0 má obdobný nepřímý dispatch: vector `0x0040` skáče do `0x21C4`, který čte selector `F86D` a tabulku `0x809C`. Při selectoru `0x0A` tabulková položka na `0x180A6` je `12 23`, cíl `0x2312`; ten v podmíněné větvi také načte `F740`, přičte T1 a zapíše compare registr CC0:

```text
0040  FA 00 C4 21               JMPS 00:21C4        ; CC0INT vector
21D0  C2 F1 6D F8               MOVBZ R1,0xF86D
21D4  06 F1 9C 80               ADD R1,#0x809C
21D8  A8 11                     MOV R1,[R1]
21DA  9C 01                     JMPI [R1]

180A6  12 23                     selector 0x0A -> offset 0x2312
2326  F2 F2 40 F7               MOV R2,0xF740
232A  2D 17                     JMPR Z,0x235A        ; nulová hodnota: přeskočí compare zápis
232C  0A BC 80 00               BFLDL (operand names omitted; see encoding note below)
2330  F0 32                     MOV R3,R2
2332  D1 20                     ATOMIC #2
2334  0E E0                     BCLR bitoff E0.0      ; P2.0, fyzicky FFC0.0
2336  02 F2 52 FE               ADD R2,0xFE52        ; přičte T1
233A  F6 F2 80 FE               MOV 0xFE80,R2        ; CC0
233E  0A A9 0F 0D               BFLDL bitoff A9, mask 0F, data 0D ; CCM0 low byte
```

**Erratum dekodéru pro BFLDL:** Primární C166 manuál uvádí rozdílné formáty. `BFLDH` má raw tvar `1A QQ ## @@`, kde `##` jsou data a `@@` maska; `BFLDL` má `0A QQ @@ ##`, kde `@@` je maska a `##` data. Lokální keyhana SLEIGH popisuje oba tvary stejným pořadím `DataImmB & mask8`, proto jeho popisek operandu pro `BFLDL` nepřebírám. U raw `0A A9 0F 0D` je podle manuálu maska `0F`, data `0D`; nízký nibble `CCM0` se nastaví přesně na `0D` (`ACC0=1`, `CCMOD0=101b`). U `BFLDH 1A A9 D0 F0` je maska `F0`, data `D0`; vysoký nibble se nastaví na `D0` (`ACC3=1`, `CCMOD3=101b`). V obou ISR větvích tedy vychází allocation CC0 i CC3 na T1 a compare mode 1: příslušný výstupní latch se při každém compare match překlápí. Compare mode 3 by na match nastavoval výstup a při overflow T1 ho nuloval, ale zde tento režim nenastavují uvedené raw instrukce. Podrobné příklady jsou v [ERRATA_DEKODERU_A_TABULEK.md](ERRATA_DEKODERU_A_TABULEK.md).

V obou větvích se před zápisem compare hodnoty provede `BCLR P2.3` nebo `BCLR P2.0`, tedy latch se nastaví na nulu; pokud je pin v daném běhu skutečně nakonfigurován jako výstup a nastanou další match události, mode 1 jej při nich překlápí. Přesný fyzický pinový průběh zůstává podmíněn direction konfigurací a runtime podmínkami. C166 short bitoff `A9` mapuje na SFR word `FF52`, tedy `CCM0`.

## T1/T8 startup a CAPCOM timing

Startup na `0x17D48` volá `1:744E`. V této rutině se T1 i T8 nejprve zastaví/vynulují; poté se nastaví T1IC/T8IC a CAPCOM control fields. Raw zápisy jsou:

```text
17D48  DA 01 4E 74               CALLS 01:744E
1744E  1A A8 00 4F               BFLDH bitoff A8, mask 4F, data 00
17452  1A 90 00 4F               BFLDH bitoff 90, mask 4F, data 00
17456  E6 29 00 00               MOV reg 29,#0 -> standard SFR FE52 (T1)
1745A  D1 80                     EXTR #1
1745C  E6 29 00 00               MOV reg 29,#0 -> ESFR F052 (T8)
17460  E6 CF 74 00               MOV reg CF,#0x0074 -> standard SFR FF9E (T1IC)
17464  D1 80                     EXTR #1
17466  E6 BE 75 00               MOV reg BE,#0x0075 -> ESFR F17C (T8IC)
1746A  1A A8 43 4F               BFLDH bitoff A8, mask 4F, data 43
1746E  1A 90 43 4F               BFLDH bitoff 90, mask 4F, data 43
```

`bitoff A8` maps to `T01CON` at `FF50`; `bitoff 90` maps to `T78CON` at `FF20`. The installed keyhana SLEIGH definition (`data/languages/c166.sinc`, `bfldh`) and primary C166 manual agree for `BFLDH`: the third byte `43` is data and the fourth byte `4F` is its mask. Applying `mask=4F,data=43` to `T01CON` sets `T1R=1`, clears `T1M=0`, and sets `T1I=3`. Infineon documents `T1R` as run control, `T1M=0` as timer mode, and `T1I=3` as prescale `fCPU / 2^(3+3) = fCPU/64`. Thus T1's input-clock frequency is `fCPU/64` and its ideal tick interval is `64/fCPU`; this does not establish an absolute Hz without the ECU clock configuration. The two `EXTR #1` sequences select ESFR short addressing for their following `MOV reg,#data16`: the C166 addressing rule `F000h + 2×reg` gives `F052` from `reg=29` and `F17C` from `reg=BE`. The C167CR/SR User's Manual register map identifies these physical addresses as T8 and T8IC respectively (Tables 22-3/22-4, printed pp. 22-11/22-13), consistent with the raw operands and ISA rule. The C167CR/SR datasheet's T8IC 8-bit-address column differs; this report follows the User's Manual physical/short-address pair, as detailed in [ERRATA_DEKODERU_A_TABULEK.md](ERRATA_DEKODERU_A_TABULEK.md). This corrects the standard-SFR-only Ghidra label `FF7C` for `E6 BE` in this sequence.

## Hranice důkazu

Own raw bytes separately confirm the `E0F0→E0E6` instructions around `0x44E0–0x44EE` and the later stores to `F742/F740` around `0x46A0–0x46C2`, but the all-`FF` gaps at `0x4500–0x453F`, `0x4600–0x463F`, and `0x4700–0x473F` prevent a claim that own execution flows continuously from the former to the latter. The own ISR blocks do conditionally read `F740`, form compare values from current `T1` (`FE52`), and write `CC3` (`FE86`) / `CC0` (`FE80`); their selector branches still require `F86C/F86D=0x0A`, nonzero `F740`, and the preceding status conditions. No live RAM trace establishes those conditions, and the port direction has not been confirmed in a proven runtime path. A separate sequence at `0x171A2–0x171C2` writes P2.3/P2.0 and DP2.3/DP2.0, but its entry begins with raw `9B C4` at `0x1719A`; its trap return was not traced, so I do not count it as confirmed runtime direction setup. Infineon maps CPU pins `P2.3/CC3IO` and `P2.0/CC0IO`; without the ECU schematic or measurement, neither pin can be assigned to a specific actuator.

Primární reference: [Infineon C167CR User’s Manual](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf), tiskové strany 5-3 (interrupt vectors), 7-21 (P2 alternate functions), 15-3–15-6 (CAPCOM, T1 prescaler), 15-10–15-18 (CCM/ACC modes and compare outputs), 22-11/22-13 (T8/T8IC physical and short addresses), 22-16 (CC3 at FE86), 22-17 (T1 at FE52). Bit-address operand mapping, short SFR/ESFR addressing, instruction formats, and `BFLDH/BFLDL` semantics are in [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf), tiskové strany 37, 52–53, and 132–133. The installed keyhana SLEIGH source `c166.sinc` was checked against the manual and is not authoritative for the reversed BFLDL immediate order.
