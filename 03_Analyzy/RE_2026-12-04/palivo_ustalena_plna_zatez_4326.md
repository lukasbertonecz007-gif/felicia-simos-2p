# Od mapy 11EAC k povelu vstřiku při ustálené plné zátěži

5. 12. 2026. **Sériové 5WP4326, zahřátý motor, ustáleně otevřená klapka.** Níže je jedna doložená běžná cesta programu od výběru tabulek po zápis termínu do compare. Inventář zůstává na **171/184**. [Aktuální inventář](../RE_2026-12-03/prehled_inventury.md) · [Raw kontroly a model ve čtyřech obrazech](plne_zatizeni_navrat_davka_raw.json) · [Reprodukční skript](../../04_Skripty/verify_full_load_exit_fuel_2026_12_04.py)

## Podmínky výběru

Při zpracování nové polohy klapky volá událost `11` přes `151B4–151DE` kontrolu `CAB8`. Ta vyžaduje otevřenou klapku `FD34.0=0`, `FD36.15=0`, hrubé otáčky `E24E≥31` (od 992 ot/min), vodu `E253≥104` (od 30 °C) a úhel nejméně **74,5° do 5215 ot/min** nebo **72° od 5216 ot/min** podle `10CE0`. MAP v kvalifikaci nefiguruje. Při běžném vstupu s volnými západkami založí `CB3C` čítač F726 na 1. První následný krok jeho banky vyvolá `18658→CBFC`, který nastaví `FD16.10`. Zvláštní otáčkové a časové okno používá 110 kroků v téže bance. Podmínky návratu a zachování čítače jsou v podrobném auditu. [Kvalifikace, historie a časovače](audit_navrat_plneho_zatizeni_a_davka.md)

V této trase platí `FD12.1=0`, `FD12.2=0` a `FD16&7=3`. Otevřená klapka při průchodu `D0A2–D0A6` maže `FD2E.11`, takže `11EAC` čte přímo MAP E258. `FD2E.1=0` je další podmínka použití přídavku a stav plné zátěže ji sám nevynucuje. Zápisy na `9B94` a `9F32` ji mohou vymazat. Pokud je `FD2E.1=1`, `456C` zvolí místo E0FE tabulku `10D6B`, která dává ve všech sériových bodech nulový příspěvek. Událost `11` připraví základ, rampu a počáteční E0EC v `4110/482C`. Pozdější událost `13→4442` použije mezivýsledky při obsloužení v pořadí FIFO. [Původ MAP a výběr os](audit_castecne_zatizeni.md) · [Pořadí událostí a složení násobitele](../RE_2026-11-04/fuel_factor_paths.md)

## Pořadí výpočtu

| Krok | Instrukce a jednotka |
|---|---|
| Základ `11EAC → E0EE → E0F0` | `41A6–41E8` interpoluje matici 16×16 u16 LE podle E002 v ot/min a E258 v 0,5 kPa absolutního tlaku na krok. `E0F0=satU(floor(E0EE×E291/128))`. E291 je bezrozměrná teplotní korekce odvozená z předchozí E0F0, E254, rozdílu teplot a tabulek `1104A/114D4`. Hodnota E0EE odpovídá počtům T1 v doložené neutrální referenci. |
| Přídavek `10C50 → E0FE` | `4266–42D2` při `FD16.10=1` interpoluje 16-bodovou u8 křivku na otáčkové ose `1099A`. Sériové `v=23` určí cíl `16×v=368`. E0FE se mění nejvýš o 82 na provedení, z nuly do cíle po pěti průchodech. `45A2–45B0` přidá `floor(E0FE/2)` do čitatele násobitele. Po ustálení jde o **+23/256**, tedy **+8,984375 procentního bodu** do násobitele. |
| Násobná a aditivní adaptace | `B4BE–B4C4` zavolá `BDF4` před branou plné zátěže na `B5FE`. V zahřáté větvi se znaménková odchylka E13A od `0x8000` přepočte faktorem `1400/E002`, s celočíselným uříznutím směrem k nule a s mezemi `BDF4`. Při aktivním bitu plné zátěže se přes `B138` přeskočí živý regulační krok a aktualizace naučených E13A/E142. Již vypočtený E13E dál vstupuje do dávky. Pro regulační objekt E12A spočítá `B1C4–B1F8` při `E253≥157` `E146=satU(E130+E1B2−32768)` a `E144=(E142>>4)+(E146>>4)`. Zbytkový E130 nebo E1B2 může stále přispět. |
| `E0F0 → A → E0E6` | `45B4–45D2` nejprve použije `E144/4096` a pak přičte E13E ve stejných interních počtech jako základ. `45E8` teprve poté použije `G/2048`. K výsledku přičte podepsaný součet `E100+E10C`, škáluje `F69C/128` a od `461E` uplatní spodní mez **288 počtů**. |
| `E0E6 → E0E8 → F742 → CC3/CC0` | `ROM[10194]=0` ruší rozdílový člen, proto `E0E8=E0E6`. `46AA–46B2` přičte `F746=8×v11052(E252)` v počtech T1. Běžný producent napěťového členu je událost `08` přes `18686→7C54`. Při `FD12.1=FD12.2=0` větev `46C6–474E` F742 nepřepíše. Když výstupní brány povolí zápis, `204A–206C` a `2288–22AA` zapíší termín `(T1+F742) mod 65536` přímo do CC3 nebo CC0. Při povoleném přídavku F756 používají místo F742 saturační součet obou hodnot. |

`satU(x)` omezuje výsledek na 0–65535 a `satS(x)` na −32768 až 32767. S výsledky lookupů `v11448` a `v112BA` platí pro tuto trasu:

```text
q = floor(v11448(E25A,E258) × v112BA(E24E) / 256)
G0 = satU(satU(floor(E0EC_setup/2) + E0F2) + 8×q)
G = satU(G0 + floor(E0FE/2))
A = satU(satU(floor(E0F0×E144/4096)) + s16(E13E))
D = satU(satU(floor(A×G/2048)) + satS(E100+E10C))
E0E8 = max(288, satU(floor(D×F69C/128)))
F742 = satU(E0E8 + F746)
```

`E0EC_setup=4096` platí při `FD36.6=0` a `FD16.4=0`. Jeho polovina dává neutrální základ G=2048 před přídavky. E0F2 je samostatný člen z historie. E100 a E10C mohou po přechodu dobíhat. Spodní mez pochází z `ROM[10226]`. Test `0x7FFF` v compare řídí kontrolu zmeškaného termínu a nepředstavuje další limit délky. [Teplotní korekce E291](audit_kalibraci.md) · [Historie a přechodové členy](audit_121d8_a_historie.md) · [Časovač, napěťová křivka a korekce](../RE_2026-11-04/injection_timer_domain.md)

## Jeden modelový průchod z ROM 5WP4326

Vstupy jsou **4000 ot/min, MAP 92 kPa absolutně, klapka 80°, voda 80,25 °C, sání 30 °C, 13,8 V**. Model používá přímý MAP, E25A=184 raw, uložené E142=`0x8800` a E13A=`0x805E`, neutrální E130 a E1B2, a nulové E0F2/E100/E10C. F69C bere hodnotu **128** z `ROM[1009B]` při příslušné konfigurační větvi `5F74–5F80`. Počítá s doběhlou rampou, povoleným compare a bez přídavku F756. Jde o výpočet modelu se zadanými stavy, žádný snímek běžící ECU.

| Mezivýsledek | Výpočet |
|---|---|
| `E0EE=1898` | Přesný uzel `11EAC` na 4000 ot/min a 92 kPa. |
| `E291=117`, `E0F0=1734` | Při ustálené předchozí E0F0=1734 dává E1EE=846, lookupy `1104A=128` a `114D4=28` dají E122=132. Hlavní základ se násobí `117/128`. Další průchod vrátí stejnou E0F0. |
| `E144=4224`, `E13E=32`, `A=1820` | Násobná adaptace dává `floor(1734×4224/4096)=1788`. Poté se přičte `floor(94×1400/4000)=32`. |
| `G=2232`, `E0E8=1983` | `10C50=23` přidá 184 k neutrálnímu 2048. `11448=0` v tomto modelovém bodě, proto q=0 i při `112BA=211`. `floor(1820×2232/2048)=1983`. Minimum 288 se neuplatní. |
| **`F742=2127 T1`** | `11052=18` přidá 144 počtů. Při zadaném čtení `T1=0xFF00` vyjde compare **`0x074F`**. Počet 2127 znamená **8,508 ms nominálně při 4 µs/T1**. |

## Původ důkazů a hranice offline závěru

Vlastní 5WP4326 přímo obsahuje osy a buňky, lookup `11EAC` na `41A6–41E8`, rampu `10C50`, přepočet naučených složek, konečné zápisy E0E8/F742 a obě compare větve. Vstup do teplotního přepočtu `4110–413F`, první část tlakové korekce `4508–453F` a konečné škálování s minimem uvnitř `4600–463F` mají ve vlastním obrazu FF mezery. Tyto instrukce dokládají shodně OK4326, AC4329 a 5WP4352. Model i audit oddělují společný kód od kalibračních dat konkrétního obrazu.

- **Navazující offline kontrola je hotová.** Sousední lookupy mají doložené meze a úseky `10D2D`, `10D79` a `11DC8` nezasahují. Další doložený funkční čtenář nepřibyl. Výsledek nemění zde ověřený výpočet. [Hranice čtení a zbývající důkazy](audit_neprirazenych_cteni_4326.md)
- **Nový podklad nebo fyzické měření.** K ověření referenčně doplněných instrukcí přímo ve vlastním čipu je potřeba úplnější čtení. Běžící RAM stavy, skutečný periodický krok T1 a elektrický pulz vstřikovače vyžadují provozní záznam nebo měření. Pro `111BA` dále chybí vazba zachycené hrany a skutečné jiskry k HÚ. Množství paliva, AFR a výkon z uvedeného příkladu určit nelze. [Otevřené adresy a zbývající důkazy](audit_zbyvajici_cteni.md) · [Reference HÚ](../RE_2026-12-03/absolutni_predstih.md)
