# F6E8: časovaný lookup a callback

5. 11. 2026. Read-only audit OK4326 raw disassemblace, cíleného výpisu a ověření tří obrazů. Do hlavních reportů, BINů ani hardwaru nebylo zasahováno.

## Výpočet a rozsah hodnot

Rutina `00:96F8` se volá z `01:7580`. Za podmínek níže provede `C264` lookup osy na `0x0652` podle `E24E`, `C3A8` interpoluje u8 tabulku `0x0D31` přes `C476`, a instrukce `9738–973C` uloží `u16 F6E8 = 4 × u8_lookup`.

Ověřené raw uzly osy jsou `E24E=[38,78,100,153]`, diagnosticky přibližně RPM/32 (`1216,2496,3200,4896 RPM`). Kódové helpery volí vzorek nebo interpolují mezi sousedními u8; všechny tabulkové uzly jsou monotónní. Proto jsou tabulkou dané meze:

| Obraz | ROM 10D31 | Interpolovaný byte | Uložené F6E8 |
|---|---|---:|---:|
| own/OK standard | `80 80 A0 B4` | 128–180 | 512–720, po 4 |
| AC4329 | `58 60 78 87` | 88–135 | 352–540, po 4 |

Výsledný word je hodnota softwarového odpočtu. Jeho přesná časová jednotka vůči T8 je uvedena níže.

## Kdy se lookup načte

Raw `MOV R4,F6E8` na `971E` nastaví Z podle hodnoty zdroje; následující `JMPR CC_NZ` proto testuje, zda je čítač nenulový. To odpovídá C166 `MOV` flagům v [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf).

V `00:96F8` se nový lookup provede jen pokud `FD12.0=0`, `FD34.0=1`, `FD30.0=0` a `F6E8=0`. Pokud `FD12.0=1` nebo `FD34.0=0`, blok `9742` vynuluje F6E8 a clearuje `FD30.0`. Pokud je `FD30.0=1`, blok se přeskočí. Reset rutina `00:722A` také vynuluje F6E8 na `733E`; její volání jsou `08E00`, `1BB70`, `1BC2C` a `1BCF2`. Cesta `01:7580 → 00:96F8` je vidět v raw listing.

## Odpočet do callbacku `FD30.0`

`00:177EA` prochází druhou banku 12 word čítačů od `F6DE` a při nule přeskočí položku. Pro nenulovou hodnotu provede `SUB R9,#1`. Položka F6E8 je index 5 (`F6DE + 2×5`). Při přechodu na nulu se načte far callback z tabulky `0x85C4 + 4×index`; za předpokladu `DPP2=6` je to file offset `0x185D8`, jehož bajty jsou `F4 96 00 00` (offset `00:96F4`). `01:7FEC` provede `PUSH R5; PUSH R4; RETS`, tedy přepne řízení na uložený callback; `00:96F4` nastaví bit `FD30.0` a vrátí se. C166 `RETS` obnovuje `IP` a `CSP` ze system stacku podle [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf).

Taktovací cesta je podmíněná, ale v kódu doložená:

- Vektor `00:E8` obsahuje `FA 00 40 3A` a podle [Infineon C167CR User's Manual](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf) je to `CC26INT`.
- Startup `17D48–17D4C` volá `01:744E` a potom `01:7436`. Rutina `17436` začíná `D1 80` = `EXTR #1`; následující `E6 BA 5B 00` tedy cílí na ESFR `F174/CC26IC` (`F000 + 2×BA`). `CC26IC=0x005B` má `IE` bit 6 nastavený. Starý Perl výpis `EXTR #0` je zde chybný podle [ERRATA_DEKODERU_A_TABULEK.md](../RE_2026-10-24/ERRATA_DEKODERU_A_TABULEK.md).
- Raw `1A 93 0D 0F` na `1743C` je `BFLDH CCM6, data=0x0D, mask=0x0F`. Pole CC26 dostane `ACC26=1` a `CCMOD26=101b`, tedy compare mode 1 při alokaci na T8. Rutina také nastaví počáteční `CC26 (FE74) = T1 + 250`.
- `1744E–17472` zastaví a vynuluje T1/T8, nastaví `T8IC=0x75` a spustí T1/T8 s `T78CON` daty `0x43`, maskou `0x4F`: `T8R=1`, `T8M=0`, `T8I=3`, což dává T8 krok `64/fCPU`. ISR `00:3A40` na každém porovnání přičte k CC26 dalších `0xFA` (250 T8 počtů).
- ISR `3AA2–3AB2` inkrementuje `F85F`, dokud hodnota nedosáhne 4; pak nastaví `FD4C.5` a vynuluje F85F. V ustáleném cyklu 0→1→2→3→4→0 je to jeden příznak na každých pět CC26 compare IRQ. Přímý zápis počáteční hodnoty F85F nebyl v nalezené cestě doložen, proto fáze prvního příznaku není určena. Scheduler `01:79C4` tento bit spotřebuje a zavolá `01:77EA`, takže plánovaný základní servisní krok je `5×250 = 1250` počtů T8.
- `F826` se inicializuje na 2 (`177D4`); na každém základním servisním kroku se sníží a při dosažení nuly se znovu nastaví na 2. Druhá counter banka se proto zpracuje jednou za dva kroky: ustáleně každých **2500 počtů T8 na jeden pokles F6E8**.

Délce F6E8 celých odpočítávacích kroků odpovídá `F6E8 × 2500` T8 počtů. Protože `F6E8=4×v`, jedna raw jednotka tabulky představuje **10 000 počtů T8 nominálního plánovaného zpoždění**. Při nominálním T8 kroku 4 µs (16 MHz CPU při děliči64) jde o 40 ms na raw jednotku; fáze načtení a obsluha scheduleru ovlivní skutečný interval:

| RPM uzel | 1216 | 2496 | 3200 | 4896 |
|---|---:|---:|---:|---:|
| own/OK raw | 128 | 128 | 160 | 180 |
| own/OK nominální zpoždění do `FD30.0` | 5,12 s | 5,12 s | 6,40 s | 7,20 s |
| AC raw | 88 | 96 | 120 | 135 |
| AC nominální zpoždění do `FD30.0` | 3,52 s | 3,84 s | 4,80 s | 5,40 s |

Tyto časy jsou plánované nominální zpoždění, ne měření wall clock. F6E8 se načte v neznámé fázi děliče F826; první pokles proto může být posunut o jeden základní servisní krok. `FD4C.5` je bit, nikoli fronta; pokud scheduler příznak nestihne obsloužit před dalším nastavením, zdrojové události mohou splynout. Absolutní čas navíc předpokládá aktivní 16MHz CPU scénář; přesný hardwarový takt nebyl změřen. Fyzický význam `FD30.0` ani případný následný akční člen není doložen, proto tyto časy nejsou přiřazeny konkrétnímu výstupu motoru.

Předchozí poznatek, že se číselný F6E8 v `96F8` používá jen jako nenulový test, byl neúplný: číselnou hodnotu spotřebovává nepřímo timerová banka `177EA` přes indexovaný pointer. Zůstává neznámé pouze fyzické použití callback bitu `FD30.0`.

## Evidence

- [Raw OK4326 disassembly](../RE_2026-10-22/disassembly/OK4326.disassembly.txt), callsites `17580`, `08E00`, `1BB70`, `1BC2C`, `1BCF2`, routines `96F8–981E` and `722A–737A`.
- [Cílený Ghidra výpis](fuel_factor_probe/targeted_listing.tsv), ranges `0177EA–01792F`, `0179C4`, `003A40–003AB5`, `017436–017473`, and `0096F4`.
- [Kompletní odpočítávací řetězec a 63 kotev](software_timers.md), [strojové výstupy](software_timers.json), [reprodukční ověření](../../04_Skripty/verify_software_timers_2026_11_05.py).
- [Popis os a hodnot 10D31](ac_changed_table_roles.md), [diagnostické jednotky osy](../RE_2026-11-03/axis_units.json).
