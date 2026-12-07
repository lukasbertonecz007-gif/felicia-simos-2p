# Výsledek rozboru stávajících dumpů

Nálezy 3. 11. 2026, souhrn dokončený 4. 11. 2026. **Další čtení čipu není podmínkou tohoto reverse engineeringu.** Úplné obrazy OK4326 a AC4329 obsahují společný program. Jeho kalibrační data a zachované instrukce se porovnávají s vlastním standardním 4326; vlastní BIN s FF se neopravuje.

> Další nálezy 4. 11.: vazba korekcí na diagnostiku klepání, třináctá diskrétní tabulka, kvantování fáze a nová rodina lookup helperů jsou v [aktuálním pokračování](../RE_2026-11-04/VYSLEDEK_4_11.md).

## Co je nově doložené

### Diagnostika propojuje RAM s pojmenovanými veličinami

Příkazový dispatcher `01:909E` vede do desetipolového bloku skupiny 000 a do očíslovaných skupin 004/005. Kód přímo propojuje RAM s poli dílenské příručky. **33 raw kontrol těchto instrukcí prošlo ve vlastním 4326, OK4326 a AC4329.**

| RAM | Veličina a převod |
|---|---|
| `E002` | Vnitřní otáčková hodnota pro osy, RPM. V běžném rozsahu vzniká `E24E = E002 >> 5`. |
| `E24E` | Diagnostické otáčky: `raw × 32` 1/min; při vysoké hodnotě se byte saturuje. |
| `E252` | Napětí baterie: `raw × 0,1 V`; dokumentovaný rozsah 128–144 → 12,8–14,4 V. |
| `E253` | Teplota chladicí kapaliny: konvence `raw × 0,75 − 48 °C`, mezní hodnoty v manuálu jsou zaokrouhlené. |
| `E254` | Teplota sání: `raw × 0,75 − 48 °C`; 84–144 → 15–60 °C. |
| `E258` | Absolutní tlak v sání: `raw × 0,5 kPa`; 60–110 → 30–55 kPa. |
| `E0E8` | Zdroj diagnostické doby vstřiku. Skupina 000 posílá `E0E8 >> 8`, skupina 004 `min(255, floor(E0E8/25))`. |

Důležitá oprava interpretace příručky: vodicí čáry na straně 01-20 určují **pole 1 = teplota sání, pole 9 = vstřik, pole 10 = otáčky**. Pořadí řádků OCR by číslování obrátilo. Byl ověřen originální obraz stránky. Skupina 005 má pořadí RPM, napětí, chladicí kapalina, sání, přesně jako v kódu.

Firmware zde sestavuje bloky `F4` s raw hodnotami. Hledání pouze obecného formátu `E7` se třemi byty na veličinu bylo příliš úzké. [Příkazové větve a všechna pole](diagnostic_value_chain.md), [kontrola bajtů](diagnostic_bindings.json), [strana 01-20](manual_pages/groups-26.png), [strana 01-21](manual_pages/groups-27.png).

### Hlavní tabulka 0x11EAC vstupuje do výpočtu vstřikovací doby

Je to **16×16 u16 little-endian**:

- Řádky: uzly **448 až 5856 RPM**, osa `0x1099A`, vstup `E002`.
- Sloupce v normální větvi: **14 až 104 kPa absolutního tlaku**, osa `0x107A1`, raw uzly 28–208, vstup `E258`.
- Větev `FD2E.11` používá místo `E258` proměnnou `E01B`; její přesná tvorba zde není samostatně uzavřená.

Výsledek jde do `E0EE`, přes koeficient do `E0F0` a přes další korekce do `E0E6/E0E8`. `E0E8` má výše doložené přiřazení k době vstřiku. To dokládá **základ vstřikovacího výpočtu podle RPM a tlaku** v úplném společném programu. Tabulka i osy jsou ve vlastním dumpu přítomné a stejné jako v referencích.

Buňka není automaticky konečná doba otevření ventilu: za lookupem jsou další násobné a aditivní korekce. Absolutní měřítko samotných buněk proto raw katalog nepřepisuje bez výhrad na ms.

### Další struktury a jejich vstupy

| Offset | Struktura | Doložená návaznost |
|---|---|---|
| `0x11052` | 8×u8 | Napětí baterie, osa **4,9–15,3 V**. Výsledek `×8` jde do `F746` a přičítá se k časovacím hodnotám. |
| `0x1104A` | 8×u8 | Teplota sání; výsledek s offsetem 128 ovlivňuje korekci vstřikovacího základu. |
| `0x114D4` | 8×8 u8 | Mezivýsledek `E1EE` a absolutní rozdíl teplot `E28D`; první osa zůstává raw. |
| `0x11E9C` | 8×u16 LE | Teplota chladicí kapaliny; alternativní větev vstřikovacího základu. |
| `0x10C33` | 16×u8 | Převod zpracované ADC hodnoty na teplotní byte sání. |
| `0x10E7C` | 16×u8 | Převod 10bitové ADC hodnoty na teplotní byte chladicí kapaliny. |

Čtyři nové lookup cesty a helper `C11A` byly cíleně dekódované i z vlastního Ghidra projektu; **73 exportovaných řádků odpovídá původnímu BIN**. Ghidra byla v režimu read-only, přesto změnila podpůrná zálohová metadata projektu; vstupní BIN zůstal stejný. [Výpočty a šest tabulek](aux_corrections.md), [kontrola raw exportu](ghidra_aux_probe/raw_compare.json), [záznam běhu](ghidra_aux_probe/run_record.json).

### Tabulka 0x111BA pokračuje do fázového řízení

Je to **16×16 u8**, rovněž se vstupy RPM a absolutní tlak. Nově doložená cesta pokračuje přes `E2C4/E2C5`, čtyři sloty `F872–F875`, jejich nepřímé čtení v `CC25INT` a další časovací stavy. Nejde o starý chybný popisek T3: nyní jsou použité skutečné vektory a registry CAPCOM.

Pro jeden z navazujících raw bloků prošla nezávislá kontrola **10 240 případů**:

```text
A = 255 - R6
F776 = ceil(D / 2)
Q = floor((A*D + 256) / 512)
F76E = (F776 - Q) mod 65536
```

Je doložený konkrétní fázový zlomek periodové hodnoty D. **Absolutní převod tabulky na ° před HÚ ještě není uzavřený**: potřebuje správný referenční bod a příslušnou stavovou větev. Geometrie z příručky VW 1.0 AHT není automaticky přenesená na Felicii 1.3. [Aritmetická kontrola](phase_fraction_checks.md), [výstupní cesta](angle_chain.md), [rozlišení primárních zdrojů geometrie](crank_geometry_sources.md).

Pokračování 4. 11. ověřilo směr účinku a kvantování zpracovaného bajtu: krok navazujícího intervalu je `floor(D/512)` nebo `ceil(D/512)`, před dalšími omezeními. Prošlo 1 530 sousedních porovnání a 306 syntetických variant. [Samostatný rozbor citlivosti a přesné meze interpretace](../RE_2026-11-04/phase_sensitivity.md).

### Nominální čas má oporu v programu a příručce

Byte vstřiku `E0E8 >> 8` odpovídá podle příručky přibližně 1,02 ms na jednotku. To je konzistentní s nominálním krokem přibližně **4 µs**, kdy 256 kroků tvoří 1,024 ms. Nastavení T1 na `fCPU/64` by tomu odpovídalo při 16MHz CPU; dělení `E0E8` číslem 25 by dávalo krok 0,1 ms.

To je **nominální inference**, nikoli měření frekvence nebo čtení `RP0H`. V JSON je označená `NOMINAL_INFERENCE`. Otáčková cesta má konkrétní koeficient 7 500 000 a samostatně doložený převod do `E24E`: [rpm_chain.md](rpm_chain.md).

## Výstupní soubory

- [Raw katalog: 12 struktur, 692 buněk, osy a porovnání obrazů](raw_map_catalog.json).
- [Stručný seznam tabulek v CSV](simplemaps_summary.csv).
- [17 os s fyzikálními popisky a přepočítanými uzly](axis_units.csv), [stejná evidence v JSON](axis_units.json).
- [Diagnostické vazby a převody RAM](diagnostic_bindings.json).
- [Původ zdrojů a rozlišení FF / společného referenčního kódu](source_provenance.md).

Katalog prošel 36 kontrolami tabulek a 51 kontrolami os proti třem BINům. `C11A` prošel 10 210 softwarovými případy. Ověřují se bajty a uvedená matematika, nikoli chování motoru. Nevznikl upravený BIN a nebyl ovládán programátor ani ECU. FF zůstává samostatnou otázkou čtení/skutečného obrazu; nezablokovalo toto pokračování analýzy.
