# Rozbor 50.TUN proti 4326 a 4329

Platný soubor `50.TUN` má 131 072 bajtů a identifikaci **5WP4352**. Při porovnání s úplným OK4326 se liší 424 bajtů, proti AC4329 171. Tabulka níže rozděluje všech **487 adres**, na kterých se liší alespoň jeden ze tří obrazů. Rozsah `00000–0FFFF` je ve všech třech shodný. Rozdíly nad ním leží v oblasti kalibrace a jejím CRC nebo v textu identifikace. [CSV všech 487 adres](50TUN_three_way_diff.csv) · [Strojový výstup](../RE_2026-11-04/TUN_lookup_comparison.json)

| Vztah mezi obrazy | Bajtů | Co se liší |
|---|---:|---|
| TUN se shoduje s 4329 | 316 | Čtyři kopírovací seznamy a devět neaktivních adres |
| TUN se shoduje s 4326 | 63 | 36 bajtů buněk, jeden bajt osy, 25 bajtů parametrů, jeden znak identifikace |
| TUN se liší od obou shodných sérií | 104 | 89 bajtů buněk v sedmi tabulkách, tři pevné parametry, 12 bajtů identifikace |
| Všechny tři hodnoty se liší | 4 | Dva znaky identifikace a dva bajty CRC |

Z porovnání plyne, že 50.TUN má kopírovací seznamy varianty 4329 a ve všech mapových buňkách, osách i pevných parametrech odlišujících série 4326 a 4329 používá hodnoty 4326. Vlastní změny 50.TUN tvoří samostatnou skupinu. Kalibrační CRC souboru je `D54B`, podle programu počítané přes `10000–125E9`. [Rozpis 4326 proti 4329](ac_lookup_paths.md) · [Rozsah a výpočet CRC](../RE_2026-10-24/checksum_candidates.md)

## Vstřik a prahy

`11EAC` má 36 vyšších buněk v průsečíku šesti uzlů otáček **3168 / 3488 / 4000 / 4448 / 5216 / 5856 ot/min** a šesti uzlů absolutního tlaku **74 / 80 / 86 / 92 / 98 / 104 kPa**. V neutrálním referenčním stavu změna základní doby činí **1,97–12,65 %**. Největší rozdíl je při 5856 ot/min a 104 kPa, z 1889 na 2128 počtů T1. Rozdíl 239 počtů odpovídá nominálně **0,956 ms** při T1 = 4 µs. Skutečný výstup ovlivňují korekce aktivní za provozu. [CSV všech 36 buněk](50TUN_11EAC_neutral_delta.csv) · [Přesné podmínky neutrálního výpočtu](../RE_2026-11-04/fuel_factor_paths.md)

Křivka `10C50` mění devět uzlů od 2240 ot/min. Při ustáleném aktivním příspěvku `raw/256` roste jeho maximum z **8,9844 na 12,1094 procentního bodu** vůči neutrálnímu násobiteli. Nárůst o 3,125 procentního bodu platí pro samotný příspěvek křivky. [Větev a rampa](../RE_2026-11-04/fuel_factor_paths.md)

| Offset | 4326 a 4329 → 50.TUN | Podmíněný účinek v programu |
|---|---|---|
| `100DB` | 188 → 197, tedy 6016 → 6304 ot/min | `AEFC` nastaví výchozí F68E v této větvi. Při nezměněném pracovním prahu se FD16.15 nastaví od hodnoty F68E. |
| `100E1` | 194 → 198, tedy 6208 → 6336 ot/min | `AFB6` vyžaduje striktní překročení uvnitř větve E24E≥F68E. První vyhovující bin je 6240 → 6368 ot/min, výstupem je větev E3F8.1. |
| `10153` | 84 → 251, tedy 15 → 140,25 °C na škále E254 | `7A54` porovnává teplotu nasávaného vzduchu. První vyhovující bin je 15,75 → 141 °C. Při splnění i dalších podmínek pokračuje k zápisu F724. |

Pracovní F68E může být nastaven jinými stavovými větvemi. Účinek prahů na konkrétním běžícím motoru a dosažitelnost vstupů E254 v daném režimu zůstávají otevřené. [Větve F68E a hystereze](../RE_2026-11-04/rpm_limiter_candidates.md) · [Škála E254](../RE_2026-11-03/VYSLEDEK_ROZBORU.md)

## Regulace klepání

`A2E0–A2EC` kopíruje otáčky E24E a tlak E258 do E2E1/E2E2. Další kód aktualizuje tato pracovní pole až po překročení prahů odchylky. Čtyři níže uvedené lookupy volí diskrétní biny. Výstupy vstupují do adaptace klepání, jejíž korekce jsou známé ze skupin 015/016. Přímý převod těchto čtyř tabulek na stupně před HÚ zůstává otevřený. [Diagnostické vazby](../RE_2026-11-04/diagnostic_retard_chain.md)

| Tabulka | Doložené použití | Změna v 50.TUN |
|---|---|---|
| `10DC1`, 16 × u8 | C532 na `A40E` vybere E2DF. `A7AC` a `A956` ho použijí jako `−256 × raw` ve vybraných korekcích stavu E1F8. | Pět buněk 10→4. Před dalším omezením se jejich záporný příspěvek zmenší o 1536 interních jednotek. |
| `10DD1`, 16 × u8 | C532 na `A41A` vybere E2E0. `A7A2` ho v druhé větvi převádí stejně. | Poslední čtyři buňky 11 / 12 / 12 / 13 → 8 / 8 / 8 / 8. |
| `11950` a `11990`, každá 16 × 4 u8 | C54A vybírá podle E2E1/E2E2. První matice pro F680=0/2, druhá pro 1/3. `A83C–A842` násobí interní mez výsledkem a dělí 32 před dalšími korekcemi a uložením do E2F0. | V obou poslední dva řádky 4704 a 5408 ot/min. Ve všech čtyřech sloupcích +2, respektive +3. |
| `11DA8`, 16 × u16 | C53E na `A758` používá první index F66F podle otáček E2E1. Na `A7E4` se výsledek přičítá k E1F8 v jedné větvi. Na `A8B2–A8B8` slouží jako mez rozdílu. | Šest bodů 60 / 60 / 60 / 60 / 60 / 50 → 56 / 70 / 78 / 105 / 137 / 137. |

Pro `11DA8` volání C4E0 předem připraví i druhou osu. Samotný C53E adresuje hodnotu jako `base + 2*F66F`, takže tento lookup má 16 u16 buněk v rozsahu `11DA8–11DC7`. Výsledek každého kroku závisí na stavu regulátoru a dalších mezích. [Bajty, osy a 13 společných instrukčních kotev](tun_knock_paths.json) · [Ověřovací skript](../../04_Skripty/verify_tun_knock_paths_2026_11_05.py) · [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

V porovnaných obrazech má hlavní fázová tabulka `111BA` stejné hodnoty. Rozdíly v regulaci klepání jsou ve výše uvedených pomocných tabulkách. Absolutní vztah snímané hrany k horní úvrati je dál otevřený. Vhodnost konkrétní kalibrace pro auto, AFR a účinek na výkon vyžadují údaje z provozu.
