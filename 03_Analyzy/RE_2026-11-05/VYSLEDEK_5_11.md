# Výsledek dalšího průzkumu — 5. 11. 2026

Hlavní palivová mapa má doložený převod do počtů T1 v definovaném neutrálním referenčním stavu. Další průchod přiřadil programovanou úhlovou škálu požadavku klapky a dohledal její dvě regulační křivky až k PWM výstupu. Nepřímé časovače vysvětlují také jednotku jedné z odlišných AC křivek.

Aktuální katalog obsahuje **67 různých tabulkových objektů a 1487 buněk**. Z toho je 53 interpolujících a 14 diskrétních. Součet zahrnuje 222 kontrol zpětným čtením dat včetně opakovaného doložení stejných objektů.

[Aktuální CSV katalog](../RE_2026-11-04/combined_lookup_objects.csv) · [Hodnoty, osy, hashe a důkazy v JSON](../RE_2026-11-04/combined_lookup_objects.json)

## 50.TUN

Třícestné porovnání přiřadilo všech **487 rozdílných adres**. `50.TUN` (5WP4352) má vůči standardu 4326 změny v sedmi tabulkách a třech pevných prazích. Hlavní palivová mapa má 36 vyšších buněk, čtyři nově doložené tabulky patří regulaci klepání. [Výpočet a úplný rozpis](50TUN_rozbor.md) · [Předávací zápis](../../06_Poznamky/RE_PREDANI.md)

## Rozdíly mezi 4326 a 4329

Všech **383 rozdílných bajtů** mezi úplnými obrazy má přiřazenou strukturu nebo čtení v kódu. Vedle 298 bajtů čtyř aktivních kopírovacích seznamů je dalších 18 bajtů součástí seznamu s nulovým počtem položek. Skutečných rozdílů v tabulkách je 36 bajtů v buňkách a jeden bajt v ose. Dalších 25 bajtů tvoří pevné prahy a meze, tři identifikace a dva CRC.

Do katalogu přibyla palivová matice `12498` o rozměru 10 × 10, teplotní křivka prahu otáček `10D55` a dvě otáčkové křivky požadavku klapky `10E64` a `10E6A`. U palivové matice má 4329 změněné čtyři poslední buňky a poslední bod osy čítače posunutý z 13 na 20. [Účet rozdílů a nové tabulky](ac_lookup_paths.md) · [CSV všech 82 adres mimo čtyři aktivní seznamy](4326_4329_calibration_diff.csv)

## Časování pulzů a diagnostická skupina 018

Výstupy napěťových tabulek `11D88` a `11D98` jsou základní doby v počtech T1. Při 13,8 V jsou to 750 a 825 počtů (nominálně **3,000 a 3,300 ms** při kroku T1 = 4 µs). Další korekce, limity a rozvržení přechodů určují výsledný pulz. Nově identifikovaná `11E8C` řídí odstup jednoho druhu opakovaných přechodů ve stejné fázové větvi: při 13,8 V je to 144 počtů T1 (nominálně **0,576 ms**). Část obsluhy přerušení je doložená jen z úplných referencí OK4326/AC4329; tabulky i jejich načtení jsou ve vlastním dumpu zachované.

[Časovací řetězec a podmínky](phase_pulse_domain.md) · [Napěťové uzly v počtech T1 a nominálních ms](phase_pulse_voltage_reference.csv)

Čtvrté pole diagnostické skupiny **018** se po první kopii přepisuje na `min(64, floor((u8(E2C5)+17)/4))`. Odesílané hodnoty 4–64 tedy nedávají zpět jednoznačný původní byte. Servisní příručka toto pole nepopisuje; převod nepotvrzuje absolutní ° před HÚ. [Výpis větve a všech 256 převodů](group018_quantization.md).

## Klapka: úhlový cíl a dvě větve regulátoru

Odlišná AC matice `10D35` je nyní zařazená do podmíněného výpočtu interního požadavku na otevření klapky. Přes `E094 → 11E5C → E028/E024` může dojít do řídicího povelu `E044` a PWM větve. Při obou nulových bitech `FD12.0/.1` se tato matice na sledované cestě obchází. Její role proto není obecná palivová mapa ani automaticky korekce zapínaná A/C spínačem.

Výstup `11E5C` má podle společné kalibrační a diagnostické domény programovanou škálu **raw/512 stupně**. Nové tabulky `12488` a `12478` tvoří přímý P příspěvek a přírůstek integrátoru. Jejich osa je programovaná chyba úhlu; výstup je normalizovaný podepsaný řídicí povel, u integrátoru přírůstek na jeden výpočetní krok.

Napěťový koeficient `10C2B` se používá jako `raw/128`. Všech osm buněk je ve třech obrazech 128, tedy přesná jednota. Model ověřil nezměněný výsledek pro všech 65536 podepsaných word vstupů.

[Celý řetězec a 48 raw kotev](throttle_controller.md) · [Úhlové uzly 11E5C](11E5C_programmed_target_knots.csv) · [P/I uzly v úhlových a řídicích jednotkách](throttle_PI_knots.csv)

V PWM inicializaci byl podle primární ISA opraven další nesprávný popisek výpisu: `EXTR #2` pokrývá dvě instrukce, takže se nastavuje perioda PP2 v rozšířené SFR oblasti. [Doklad z bajtů a dokumentace](extr2_pwm_register_note.md). Signál ani pohyb klapky se na desce neměřily.

Dále je doloženo deset teplotních křivek pro dílčí požadavky a krok rampy a matice `115A8` podle otáček a výškového korekčního signálu. Čtyři teplotní křivky mají ve všech obrazech nulový příspěvek. U `1151A` byly potvrzeny tři menší hodnoty ve variantě 4329. Raw 49→48 při 0 °C, 27→25 při 20,25 °C a 17→14 při 39,75 °C. Tato složka se vybírá ve větvi s vypnutým stavovým bitem A/C. [Výběr všech větví a jednotky](aux_throttle_tables.md) · [Srovnání 1151A](1151A_temperature_comparison.csv)

Mezi pevnými parametry je přírůstek požadovaného volnoběhu `103CC` (interní hodnoty **50 → 120** při FD28.1), podmíněný přírůstek otáčkového prahu `1020E` (**20 → 40 ot/min**) a pět dvojic mezí pro průměry 10bitových ADC vzorků. [Pevné parametry a jejich čtení z kódu](ac_scalar_differences.md)

## Neutrální reference hlavní palivové mapy

V cestě `FD12.1=0` se počáteční násobitel 4096 před použitím půlí. Bez dalších přídavků tak vznikne 2048 a následné dělení 2048 dá faktor jedna. Tím byl opraven dřívější výklad, který ze samotného setupu chybně odvozoval dvojnásobek.

Při uvedených neutrálních koeficientech se všech 256 aktuálních buněk `11EAC` přenese beze změny do interní doby `E0E8` v počtech T1. Raw rozsah je 334–2350. [Referenční CSV s RPM/kPa](../RE_2026-11-04/11EAC_neutral_reference.csv) uvádí také nominální 1,336–9,400 ms **pouze při kroku T1 = 4 µs**. Jde o základní referenci před provozními korekcemi a napěťovým přídavkem, nikoli o naměřené finální pulzy.

[Celý přepočet a podmínky](../RE_2026-11-04/fuel_factor_paths.md) · [Raw kotvy a místní modely](../RE_2026-11-04/fuel_factor_paths.json)

## Palivové korekce v procentech

Matice `11448` pracuje s absolutním tlakem a výškovým korekčním signálem E25A. Její příspěvek váží otáčková křivka `112BA`: `q=floor(v*r/256)` a do násobitele vstupuje `q/256`. Nejvyšší příspěvek této dvojice je 6,25 procentního bodu vůči neutrálnímu základu.

U `10C50` po doběhnutí rampy přispívá do násobitele `raw/256`. Standardní raw 23 znamená 8,984375 procentního bodu. Maximum staženého `50.TUN` je **31**, tedy 12,109375. Tento procentní přepočet plyne z kódu; jeho účinek na výsledný pulz dále závisí na režimu, ostatních korekcích a saturacích.

[Srovnání všech RPM uzlů](../RE_2026-11-04/10C50_steady_gain_reference.csv). Soubor TUN se identifikuje jako 5WP4352; srovnání nepotvrzuje jeho vhodnost k přenosu do 4326 ani nárůst výkonu.

## Časovače a práh otevření klapky

Nepřímé odpočítávání vyřešilo jednotku `10D31`: raw hodnota se násobí čtyřmi a jeden softwarový krok odpovídá nominálně 2500 počtům T8. Při T8 = 4 µs jde o 40 ms/raw. Standardní uzly plánují 5,12 / 5,12 / 6,40 / 7,20 s, AC uzly 3,52 / 3,84 / 4,80 / 5,40 s. Po vypršení se nastaví `FD30.0`. Jeho přesný fyzický účel ještě není přiřazený; skutečné zpoždění ovlivňuje i obsluha scheduleru.

[Další audit bitu FD30.0](fd30_status_audit.md) oddělil jeho přímé uživatele od ostatních bitů slova a od zdánlivých instrukcí v kalibračních datech. Nepřidělil mu zatím konkrétní akční člen.

Nová diskrétní křivka `10CE0` určuje podmínku velkého otevření klapky pro palivový režim: 74,5° pod 5216 RPM a 72° od 5216 RPM. Další kvalifikace používá nejméně 30 °C, RPM bin od 992 a stavové bity. Zapnutí režimu vede přes časovačový callback, takže samotné překročení prahu není okamžitým příkazem k obohacení.

[Přesné banky, callbacky a meze výkladu](../RE_2026-11-04/software_timers.md) · [63 raw kotev a model děličů](../RE_2026-11-04/software_timers.json)

## Co zůstává otevřené

Zbývá absolutní převod zážehu na ° před HÚ, význam části tabulek a stavových bitů a ověření konkrétních režimů na běžící jednotce. Časové hodnoty v ms/s jsou výslovně nominální; aktivní takt ani pulzy se neměřily. Neutrální reference hlavní palivové mapy se nezaměňuje se všemi provozními stavy.

[Předchozí souhrn](../RE_2026-11-04/VYSLEDEK_4_11.md) · [Index cílených výpisů](../RE_2026-11-04/EVIDENCE_INDEX.md)
