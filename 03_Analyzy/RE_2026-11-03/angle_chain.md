# 0x111BA: statický řetězec ke CAPCOM compare výstupu

Nález: 3. 11. 2026; ověření a dokončení: 4. 11. 2026. Read-only rozbor úplnějších obrazů OK4326 a AC4329 a shodných bajtů vlastního 5WP4326. Nebyl připojen ani ovládán hardware a původní BIN soubory nebyly změněny.

| Obraz | SHA-256 |
|---|---|
| OK4326 reference | `C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7` |
| vlastní AC4329 | `5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056` |
| vlastní standardní 5WP4326 | `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06` |

## Závěr

V úplnějších referencích OK4326/AC4329 lze staticky doložit podmíněný řetězec od lookupu tabulky `0x111BA` přes čtyři stavové bajty až k časování CAPCOM výstupu `CC5/P2.5`. CC25 compare interrupt obsluhuje čtyřslotový stav, upravuje compare registr `CC25` a přes nepřímé stavové callbacky připravuje CC5 compare události. CC5 handler zapisuje compare registr `FE8A`, testuje jej proti T1 (`FE52`) a podle větve nastavuje nebo maže latch `P2.5/CC5IO`.

To je kódový důkaz vazby na CAPCOM pinovou logiku v referencích, ne důkaz, že `0x111BA` má jednotku ° klikové hřídele nebo že P2.5 vede na cívku či vstřikovač. CC25 je zde compare-interrupt scheduler kanál; podle C167CR User's Manual nemá CC24–CC27 samostatný compare výstup. Pinová compare větev je CC5/P2.5.

Výpočet obsahuje normalizovanou fázi `A×D/512`, kde `D=F7C0` je surová škálovací word hodnota. Tento krok je nezávislý na `fCPU`; jednotka `D` a převod do stupňů nebo času však nejsou doloženy. Nominální převod přes 4 µs zůstává hypotézou.

## Od lookupu k E2C4 a čtyřem slotům

V úplnějších obrazech je eventová cesta podmíněná: producer musí vložit event `0x11` a scheduler jej musí obsloužit; callback `0x15160` pak volá `00:4110`, provede 2D u8 lookup přes operand `0x11BA` a zapíše výsledek do `E2C4`. Následný event `0x12` volá `00:8390`, který čte `E2C4`. Převod `0x11BA → 0x111BA` předpokládá `DPP0=4` při lookupu. Podrobnosti FIFO, os a raw mapy jsou v [map_111ba_consumers.md](../RE_2026-10-23/offline_next/map_111ba_consumers.md).

V callbacku `00:8390` se hodnota `E2C4` mění v režimových větvích. Na konci se vytvoří `E1E4 = (u8(E2C4) << 8)` a zavolá `00:8836`, potom `00:A352`. `00:8836` vybírá kandidátní word hodnotu `R9` podle stavových bitů; staré popisky `T3.9/T3.10` v této větvi jsou chybné, protože bitové offsety pod `0x80` patří do RAM (`FD42`), viz [ERRATA_BIT_ADRESY.md](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md).

Raw konec `00:8836` vytvoří signed rozdíl vůči `E2C4<<8`, přidá bias `0x8000` a přes `01:BF46` jej znovu složí s baseline do `E1E8`:

```text
008C28  C2 F4 C4 E2   MOVBZ R4,E2C4
008C2C  5C 84         SHL R4,#8
008C2E  F0 59         MOV R5,R9
008C30  20 54         SUB R5,R4
008C32  06 F5 00 80   ADD R5,#0x8000
008C36  F6 F5 EA E1   MOV E1EA,R5
...
008C68  C2 FC C4 E2   MOVBZ R12,E2C4
008C6C  5C 8C         SHL R12,#8
008C6E  F2 FD EA E1   MOV R13,E1EA
008C72  26 FD 00 80   SUB R13,#0x8000
008C76  DA 01 46 BF   CALLS 01:BF46
008C7C  F6 F9 E8 E1   MOV E1E8,R9
008C9A  7C 84         SHR R4,#8
008C9C  C0 8C         MOVBZ R12,RL4
008C9E  F3 F8 C3 E2   MOVB RL4,E2C3
008CA2  07 F8 80 00   ADDB RL4,#0x80
008CA6  D0 8D         MOVBS R13,RL4
008CA8  DA 01 26 BF   CALLS 01:BF26
008CAC  F7 F8 C5 E2   MOVB E2C5,RL4
```

`E1EA` je signed rozdíl s biasem `0x8000`; větve nahrazují rozdíl mimo rozsah podepsané word hodnoty endpointem. `01:BF46` používá carry a znaménko druhého sčítance a sytí word součet do `0…0xFFFF`. `E2C5` je pak `sat_u8(high(E1E8) + s8(E2C3−0x80))`. Helper `01:BF26` sytí byte součet: sign-extenduje korekci, vrací `ZEROS` při podtečení, `ONES` při přetečení a jinak nízký byte součtu. `FF1C/FF1E` jsou konstantní nulový/jedničkový SFR podle C167 User's Manual.

Kód `00:ACF6–00:AD9A` aplikuje ještě dvě signed korekce pro každý ze čtyř po sobě jdoucích slotů a výsledek doplní:

| Slot `j` | Osa/korekce | Lokální signed byte | Shodné zápisy |
|---:|---|---|---|
| 0 | `s8(E2E9 + 0x80)` | `[R0+1]` | `F872`, `F6A6` |
| 1 | `s8(E2EA + 0x80)` | `[R0+2]` | `F873`, `F6A7` |
| 2 | `s8(E2EB + 0x80)` | `[R0+3]` | `F874`, `F6A8` |
| 3 | `s8(E2EC + 0x80)` | `[R0+4]` | `F875`, `F6A9` |

Pro každý slot platí `v_j = sat8(sat8(E2C5 + s8(E2E9+j−0x80)) + s8(stackByte_j))`; do obou adres se uloží `~v_j`. Lokální bajty se připravují ze stavových hodnot včetně `F698–F69B` a mohou se podmíněně upravit. Jejich kalibrační význam není pojmenován.

`00:8390` po `CALLS 00:8836` volá `00:A352`. V `00:A352` se po testu RAM bitu `FD28.12` pokračuje pouze v jedné větvi; pozdější stavové testy vedou k `00:ACF6` přes `00:AC6C` nebo přes skok na `00:ACD4`. Jde o podmíněnou datovou cestu, nikoli o bezpodmínečné zpracování při každém callbacku.

## Inicializace stavového banku a CC25 interrupt

Startup v `0x17D82` přímo volá `01:7268`. Na `0x17268` jsou raw bajty `9B C6`, tedy `TRAP #0x63` podle C166 ISA formátu `9B t:ttt0`. Vector je `4×0x63=0x018C`; vektorové bajty `FA 00 0C 38` skáčou do `00:380C`. Tato rutina přepne `CP` na `F8D6`, uloží `F871=0x88` a inicializuje nepřímé stavové registry:

```text
380C  C6 08 D6 F8   SCXT CP,#0xF8D6
3812  E7 F8 88 00   MOVB RL4,#0x88
3816  F7 F8 71 F8   MOVB F871,RL4
381A  E6 F3 32 26   MOV R3,#0x2632
381E  E6 F0 CA 26   MOV R0,#0x26CA
3822  E6 F1 76 2E   MOV R1,#0x2E76
3826  E6 F2 72 F8   MOV R2,#0xF872
382A  FC 08         POP CP
382C  FB 88         RETI
```

Tím je doložen původ `R3` state dispatch, `R0` state pointer, `R1` nepřímého handleru a `R2` slot pointer pro pozdější CC25 interrupt. Samotný `TRAP` se zpracuje vektorem a `RETI` se vrátí do volajícího setup kódu; fyzická aktivace auta tímto statickým důkazem prokázána není.

C167CR/SR User's Manual Table 5-1 uvádí `CC25INT` na vectoru `00:E4`. Všechny tři obrazy tam mají `FA 00 22 26`, tedy `JMPS 00:2622`:

```text
2622  C6 08 D6 F8   SCXT CP,#0xF8D6
2628  F2 F4 C4 F7   MOV R4,0xF7C4
262C  F6 F4 7E F7   MOV 0xF77E,R4
2630  9C 03         JMPI [R3]
2648  E6 39 01 00   MOV CC25,#1
264C  E6 F3 52 26   MOV R3,#0x2652
2652  CA 00 18 2E   CALLA 00:2E18 (handler přes R1)
2656  08 21         ADD R2,#1
2658  46 F2 76 F8   CMP R2,#0xF876
265E  E6 F2 72 F8   MOV R2,#0xF872
2662  A9 82         MOVB RL4,[R2]
2664  C0 86         MOVBZ R6,RL4
266E  BB 2C         CALLR 0x26C8; 26C8 je JMPI [R0]
2670  22 39 1E FF   SUB FE72,ONES
2674  E6 F3 7A 26   MOV R3,#0x267A
269A  BB 16         CALLR 0x26C8
26A4  E6 F2 72 F8   MOV R2,#0xF872
26A8  A9 82         MOVB RL4,[R2]
26AA  C0 87         MOVBZ R7,RL4
26B4  CA 00 18 2E   CALLA 00:2E18 (handler přes R1)
26B8  E0 34         MOV R4,#3
26BA  04 F4 72 FE   ADD FE72,R4
26BE  E6 F3 32 26   MOV R3,#0x2632
```

`R2` je používán jako nepřímý ukazatel a přejíždí logickou oblast `F872–F875`; část větví jej vrací na počátek. Načtené hodnoty vstupují do stavových callbacků přes `R6/R7`; state handler `00:2CB8` použije `R6` přímo ve fázové aritmetice. CC25 compare hodnota na `FE72` se v tomto event handleru nastavuje, snižuje a zvyšuje. CC25 mode setup je raw `0A 93 F0 50` na `0x1726A`: podle správného BFLDL pořadí je maska `F0`, data `50`, tedy `CCMOD25=101b`, `ACC25=0` → compare mode 1, timer T7. CC25 nemá podle manuálu samostatný výstup.

CC25IC se neinicializuje jako bezpodmínečně povolený zdroj: `EXTR #1` a `MOV reg B9,#0x0032` na `0x1726E–0x17270` cílí na ESFR `F172` (CC25IC); bit IE v `0x32` je nulový. **Doplnění 4.11.:** blok `00:06A0` není samostatná helper rutina vyžadující přímé volání. Patří do již dekódované capture akvizice `0440–06D2`, jejíž úspěšná větev nastaví `FD6E.2`. Test na06BA pak vede k06C6/06C8, kde EXTR + BFLDL maskC0/dataC0 povolí CC25IR/CC25IE v ESFR F172. Static capture entry je doložený ze startupu. Přijetí IRQ při běhu motoru stále závisí na stavu. [Nový celý řetězec](../RE_2026-11-04/capture_state_chain.md).

## CC5 interrupt a fyzický MCU pin

C167CR/SR User's Manual Table 5-1 uvádí `CC5INT` na `00:0054`. Raw vector `FA 00 6C 35` v každém obrazu skáče na `00:356C`. V referencích AC4329/OK4326 je zde CC5 handler:

```text
356C  C6 08 EC F8   SCXT CP,#0xF8EC
3570  0A AA F0 00   BFLDL CCM1, mask F0, data 00
3574  C2 F0 76 F8   MOVBZ R0,F876
3578  06 F0 BC 80   ADD R0,#0x80BC
357C  A8 00         MOV R0,[R0]
357E  9C 00         JMPI [R0]
```

Pokud `DPP2=6` z boot nastavení `0x17AA6` zůstane aktivní, logická tabulka `0x80BC+F876` odpovídá file offsetu `0x180BC`. **Oprava 4.11.:** definované CC5 offsety jsou0/2/4 a vybírají `0x3580`, `0x35C4`, `0x3616`. Tabulka má tři slova na180BC–180C1. Následující slovo `D0 36` na180C2 patří prvnímu stavu sousední tabulky **CC4**, jejíž dispatcher36BC používá selectorF877 a base80C2; další CC4 stavy jsou3714/3766. Původní přisouzení36D0 jako čtvrtého CC5 stavu bylo chybné. [Výpisy obou dispatcherů a raw kontrola](../RE_2026-11-04/capture_state_chain.md).

Stavové routiny CC5 zapisují compare registr `CC5` (`FE8A`) z `F76C+F77E` nebo `F76E+F77E`, porovnávají jej s aktuálním T1 (`FE52`) a podle výsledku mění latch `P2.5`. Raw `0A AA F0 D0` v blocích `0x3594/0x35E4` má podle C166 manualu masku `F0`, data `D0`; v `CCM1` nastavuje `CCMOD5=101b` a `ACC5=1` → CC5 compare mode 1 na T1. Manual mapuje P2.5 jako `CC5IO` a mode 1 překlápí výstupní latch při compare matchi, pokud je pin výstup.

Startup/setup route `17D82 → 01:7268 → TRAP #0x63` nastavuje P2.5 latch a direction. Raw `17274: 5F E0` je `BSET P2.5`. Na `17276` se provede `EXTR #1`; následující `17278: 5E E1` cílí na ESFR `ODP2.5` a clearuje open-drain bit. `1727A: 5F E1` je po expiraci EXTR standardní `DP2.5` bit a nastaví výstupní směr. `CC5` se v setupu vynuluje, `CCM1` CC5 pole se nastaví a `CC5IC` dostane počáteční prioritu.

Tento kód dokládá P2.5/CC5IO jako compare výstup MCU; neidentifikuje konektor ani fyzický akční člen ve voze.

## Fázová aritmetika

V jedné větvi state handleru `00:2CB8` se `D=F7C0` a `A=255−R6` použijí k výpočtu `F76E`. Slot v `F872…F875` je předtím uložen jako doplněk `~v`, takže `255−R6` vrací saturovaný slotový byte `v`, pokud mezi store a read dojde ke stejnému DPP mapování.

Raw operace odpovídají:

```text
F776 = ceil(D / 2)
phase = round_half_up(v × D / 512)
F76E = F776 − phase
```

`F76C` se dopočítá jako `max(0,F76E−R8)`: po uložení `F76E` instrukce `SUB R5,R8` otestuje borrow a při podtečení vynuluje `R5`. V referenční CC5 handler větvi se `F76E` nebo `F76C` přičte k `F77E`, zapíše do `CC5` a porovná s T1. To je přesná normalizace na 1/512 kroku `D`; zda `D` odpovídá jedné periodě, počtu zubů nebo jiné veličině zatím potvrzeno není. Bez kalibrace `D`, časového vstupu a znaménkové konvence se nedá výsledek převést na ° klikové hřídele. Nominální 4 µs zde není doložená jednotka.

## Podmínky a provenance

| Rozsah | Own 5WP4326 | AC4329 vs OK4326 | Poznámka |
|---|---|---|---|
| `0x0054–0x0057`, `0x00E4–0x00E7`, `0x018C–0x018F` | shodné | shodné | CC5, CC25 a TRAP #0x63 vectors |
| `0x006A0–0x006D3`, `0x017268–0x0172D8`, `0x017D82–0x017D85`, `0x0380C–0x0382D` | shodné | shodné | CC25 enable helper, boot call a register-bank initializer |
| `0x02622–0x027FF`, `0x02CB8–0x02D16`, `0x08390–0x08CB5`, `0x0ACF6–0x0ADAA`, `0x1BF26–0x1BF45` | shodné bajty | shodné bajty | Široké výřezy obsahují i `FF`/data; shoda bajtů není tvrzení, že každý bajt je instrukce |
| `0x0356C–0x035BF` | shodné | shodné | CC5INT dispatcher a první state block |
| `0x035C0–0x035FF` | `FF` × 64 | AC/OK obsahují kód | Own chybí skok z první CC5 větve i handler `0x35C4` |
| `0x03600–0x036BF` | shodné | shodné | Společná oblast mezi FF bloky |
| `0x036C0–0x036FF` | `FF` × 64 | AC/OK obsahují kód | Own chybí také state target `0x36D0` |

Vlastní 4326 má navíc pod přímým mapováním `FF` v cíli `00:4110`; proto zdroj `E2C4` z lookupu `0x111BA` není ve vlastním obrazu doložen. Vlastní CC5 handler začíná shodně v `0x356C`, ale blok `0x35C0–0x35FF` chybí, takže celý P2.5 compare path nelze automaticky přenést z úplnější reference na own 4326. Kompletní statický řetězec od map lookupu až k CC5 compare/pinu je uzavřen jen v AC4329/OK4326 a za výše popsaných podmínek.

`CP=F8D6` a `CP=F8EC` jsou explicitní `SCXT` operandy; R0/R1/R2/R3 jsou nepřímé state/function pointery. DPP kontext zůstává v read-only OK4326 Ghidra projektu neznámý: lookup `0x11BA`, slotová paměť `F872` a tabulka `0x80BC` musejí být přeloženy přes správné DPP hodnoty v době přístupu. Boot zapisuje `DPP2=6`, ale jeho neměnnost po celou dobu běhu není prokázána. Výpisy `state_targets.tsv` označují raw `MOV R0/R3,#imm16` jako kandidátní stavové cíle; samotný pointer ani Ghidra dekompilace nejsou fyzický model ECU.

Ghidra probe používal pouze existující OK4326 projekt s `-process OK4326.bin -readOnly -noanalysis`; projektový timestamp zůstal na 22. 10. 2026 a SHA zdroje zůstala shodná. Spuštění vypsalo nefatální Log4j warning kvůli ne-ASCII cestě, ale vytvořilo [selected_listing.tsv](ghidra_angle_probe/selected_listing.tsv), [state_targets.tsv](ghidra_angle_probe/state_targets.tsv) a [seed_status.tsv](ghidra_angle_probe/seed_status.tsv). Pseudokód není používán jako autorita; závěry vycházejí z raw instrukčních bajtů, C166/C167 manuálů a uvedených podmínek.

## Primární dokumentace a související artefakty

- [Infineon C166 Family Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf): formát `TRAP`, `BFLDH/BFLDL`, bitové adresy a `MULU`/aritmetika.
- [Infineon C167CR User's Manual](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf): Table 5-1 CC25/CC5 vektory; T7/T78CON; ACC/CCMOD, CC24–CC27 no-output; CC5/FE8A, T1/FE52, P2.5/CC5IO a compare mode 1.
- [Mapový event/lookup důkaz](../RE_2026-10-23/offline_next/map_111ba_consumers.md), [bit-address errata](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md), [BFLDL/EXT errata](../RE_2026-10-24/ERRATA_DEKODERU_A_TABULEK.md), [předchozí CAPCOM kontrola](../RE_2026-10-24/capture_compare_path.md).
