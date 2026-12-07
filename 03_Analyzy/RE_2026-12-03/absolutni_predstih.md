# Felicia Simos 2P a absolutní předstih

Přesné oddělení mapového povelu, slotové korekce a compare času ve čtyřech obrazech je v [navazujícím auditu](../RE_2026-12-04/audit_zazeh_od_mapy_k_compare.md).

3. 12. 2026. **Statický rozbor určuje, od které časové značky ECU počítá hranu každého pulzu. Přesná poloha této značky vůči mechanické horní úvrati zůstává otevřená.** Tovární schéma navíc umožnilo přiřadit dva výstupy na konektoru ke dvojicím válců. To dává konkrétní kontrolní body pro porovnání sériového signálu s výpočtem.

## Od snímače ke konci pulzu

1. Konfigurace na `1707C` nastaví CC15 na zachycení obou hran proti T1. Ustálený cyklus má šest stavů. Dva hlavní stavy ukládají značky ve `F7F4:F7F6` a `F7F8:F7FA`. Intervaly `D` odečítají střídavě jednu značku od druhé. Dva sousední intervaly proto dají čas od stejné fáze vzoru do jejího dalšího výskytu. Převod tohoto součtu na 360° předpokládá jeden takový cyklus na otáčku konkrétního setrvačníku. [Stavový cyklus CC15](../RE_2026-11-04/capture_state_chain.md)
2. CC25 si při vstupu do obsluhy na `2628–2630` zkopíruje poslední značku `F7C4` do `F77E`. `F77E` je reference v časovači a může odpovídat různým hranám podle fáze programu.
3. CC5 a CC4 začínají s výstupem v jedničce. První compare cíl vychází z `F77E+F76C` pro P2.5 a `F77E+F772` pro P2.4. V naplánované větvi přepne compare mode 1 pin dolů. Následující cíl vychází z `F77E+F76E` nebo `F77E+F774` a přepne ho nahoru. Pokud by druhý compare bod byl příliš blízko prvnímu, kód použije první bod plus předepsaný minimální odstup `F76A` nebo `F770`. Když termín už minul, rutina může pin přepnout softwarově. Větve s opakováním přičítají `F764` nebo `F762` přímo k předchozímu compare času. [Ověření instrukcí ve třech obrazech](spark_reference_rom_check.json) · [Časová doména a opakování](../RE_2026-11-05/phase_pulse_domain.md) · [Infineon CAPCOM](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf)

Tím je doložen směr běžných přechodů přímo na procesoru. Pro skutečný okamžik jiskry je třeba spojit pin se zapalovací lištou a určit, která hrana vypne proud cívky. Jiskra se časově váže na přerušení primárního proudu. [PicoScope, primární napětí a proud cívky](https://www.picoauto.com/library/automotive-guided-tests/ignition/distributor/AGT-399-primary-voltage-and-current/)

Tovární schéma Škoda **31/5**, vydání 11.96, ukazuje **ECU T28/71 → T4t/2 → válce I a IV** a **ECU T28/78 → T4t/3 → válce II a III**. Snímač otáček je v příručce Simos 2P na signálovém vývodu ECU 76. Vazba P2.4/P2.5 na jednotlivé konektorové vodiče zůstává k ověření měřením nebo trasováním desky. [Zkontrolovaný výřez schématu](skoda-schema-31-5.png) · [Tovární schéma, PDF s. 185](https://milos.wrp.cz/rock/felicia/schemata.pdf#page=185) · [Příručka Simos 2P, str. 28-5](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf)

## Proč oddělit korekci klepání od předstihu

V jedné společné větvi `AA64–AA94` po horním omezení na R8 ukládá program `E2E9[j] = R7 >> 8`. Stejný mezivýsledek současně vstupuje po další korekci do `E1F8[j]`. Přesný zápis této větve je `min(0x8000, (R7 + ((0x80 - E2DE) << 8)) & 0xFFFF)`. Přičtení probíhá v 16bitovém slově a horní mez je unsigned. Jeden krok horního bajtu odpovídá 256 krokům mezivýsledku, jeho dolní bajt se při zápisu diagnostického bytu zahodí. Na `ACF6–AD9A` firmware použije `E2E9[j] - 0x80` jako podepsanou korekci k základu E2C5 a přidá ještě další podmíněnou korekci. Doklad z diagnostických skupin 015/016 se tak týká korekce klepání. K převodu samotných slov E1F8 nebo mapy 111BA na absolutní předstih stále chybí fyzická reference. [Diagnostický řetězec](../RE_2026-11-04/diagnostic_retard_chain.md)

## Co může určit nulu

Tovární postup pro 135M/136M říká, jak usadit asymetrický výřez setrvačníku, když je válec 1 v HÚ. Nedává úhlový rozměr mezi konkrétní hranou a snímačem. Časové rozdíly v ECU se při stejném pootočení celého vzoru vůči HÚ nezmění. Další disassemblace těchto rozdílů proto sama o sobě nemůže dodat chybějící mechanický úhel. Údaj o 60° a 6° ze staršího Mono-Motronicu patří jiné konfiguraci. [Tovární orientace setrvačníku a rozsah důkazu](../RE_2026-11-04/primary_flywheel_geometry_135M_136M.md)

Pro sériový referenční záznam mají na stejné časové základně být tři stopy. První je signál snímače kliky, druhá náběh jiskry na známé dvojici válců a třetí fyzická značka HÚ stejné dvojice. Značka HÚ se určí podle mechanické polohy a sleduje například optickým snímačem značky řemenice. K identifikaci jiskry se použije odpovídající snímací sonda nebo proudová stopa zapalování. Užitečné jsou opakované otáčky při stabilní rychlosti. Úhel získaný lineární interpolací v čase předpokládá přibližně rovnoměrné otáčení v dané otáčce. Pro vyšší přesnost nebo při startování pomůže přímo úhlový snímač. [PicoScope, srovnání signálu kliky a zapalování](https://www.picoauto.com/library/automotive-guided-tests/system-tests/crankshaft-vs.-primary-ignition-timing/AGT-390-crankshaft-position-vs-primary-ignition/)

Skript ověří statické raw kotvy nebo zpracuje ručně označené události z oscilogramu. CSV používá čárku jako oddělovač, desetinnou tečku a čas v mikrosekundách. Dvě značky HÚ musejí být po sobě jdoucí přechody stejné mechanické značky vzdálené přesně jednu otáčku. Skript pro každou událost vrací podepsaný úhel vůči nejbližšímu výskytu téže mechanické značky v rozsahu od −180° do méně než +180°. Při odečítání úhlů poblíž hranice je třeba počítat s přechodem o 360°. Odpovídající dvojici válců a správný pulz musí určit samotný záznam. [Skript](../../04_Skripty/verify_spark_reference_2026_12_03.py)

```csv
tdc_prev_us,tdc_next_us,g28_us,spark_us
0,60000,50000,58000
```

Tento záměrně syntetický řádek při `--scope-csv cesta.csv` dává 1000 ot/min, hranu 60° před HÚ a jiskru 12° před HÚ. Při posunutí jiskry na 2000 µs vyjde −12°, tedy 12° po HÚ. Ověřený je výpočet a odmítnutí značky mimo vybranou otáčku. Čísla příkladu se nevztahují k motoru Felicia.

Jedním záznamem lze potvrdit skutečný předstih v zaznamenaném pracovním bodu. K převodu **celé mapy `111BA`** patří i ověření příslušné fázové větve a korekcí v dalších bodech. Její výstup se ve firmwaru upravuje, než se dostane do CC4/CC5. Pro zahájení ladění paliva je jako samostatný základ doložená matice `11EAC` a její převod v neutrálním referenčním stavu. Volbu změn paliva má opřít log skutečné lambdy, otáček a zatížení. [Fázové větve](../RE_2026-11-04/phase_slope_audit.md) · [Referenční výpočet paliva](../RE_2026-11-04/fuel_factor_paths.md) · [MoTeC, měření lambdy a palivová tabulka](https://www.motec.com.au/products/category/Lambda%20Measurement/Overview?id=nija71c31ylkbvvanaj95ss3)

Odkazovaný seznam Awesome REA odkazuje na REA, který pro nativní analýzu používá existující analyzátory včetně Ghidry. Tady byly použity přímé výpisy C166, kontrola raw bajtů a tovární schéma. [Awesome REA](https://github.com/AIshihzong/awesome-reverse-engineer-anything) · [REA](https://github.com/morluto/rea)

Provenience schématu. Vyobrazení na PDF straně 185 bylo zkontrolováno po vykreslení. Kompletní soubor z HTTP zrcadla měl 43 395 674 bajtů a SHA-256 `72A84BE726F2FA348B442E4CDF148FAFAD309F5819E30C3B9F4C25E628975298`. Vlastní dump má mezery FF u `35C4`, `36D0` a `37E6`. Tyto části jsou ověřené v úplných referencích OK4326 a AC4329.
