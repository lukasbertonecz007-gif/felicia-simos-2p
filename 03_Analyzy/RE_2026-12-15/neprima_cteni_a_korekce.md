# Nepřímá čtení, naučené hodnoty klapky a paliva

15. 12. 2026 · Simos 2P · čtyři EPROM a tři lokální soubory M93C56

**Nenašel se další spotřebitel kalibrace v pěti nenulových mezerách.** Všech 62 bajtů má ale doloženého čtenáře při sekvenční kontrole bloku. U F690 a E2CE se podařilo vyloučit několik konkrétních kandidátů. V EEPROM navíc navazují na pole klepání dva samostatně kontrolované záznamy klapky a paliva. V inventáři zůstává **172/184**.

[Reprodukční skript](../../04_Skripty/verify_engine_records_2026_12_15.py) · [Ověřené rozsahy a výpočty](neprima_cteni_a_korekce.json) · [Všech 12 otevřených adres](audit_zbyvajicich_adres.md) · [Převod offsetů M93C56](volba_125A6_a_adaptace.md)

## 1. Kdo přečte nepřiřazené bajty

`8F0C–8F10` vkládá do E234 masku 0x0084. Při splnění podmínky na `17A68` prochází program přes `17A90 → 17040 → 71B4`. Je-li `E234 & 0xC6` nenulové, `71BE` volá `16A5A`.

- `16BCE–16BF8` při vybrané větvi použije počáteční adresu ze dvou slov na `1816C`. `16C14–16C28` porovnává pracovní adresu E420/E422 s horní mezí z `18168`, včetně posledního bajtu.
- `16C2A–16C42` předá adresu přes R12/R13, na `16C36` zavolá `16C76` a posune ukazatel o jeden bajt. `16C78–16C7A` je skutečné čtení přes EXTS a registr. Hodnota se zpracuje do průběžného kontrolního součtu E238. Podle této cesty je rozsah `10000–125E9`.
- Tím je pokrytých všech 974 bajtů v mezerách včetně pěti nenulových úseků. V této funkci se nevybírá buňka podle provozní veličiny motoru. Z jejího průchodu nelze přiřadit rozměry, osu nebo kalibrační význam.
- Druhé volání `16B34` pracuje s mezemi od `18048`. Intervaly `00000–0DFFF`, `15000–17FFF` a `19000–1C563` minou zkoumané offsety EPROM i obě číselné adresy E2CE a F690.

## 2. Kontrola nepřímých adres F690 a E2CE

| Kandidát | Zjištění ve čtyřech obrazech |
|---|---|
| F690 od F652 | `06C0–06C2` vkládá do F87C hodnotu 3. `0792` a `0930` po zvýšení o jedna vracejí při hodnotě ≥4 nulu. Tím vzniká množina 0–3, ověřená pro všech 256 vstupů. `16E88–16EA6` používá F67E přímo, F680 a F681 přes `18128/18129`. Čtyři čtení `16F30/16F3E/16F66/16F74` jsou slova `F652 + 2×index`, nejvýše po F659. K dosažení F690 by byl potřeba index 31. |
| F690 jako součást operandu | Přímé shody `8DC6/169D8` jsou zápisy. Při hledání všech zarovnání a všech horních dvojic bitů vzniknou ještě `2E8B`, `6277` a `D143`. První dvě leží v instrukcích skoku, třetí spojuje konec instrukce `D140` a začátek `D144`. |
| E2CE od E292 | Rozdíl je 0x3C. `B0CE` uloží E292 do R8. V těle volajícího je další přímá práce s R8 až obnovení na `B240`. Do `B246` se na `B10C` předává R9, na této cestě E12A. `B24E` přepíše R8 argumentem. Samostatný `B262` uloží E292 do R9 a `B270` čte bajt s posunem 2, tedy E294. V prohledaných oblastech chybí `D4/F4/06` s posunem 0x3C i 0x3B pro překryv slovem. |
| E2CE přímo | V úplné referenci zůstává při vyhledání dolních 14 bitů v každém zarovnání jediná shoda `15990` v zápisu `1598E`. |
| Šest seznamů pro kopírování | `16D28–16D3C` přenáší jednotlivé bajty. `102B0/10328` mají nulové délky. `10404/1047C/104F4/1056C` mají v obou 4326 nulové délky, v AC4329 a 5WP4352 mají 38, 37, 35, 37 zdrojů. Ani jedna z obou adres mezi nimi není. [Dřívější kontrola seznamů](../RE_2026-11-04/ac_copy_lists_review.md) |

Na rozpoznaných hranicích instrukcí ve stejných třech oblastech jako při kontrole tabulek vychází 23 prefixů DC/D7 pro dočasnou volbu stránky nebo segmentu. Všechny se shodují včetně následujících instrukcí ve čtyřech obrazech. U přímých voleb stránky 3 nedopadá operand na žádnou z obou adres. U `7EB6–7EC8` jsou odvozené offsety 0x1000 a 0x1002 na stránce 7. Část adres přes registry stále závisí na běžícím programu. Tento průchod neprokazuje obecnou nepoužitelnost F690 či E2CE. U mnohonásobných volání nelze vyloučit libovolné přenášení a skládání ukazatelů.

## 3. Záznam klapky v M93C56 na offsetech 6E–7F

Pracovní buffer začíná E584. `8E60 → D96C` kontroluje 16 bajtů od E5F2 proti slovu E602. Při shodě přenese `D982–D996` šest slov u16 LE do E050 až E05A. Pět musí být nenulových. Třetí slovo E054 je bitová maska, jeho nula je v tomto testu přípustná. Operace na `5414/548A/561A/5768/57E2` nastavují bity 0 až 4. `5C92–5C9E` zvlášť propustí hodnoty 0 a 0x8000. Další dvě slova jdou z E5FE/E600 do E02C/E02E. Zpětný přenos do bufferu provede `DD78–DDB6` při FD1A.9 = 0.

| Hodnota | Offset | M93C56 bez popisu a „po startu“ | AC4329 |
|---|---|---:|---:|
| E050 → E032 | 6E | 808 | 821 |
| E052 → E07A | 70 | 875 | 887 |
| E054, stavová maska | 72 | 0 | 0 |
| E056 → E07C | 74 | 928 | 906 |
| E058 → E034 | 76 | 633 | 651 |
| E05A → E07E | 78 | 700 | 710 |
| E02C, E02E | 7A, 7C | 3 180, 3 180 | 1 140, 1 140 |
| Součet výpočet / soubor | 7E | 0366 / 0366 | 0385 / 0385 |

`DA0C–DA22` a `5C58–5C72` dají `E060 = low16(max(E07C−E07E,0) × 60)`. Slovo 60 je na `102AC`. Pro vzorky vychází **13 680** a **11 760**. `5C76–5C82` dosadí E07A do `5BA6`. Při těchto kladných rozdílech vychází `E05E = floor(E060 × (E07C−E07A) / (E07C−E07E))`. Tím nezávisle dostáváme **3 180** a **1 140**. Oba výpočty přesně vycházejí na obě uložená slova příslušného souboru.

`59D8–59EC` skutečně vytváří E02C a E02E dvěma oddělenými cestami z E03A přes `5B18` a z E03C přes `5BA6`. U první cesty na vstupu E032 vychází E05E. U druhé na vstupu E07A také vychází E05E. Shoda souborů s těmito body neurčuje, jaké byly živé vzorky při učení. Při E044 = 0 vyžaduje kontrola `5D04–5D36` obě absolutní odchylky menší než `ROM[10189] << 6 = 1024`. Už rovnost jde do větve s výsledkem E26C = 13. [Převod společné domény klapky](../RE_2026-11-05/throttle_controller.md)

## 4. Uložené korekce dávky na offsetech 80–85

`8E64 → DA80` kontroluje čtyři bajty E604–E607 proti slovu E608. Vzorce obou součtů i kontrolní hodnoty ve vzorcích souhlasí. `10149` je ve všech obrazech 0. První slovo projde do E13A při hodnotě včetně hranic 0x7FA2 až 0x805E, druhé do E142 při 0x6666 až 0xA666. Hodnota mimo meze se jednotlivě nahradí 0x8000. Chybný součet nebo `10149 = 1` vrátí obě na 0x8000. `DDBA–DDD8` ukládá obě hodnoty do pracovního bufferu a přepočítá součet.

| Vzorek | E13A z 80 | E142 z 82 | Součet výpočet / soubor na 84 |
|---|---|---|---|
| Bez popisu a „po startu“ | 800F (+15) | 9F50 | 017F / 017F |
| AC4329 | 7FF7 (−9) | 9F98 | 02AE / 02AE |

Všechny hodnoty projdou mezemi. Samostatný reset `B07E–B086` by vynuloval odchylku E142 při FD28.15 = 0. `5E46–5E50` má na zde uvažované startovací cestě `ROM[1004E] & 0x1C = 0`, takže bit nastaví. Tím je doložené, proč tato větev nemusí naučenou odchylku hned odstranit. Pozdější učení může obě hodnoty změnit.

**Model jednoho bodu se sériovými mapami.** Stejná cesta jako v [původním výpočtu](../RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md), 4 000 ot/min, MAP 92 kPa absolutně, klapka 80°, voda 80,25 °C, sání 30 °C a napětí 13,8 V. Pro porovnání měníme pouze E13A a E142. E146 držíme na 32768. Pro neoznačený vzorek a „po startu“ je použita sériová 4326 jako model, pro označený AC obraz 4329. V tomto bodě mají oba obrazy shodný neutrální výsledek.

| Modelované stavy | E144 / 4096 | E13E | E0E6 | F742 před dalšími případnými zásahy |
|---|---:|---:|---:|---:|
| Obě korekce 8000 | 1,00000 | 0 | 1 889 | 2 033 T1 |
| 800F a 9F50 | 1,12231 | +5 | 2 126 | 2 270 T1 |
| 7FF7 a 9F98 | 1,12329 | −3 | 2 118 | 2 262 T1 |

Při E253 ≥ 157 pracuje `B1E0–B1F8` s `E144 = (E142 >> 4) + (E146 >> 4)`. Při těchto otáčkách se E13E vypočte jako `trunc((E13A−32768) × 1400 / 4000)`. Pod teplotní hranicí přicházejí na řadu `10D87` a `10DA0`. Omezování, další složky a podmínky obnovení učení jsou v [auditované cestě vstřiku](../RE_2026-12-04/audit_navrat_plneho_zatizeni_a_davka.md).

Rozdíl 237 počtů mezi prvním a druhým řádkem vyvolala v modelu výhradně dvojice naučených hodnot. Z toho nelze určit aktuální RAM v autě, směs, technický stav motoru ani změnu výkonu. Původ souboru bez označení nelze dokázat podle shody kontrolního součtu.

## Reprodukce

Z kořene projektu spusť `python -B 04_Skripty/verify_engine_records_2026_12_15.py`. Skript ověřuje 47 shodných rozsahů, přímé instrukce a vybrané adresové výpočty. Ze tří místních M93C56 používá jen bajty `6E–85`. Všechny výpočty jsou offline a výstup obsahuje jen položky související s motorem.
