# Role čtyř tabulek odlišných v AC4329

Datum: 4. 11. 2026. Offline statické porovnání vlastního 5WP4326, referenčního OK4326 a AC4329. Původní BIN, EEPROM a ECU nebyly měněny; žádný hardware nebyl připojen.

Tento přehled popisuje první čtyři přiřazené tabulky. Další rozbor našel tři odlišné tabulky a změnu osy palivové matice. [Aktuální úplný rozpis](../RE_2026-11-05/ac_lookup_paths.md)

## Shrnutí

| Tabulka | Osy a vstupy | Raw výstup | Instrukčně doložené použití | Otevřená otázka |
|---|---|---|---|---|
| `0x10D31` (4×u8) | `E24E`, RPM/32; uzly 1216, 2496, 3200, 4896 ot/min | own/OK `80 80 A0 B4`; AC `58 60 78 87` | Výsledek×4 plní softwarový čítačF6E8; nepřímá bankaF6DE[5] odpočítává po2500počtechT8, callback96F4 nastavíFD30.0. | Fyzický účelFD30.0 zůstává otevřený; časovačová jednotka je nově doložená. |
| `0x10D35` (3×8 u8) | `E002` raw RPM `[208,420,890]` × `E253` coolant | 24 raw buněk; 11 se liší v AC. | Podmíněný gain interního požadavku klapkyE09A; přesE09C/E094 a11E5C vede doúhlového cíleE028/E024 aPWMvětve. | Fyzikální jednotka vstupuE09A a názvy režimových bitů zůstávají otevřené; role v požadavku klapky je doložená. |
| `0x11570` (4×4 u8) | `E002` raw RPM `[1152,1400,2800,4000]` × `E253` `[−9.75,9.75,30,60] °C` | 16 raw buněk; 9 se liší v AC. | Výsledek `u8−128` se přičte k `R6`; větev pokračuje přes `E1E4` do `00:8836`. | Fyzikální jednotka a přesný účel buňky nejsou potvrzené. |
| `0x1151A` (6×u8; doplněno 5. 11.) | `E253`, −30 / −15 / 0 / 20,25 / 39,75 / 80,25 °C | own/OK `102 64 49 27 17 0`; AC `102 64 48 25 14 0` | ×256 do E08C při FD18.15=0; používá se v požadavku klapky při `FD18 & 0x50 = 0`. | Interní složka požadavku; změna fyzického úhlu se z ní přímo neodvodí. [Nové ověření](../RE_2026-11-05/aux_throttle_tables.md). |

Osy a měřítka vstupů vycházejí z [axis_units.json](../RE_2026-11-03/axis_units.json), [rpm_chain.md](../RE_2026-11-03/rpm_chain.md) a [diagnostic_value_chain.md](../RE_2026-11-03/diagnostic_value_chain.md). U všech tabulek jsou osy stejné v own/OK/AC; změnily se hodnoty. Samotný rozdíl mezi AC a standardem nedokazuje funkci klimatizace.

## Raw hodnoty a rozdíly

Raw bajty byly znovu přečteny přímo ze všech tří 128 KiB obrazů; katalogové SHA datových oblastí jsou v [combined_lookup_objects.json](combined_lookup_objects.json).

| Tabulka | own 5WP4326 = OK4326 | AC4329 | Změněné indexy own/OK → AC |
|---|---|---|---|
| `0x10D31–0x10D34` | `80 80 A0 B4` | `58 60 78 87` | `0,1,2,3` (4/4) |
| `0x10D35–0x10D4C` | `FF FF FF C0 C0 A0 B3 C0 / FF FF FF C0 C0 6D 7A 80 / FF FF FF 6D 61 51 4D 4D` | `FF FF FF FF FF FF E0 C0 / FF FF FF ED DA C0 8D 80 / FF FF FF A0 73 5A 4D 4D` | `3,4,5,6,11,12,13,14,19,20,21` (11/24) |
| `0x11570–0x1157F` | `80 80 7E 6C / 6A 6A 66 55 / 55 55 55 30 / 49 47 47 1C` | `80 7D 75 67 / 68 64 5A 49 / 55 55 4D 2E / 49 47 47 1C` | `1,2,3,4,5,6,7,10,11` (9/16) |

`FF` v `0x10D35` jsou tabulkové buňky uvnitř ověřeného rozsahu, ne chybějící instrukce. Prozkoumané kódové úseky `0x086FA–0x08711`, `0x09408–0x0942F`, `0x0971E–0x09747`, `0x0A060–0x0A1C3` a `0x156FC–0x157FF` jsou v own/OK/AC byte-for-byte shodné; own v nich nemá FF blok.

## `0x10D31` → `F6E8`

Osa na `0x10652` je raw `04 26 4E 64 99`: u8 count 4, uzly `E24E=[38,78,100,153]`. V běžném diagnostickém rozsahu `E24E=RPM/32`, což dává `[1216,2496,3200,4896]` ot/min. Při běžném `DPP0=4` odpovídá logický ukazatel `0x0D31` file offsetu `0x10D31`; tento převod zůstává podmíněný DPP stavem.

OK4326 listing dekóduje callsite:

| Offset | Instrukce | Důkaz |
|---:|---|---|
| `0x9730` | `MOV R12,#0x0D31` | Vybere tabulku. |
| `0x9734` | `CALLS 01:C3A8` | Interpolující 1D u8 lookup helper. |
| `0x9738–0x973A` | `MOVBZ R4,RL4; SHL R4,#2` | Nuluje horní byte výsledku a násobí hodnotu čtyřmi. |
| `0x973C` | `MOV 0xF6E8,R4` | Přímý RAM výstup. |

**Aktualizace5.11.:** cílený výpis už potvrzuje MOVR4,F6E8 na971E a navazující nenulový test. Nově dohledaná nepřímá banka177EA odpočítává F6DE+2*i, takže F6E8 je index5 a po vypršení volá96F4. Jednotka je4čítačové kroky na raw, každý po2500počtechT8; nominálně40ms/raw přiT8=4µs. Fyzický účel navazujícíhoFD30.0 zůstává otevřený. [Celá cesta a meze taktu](software_timers.md).

## `0x10D35` → `E09C` → následné korekce

Osa řádků `0x109E0` má raw `03 00 D0 00 A4 01 7A 03`: u16 count 3 a `E002` uzly `[208,420,890]` RPM. Osa sloupců `0x10661` má `08 18 2C 40 5B 75 90 B1 D3`: u8 count 8 a `E253` uzly `[24,44,64,91,117,144,177,211]`, přibližně `[−30,−15,0,20.25,39.75,60,84.75,110.25] °C` podle diagnostické škály.

| Offset | Raw dekódování | Význam |
|---:|---|---|
| `0x9408` | `MOV R12,#0x0D35` | Ukazatel na matici. |
| `0x940C` | `CALLS 01:C3DE` | Interpolující u8 2D lookup. |
| `0x9410–0x9412` | `MOVBZ R13,RL4; SHL R13,#8` | Uvede tabulkový byte do horního byte argumentu. |
| `0x9414–0x9418` | `MOV R12,E09A; CALLS 01:C0BC` | Předá škálovaný byte a `E09A` do helperu. C0BC listing dekóduje `MULU R4,R13`, pak čtení `FE0E/FE0C`. |
| `0x941C–0x9422` | Dvojí zápis výsledku do `E09C`, s `ROL R4,#2` mezi nimi | Přímý mezivýstup. |

Další dekódovaný kód čte `E09C`, kombinuje jej přes `01:BF6A` s `E086`, ukládá `E094` a zpracovává další korekce směrem k `E098`. Přesná tabulková transformace je:

```text
q = floor(E09A × v / 256)      ; C0BC vrátí horní word MULU(E09A, v<<8)
E09C = min(65535, 4 × q)       ; ROL #2, pak kontrola původních horních 2 bitů
```

Přibližný gain tabulkového byte je `v/64`. Při v=64 se E09A zaokrouhlí dolů na násobek4, takže nejde o bitově přesnou identitu. E09A má nyní doloženou roli složky požadavku klapky; jeho fyzikální velikostní jednotka zůstává neurčená. Samotné AC změněné buňky nedokazují přepínání tabulky klimatizačním spínačem.

**Doplnění5.11.:** nová sonda sledovala E09A/E094 až do úhlového požadavku a ovladače klapky. Matice je v popsané cestě aktivní přiFD4C.4 a alespoň jednom zFD12.0/.1; při obou nulových bitech je E09C=E09A. [Celá větev a přesné podmínky](../RE_2026-11-05/idle_gain_10D35_e09a_chain_2026-11-05.md), [programované úhlové jednotky a PWM](../RE_2026-11-05/throttle_controller.md). Fyzikální velikost vstupuE09A se tím ještě neurčuje.

## `0x11570` → signed přírůstek do `R6`

Osa RPM na `0x10B18` je `04 00 80 04 78 05 F0 0A A0 0F`: u16 count 4 a `E002` uzly `[1152,1400,2800,4000]`. Osa coolant `0x1065C` je `[51,77,104,144]`, tj. přibližně `[−9.75,9.75,30,60] °C`.

| Offset | Raw dekódování | Výsledek |
|---:|---|---|
| `0x86FA–0x86FE` | `MOV R12,#0x1570; CALLS 01:C3DE` | Lookup `0x11570`. |
| `0x8702–0x8710` | `MOVBZ R4,RL4; MOV E1DE,R4; MOV R4,E1DE; SUB R4,#0x80; ADD R6,R4` | Přičte k `R6` přesně `raw−128`. |
| `0x8742–0x8752` | Porovnání a oříznutí `R6` do byte rozsahu | Omezí výsledný stav. |
| `0x87D6–0x87DE` | `R6→R4; SHL #8; MOV E1E4,R4; CALLS 00:8836` | Vstup do stavové/phase větve popsané v [angle_chain.md](../RE_2026-11-03/angle_chain.md). |

Později v téže větvi se na `0x8762` čte `E0D0` pro porovnání s `E002`; `0x11570` však `E0D0` nezapisuje. Spojení s tímto idle limitem je jen podmínka průchodu ve sdíleném callbacku, ne důkaz, že tabulka stanovuje volnoběžný cíl.

## Oddělení od přímého volnoběžného cíle a A/C bitů

Samostatný doložený cíl volnoběhu skládá `E0D2/E0D8/E0DA/E0DC` do `E0E0`, rampuje `E0DE` a zapisuje `E0D0=E0DE>>2` na `0xA124`. `E0D0>>5` je diagnostická skupina 008, pole 2: požadované volnoběžné otáčky. Jeho tabulky a výběr jsou v [idle_targets.json](idle_targets.json); mezi přímými zdroji `E0D0` nejsou `0x10D31`, `0x10D35` ani `0x11570`.

Selector na `0xA064–0xA0A4` načte `FD18` a maskuje `0x0050`; hodnoty `00/40/10/50` vybírají `E0D2/D8/DA/DC`. Diagnostika váže `FD18.4` na group 019 field 3 (A/C stav) a `FD18.5` na field 4 (kompresor), ale číselná maska `0x0050` testuje bity 4 a 6. Bit 5/kompresor proto v tomto selectoru není; význam bitu 6 zůstává nepojmenovaný. Rozdíl tabulek nelze automaticky nazvat klimatizační korekcí.

### Podmíněný výchozí původ `FD18.15`

Raw kód `0x5DDE` čte logické ROM `0x004C/0x004D` do `E2BD/E2BE`. Při normálním `DPP0=4` jsou odpovídající file offsets `0x1004C/0x1004D`; ve všech třech BIN jsou bajty `07 80`. `0x5E24` testuje `E2BE&1` a volá `00:6032` s nulou nebo jedničkou. Raw helper `0x6032` při nulovém argumentu provede `E2BE &= 0xFE` a `BCLR` bitu 15 na `FD18`; při nenulovém argumentu `E2BE |= 1` a `BSET` bitu 15. Hodnota `0x80` má bit 0 nulový, takže pokud se tento loader provede, nastaví výchozí `FD18.15=0` a vybere warmup větev `11DE0/11DEC`. Další raw caller na `0xD6DA–0xD6DC` nastaví `R12=0` a znovu zavolá `00:6032`; pokud se provede, může bit 15 znovu smazat. Živé provedení těchto větví nebylo pozorováno.

Krátké raw kotvy (znovu čtené z OK4326; stejné bajty jsou v own/AC):

| Offset | Raw bajty | Výklad podle C166 formátu |
|---:|---|---|
| `0x5DDE` | `F3 F8 4C 00 F7 F8 BD E2` | Načte ROM `0x004C` do `RL4`, uloží byte do `E2BD`. |
| `0x5DE6` | `F3 FA 4D 00 F7 FA BE E2` | Načte ROM `0x004D`, uloží byte do `E2BE`. |
| `0x5E24` | `C2 F4 BE E2 68 41 3D 04 E0 0C DA 00 32 60 0D 03 E0 1C DA 00 32 60` | Testuje bit 0 `E2BE`; obě větve volají `00:6032` s nulou/jedničkou. |
| `0x6032` | `F0 4C 49 80 3D 06 E7 F8 FE 00 65 F8 BE E2 FE 0C DB 00 E1 18 75 F8 BE E2 FF 0C EF 14 6F 0F DB 00` | Nulová/nenulová větev aktualizuje `E2BE`, používá BCLR/BSET raw opcodes `FE 0C`/`FF 0C`, poté se vrací. Bitový offset je přepočten podle errata níže. |
| `0xD6DA` | `E0 0C DA 00 32 60` | Další raw volání helperu s `R12=0`. |

K tomuto závěru nepřebírám poškozený starý textový disassembly; rozhodující jsou uvedené bajty, C166 instrukční formáty a bitoff pravidlo.

Nízké bitové operandy se řídí [ERRATA_BIT_ADRESY.md](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md); starý Perl symbol `ADDRSEL1.15` není důkaz přístupu k periferii.

## Provenience a limity

| Obraz | SHA-256 |
|---|---|
| own 5WP4326 | `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06` |
| OK4326 | `C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7` |
| AC4329 | `5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056` |

Volající jsou ověřené v [OK4326 Ghidra listing](../RE_2026-10-22/ghidra_final/OK4326/listing.tsv). Nový cílený read-only probe na kopii OK4326 je v [idle_target_probe](idle_target_probe/targeted_listing.tsv); dekódoval `0xA060–0xA1C2` a `0x156FC–0x157FF` s vypnutou globální analýzou. BIN hash před/po zůstal stejný a hash původního project DB se shoduje s pracovním klonem před probe. Ghidra při běhu vypsala nefatální chybu logovacího XML kvůli Unicode cestě, ale návratový kód byl 0 a listing/status vznikly.

Závěry jsou statické. F6E8 má nově určenou softwarovou časovačovou jednotku podle výše uvedené aktualizace; fyzický významFD30.0 zůstává otevřený. JednotkyE09C aE1DE nejsou určené. Živé provedení větví ani motorový výstup se neměřily. File offsety ROM předpokládají běžný DPP0=4 a neprokazují elektrické adresování externí sběrnice.
