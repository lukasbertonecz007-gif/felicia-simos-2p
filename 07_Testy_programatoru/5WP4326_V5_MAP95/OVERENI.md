# Felicia 136M · MAP95 V5 pro 5WP4326 / 7014

**Jediná varianta pro kontrolovanou zkoušku na brzdě.** Úprava je ověřená jako soubor a ve vybraných výpočetních větvích. Konkrétní jednotku v ruce, funkci v autě, bohatost ani změnu výkonu jsme nepotvrdili.

[Kontrola původního souboru a graf](Kontrola.html) · [Testovací BIN](5WP4326_7014_V5_MAP95_TEST.BIN) · [Změněné buňky](Bunky.csv) · [Výpočetní body](Model.csv) · [Kontroly](Overeni.json)

## Nejdřív identita starší jednotky

Základem je úplná sériová reference OK4326 se SW 7014 a označením 047 906 030 N, stejná jako u V3. V5 vznikla samostatně ze série. Vlastní dřívější čtení 4326 má shodnou kalibrační polovinu, ale ve spodní polovině 2 037 odlišných bajtů v oblastech vyplněných FF. Tento neúplný obraz jsem jako základ nepoužil. U 50.TUN je ve stejném poli sice 7014, ale označení jednotky je 5WP4352.

1. Původní čip a úplnou zálohu nech nedotčené. V [Kontrola.html](Kontrola.html) vyber čtení před úpravou. Prohlížeč porovná lokálně všech 131 072 B pomocí SHA-256 se známými obrazy. Při výběru samotné V5 ověříš pouze její soubor.
2. Číslo SW, štítek ani shoda dříve přemístěného čipu samostatně nezaručují shodu fyzické jednotky. Při neznámém obrazu, nejasné identitě, neúplné záloze nebo 4329/7016 tento BIN nepoužívej. V5 neobsahuje žádné dodatečné změny z neznámého obsahu náhradní jednotky. Funkci případných dřívějších úprav nelze garantovat. Imobilizér nebyl předmětem zásahu.
3. Pro auto s novější jednotkou se verze mezi sebou nezaměňují. Rozdíly zahrnují i start, volnoběh a další funkce. [Identifikace a rozdíly verzí](../../03_Analyzy/RE_2026-12-22/feliciaklub_rozcestnik.md)

## Jedna změna k vyhodnocení

Z platné kopie [50.TUN](../../02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/50.TUN) jsou převzaté přesně hodnoty devíti buněk `11EAC` jako u16 LE. V tabulce je série → V5 v interních jednotkách základu dávky.

| Ot/min | 92 kPa | 98 kPa | 104 kPa |
|---:|---:|---:|---:|
| 3 488 | 1 842 → 1 917 | 1 973 → 2 052 | 2 127 → 2 213 |
| 4 000 | 1 898 → 2 015 | 2 093 → 2 222 | 2 233 → 2 370 |
| 4 448 | 1 996 → 2 161 | 2 138 → 2 315 | 2 221 → 2 403 |

- Zvolil jsem oblast kolem 95 kPa absolutního tlaku při vyšším zatížení. To je význam MAP95. Nejde o označení oktanového čísla. Sloupce 92 a 98 kPa obklopují tento tlak. Hodnotu pro 104 kPa jsem převzal pro zachování vzestupného průběhu při rostoucím tlaku. Při ponechání posledního sloupce série by při 4 448 ot/min vznikl pokles 2 315 → 2 221. Chování při 104 kPa je ověřené pouze výpočtem.
- Řádky 3 168 a 5 216 ot/min a sloupec 86 kPa zůstaly sériové. Po celočíselné interpolaci je změna možná od 3 171 do 5 213 ot/min a od 86,5 kPa podle bodu. Mimo krajní uzly se hodnoty omezí na okraj os. Rozsah popisuje přímé čtení `11EAC`. Při náhradním tlaku nebo dobíhajících stavech nelze z jediné aktuální hodnoty MAP předpovídat celý výstup.
- Palivový přídavek `10C50` zůstává u V5 sériový. U V3 i 50.TUN se zvyšuje. Záměrně jsem oba zdroje obohacení neskládal bez měření směsi. `11EAC` se vybírá podle tlaku a otáček, takže změna může působit i při částečném otevření klapky. Při 4 448 ot/min, 95 kPa, 30 °C a klapce 74° model plnou zátěž nepovolí, přesto pulz vychází 2 033 → 2 189 T1.
- Všechny ostatní bajty kromě kontrolního slova jsou shodné s OK4326. Zůstává základní zážeh `111BA`, všech pět porovnávaných tabulek klepání, lambda regulace, teplotní korekce, start, přechodové funkce, prahy otáček a omezovač. Shodná kalibrace nevylučuje jinou reakci motoru na odlišnou směs.

## Srovnání při 95 kPa

Čísla jsou délka modelového pulzu v počtech T1 včetně napěťové korekce. Vstupy modelu jsou klapka 80°, voda 80,25 °C, sání 30 °C, 13,8 V, referenční tlak E25A = 184 raw, neutrální adaptace, bez korekce klepání a s dokončenou rampou. Pro každý bod běží samostatná sekvence. [Složení povelu](../../03_Analyzy/RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md)

| Ot/min | Série 7014 | V3 | V5 | 50.TUN | V5 vůči sérii | V5 vůči V3 |
|---:|---:|---:|---:|---:|---:|---:|
| 3 168 | 1 978 | 2 023 | 1 978 | 2 042 | 0 % | −2,22 % |
| 3 488 | 2 027 | 2 098 | 2 119 | 2 155 | +4,54 % | +1,00 % |
| 4 000 | 2 130 | 2 235 | 2 252 | 2 298 | +5,73 % | +0,76 % |
| 4 448 | 2 202 | 2 341 | 2 372 | 2 428 | +7,72 % | +1,32 % |
| 4 736 | 2 161 | 2 300 | 2 268 | 2 391 | +4,95 % | −1,39 % |
| 5 216 | 2 091 | 2 239 | 2 091 | 2 336 | 0 % | −6,61 % |

**V5 není plošně bohatší než V3.** Test zjišťuje, jestli podle měření motor využije jiný průběh dávky uprostřed tohoto pásma. Proti V3 může vyjít rozdíl malý nebo záporný. Změnu délky pulzu nelze převádět stejným procentem na moment, výkon nebo skutečně dodané množství paliva.

## Kuželový filtr a vyhodnocení

Přesný vliv filtru na hmotnost nasátého vzduchu není změřený. Používám skutečně dosaženou oblast MAP a zachovávám převod teploty a tlaku. Pevný koeficient pro typ filtru jsem nepřidal. V modelu se při 4 448 ot/min a 95 kPa mění pulz V5 z 2 410 přes 2 372 na 2 258 T1 při 15, 30 a 60 °C nasávaného vzduchu. To je citlivost výpočtu na teplotu. Z těchto čísel nelze oddělit vliv filtru. [Haltech o vlivu tlaku a teploty na hmotnost vzduchu](https://support.haltech.com/portal/en/kb/articles/tuning-with-ve)

- Na zátěžové brzdě nejdřív porovnat sérii 7014 s V5 na téže ověřené jednotce se stejným sáním, palivem, převodem, chlazením, teplotami a srovnatelnými adaptacemi. Začít kontrolou správné funkce a směsi mimo vysoké zatížení. Vliv teplejšího sání je třeba sledovat při každém opakování. Historická jízda na 7016 nedává základní výkon 7014.
- Při kontrolovaném měření sledovat skutečnou směs širokopásmovou sondou, klepání, teploty a moment proti otáčkám. Při nevyhovující směsi, podezření na klepání, výpadcích zapalování, nestandardní teplotě nebo ztrátě měření zkoušku ukončit. Samotná sériová sonda nebo pocit z jízdy nestačí. [Přepínací sonda](https://www.bosch-mobility.com/en/solutions/exhaust-gas-treatment/switching-type-lambda-sensor/) · [Širokopásmová sonda](https://www.bosch-mobility.com/en/solutions/sensors/wideband-lambda-sensor/)
- Přínos uznat až při opakovaném nárůstu Nm ve stejných otáčkách nad rozptylem měření série s kontrolním návratem k sérii. Nadměrné obohacení může moment snížit. [HPA o průběhu momentu při změně směsi](https://www.hpacademy.com/courses/efi-tuning-fundamentals/air-fuel-ratio-choosing-the-correct-afr/)

## Kontroly souboru

- Velikost 131 072 B. SHA-256 `f4d9cb52e3753b58c76b901d8e81278a79e8257649facc6c0eb7d9f58231fc08`. CRC `DF05` se shoduje dvěma výpočty a po zpětném načtení. Proti úplné sérii se liší 14 bajtů hodnot `11EAC` a 2 bajty CRC. Seznam pozic je v `Overeni.json`.
- Zkontrolováno 1 384 704 kombinací os a 2 915 kontrolních čtení přes rutiny C167. Základ v každém bodě leží mezi sérií a 50.TUN. Největší rozdíl interpolovaného základu je +8,3061 % při 4 443 ot/min a 98,5 kPa. Tato hodnota se vztahuje k základní tabulce před dalšími korekcemi.
- 384 modelových případů po deseti krocích, navíc průchod přes přechod plné zátěže, výstup z něj a oddělená kontrola s jinými adaptacemi. Kontrolují se vybrané části programu. Hardware nebyl připojen ani programován.
- [Reprodukční skript](../../04_Skripty/build_5wp4326_v5_map95.py) vyžaduje NumPy a lokální vstupy projektu. `python -B -X utf8 04_Skripty/build_5wp4326_v5_map95.py --check` ověří vygenerované soubory bez jejich přepsání. Doplnění `--jizda` ověří také místní přehrání pod `09_Diagnostika_C3/Zaznamy/V5_MAP95`. Při běžném sestavení se cizí soubor na cestě pro výstupní BIN nepřepisuje.
