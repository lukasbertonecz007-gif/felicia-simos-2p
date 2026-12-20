# Která dvojice válců patří ke kterému výřezu G28

17. 12. 2026 · Felicia 136M · Simos 2P 5WP4326

**V ustálené zkoumané větvi vychází souvislý výřez pro válce 1 a 4 a výřez s rozlišovacím zubem pro válce 2 a 3.** Jde o přiřazení podle programu a servisního významu diagnostických polí. Úhel první hrany vůči skutečné HÚ se ze současných odečtů jednoznačně určit nedá.

[Výsledné pořadí CSV](G28_dvojice.csv) · [Testy, otisky kódu a číselné příklady](G28_dvojice.json) · [Ověřovací skript](../../04_Skripty/verify_g28_pairs_136m.py) · [Předchozí kontrola šesti hran](hrany_a_horni_uvrat_136M.md)

## Od diagnostiky k oběma výpočtům zážehu

Příručka [Škoda Simos 2P, str. 01-23, skupiny 015 a 016](../../02_Stazene_podklady/MPI_Simos_2P.pdf#page=29) označuje dvojici válců v každém ze čtyř polí korekce klepání. Výslovně neumožňuje rozlišit jednotlivý válec uvnitř dvojice. Vlastní čtení 4326 obsahuje následující dvě cesty téhož bajtu. První jej kopíruje do diagnostiky. Druhá používá jeho odchylku od 128 při tvorbě povelu pro příslušnou pozici.

| Pozice | Korekce → kopie | Skupina.pole | Dvojice | Uložený doplněk → registr | Hlavní hrana CC15 | Výpočet z D |
|---:|---|---|---|---|---|---|
| 0 | E2E9 → F6A2 | 015.3 | 1 a 4 | F872 → R7 | 06D6 | CC4, 340A |
| 1 | E2EA → F6A3 | 016.3 | 2 a 3 | F873 → R6 | 0874 | CC5, 2CB8 |
| 2 | E2EB → F6A4 | 016.4 | 1 a 4 | F874 → R7 | 06D6 | CC4, 340A |
| 3 | E2EC → F6A5 | 015.4 | 2 a 3 | F875 → R6 | 0874 | CC5, 2CB8 |

1. Přenos `16CE8–16D04` a čtení `19A9C–19AE0` byly provedeny na čtyřech různých zkušebních hodnotách ve všech 24 permutacích. Současně `ACF6–AD9D` tvoří čtyři doplňky povelu. Pro rozlišení zdrojů jsou místní doplňkové opravy nulové a hodnoty zvolené mimo saturaci.
2. `3826` nastavuje R2 na F872. Na fázi `2652` se nejprve volá výpočet CC4, pak `2656–2664` posune R2 a načte příští hodnotu do R6. Ve fázi `269A` se nejprve volá CC5, pak `269C–26AA` posune R2 a načte další hodnotu do R7. Při dosažení F876 se ukazatel vrací na F872. Počáteční neurčený obsah registru se nepoužívá jako důkaz.
3. V ustáleném pořadí `06D6` otevírá jednoduchý úsek končící `07E2`. Stav `0874` otevírá úsek rozdělený přes `0980` a `09FC` do `0A78`. Čítač F87C, který začíná na 3 a posouvá se při hlavních hranách, odpovídá pozici již načtené pro daný výpočet. `3436` odečítá R7 od 255 pro CC4, `2CE4` odečítá R6 pro CC5. Skript provádí i následující násobení a kontroluje zápisy F774 a F76E.
4. Zkouška zahrnuje čtyři obrazy, dvě syntetické šířky 48° a 54°, šest hodnot periody D a 24 permutací. To je 1 152 běhů po čtyřech vyhodnocených hlavních hranách ze třetí a čtvrté otáčky, tedy **4 608 kontrol výpočtu**. CSV obsahuje reprezentativních 48 řádků pro 4326 a jednu permutaci. To nejsou zaznamenané jiskry.

**Rozsah přímého důkazu.** Identifikace dvojic, načítání registrů, stavový cyklus CC15 a výpočty z D jsou zachované ve vlastní 4326. Model přepínání stavů CC25 přebírá [předchozí ověření](cc25_faze.csv) na úplném OK4326 se shodou v AC4329 a 5WP4352. Například části `32E2` a `349C` potřebují reference kvůli FF v původním čtení. Předpokladem je pořadí CC15 před CC25 při společné arbitráži, bez ztracených událostí. Načtení pozice je ověřené kombinací kontroly instrukcí a modelu posunu ukazatele. Nejde o úplnou emulaci všech přerušení, fyzických vodičů ani cívky.

Přiřazení zpřesňuje [předchozí analýzu fotek](rysky_a_casovani_JMJM.md). [JMJM](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-siemens-simos2p.php) popisuje přidaný zub jako informaci o nadcházející HÚ 1 a 4. Je třeba odlišit rozpoznání vzoru od výpočtu povelu pro právě probíhající úsek. Po dokončení rozděleného úseku opravdu následuje souvislý pro 1 a 4. Z textu samotného nelze stanovit elektrickou hranu HÚ.

## Co nedává druhou úhlovou referenci

- **Skupina 017.** `16CA8–16CC4` a `19A70–19A98` posílají horní bajty E1F0, E1F6, E1F2 a E1F4 v pořadí indexů 0, 3, 1, 2. Při mechanickém přiřazení stejných indexů jako v 015 a 016 by poslední dvě pole vyšla obráceně vůči českému popisu 017. Jde o jinou měřenou veličinu. Bez dalšího důkazu z ní neodvozuji pořadí válců. Přiřazení výše používá pouze společnou cestu korekcí 015 a 016 do zážehu.
- **Skupina 018.4.** Všech 256 možností E2C5 dává 61 čísel ve zprávě. Zpráva nezahrnuje pozdější opravu konkrétní pozice a neposkytuje polohu pístu. [Převod 409.1](../RE_2026-12-16/VAG_4091_Simos.md)
- **Vstřik.** Ve všech obrazech je mezi `0CC8` a `1F82` osmnáct dvojic operací s D a dělením třiceti. `0CBE–0CC2` přebírá čas F7C4 do F74C. Například `2008` a `2452` přičítají k této základně hodnotu F74E nebo F752. Pro v = 10 a v = 60 jde při D = 9 000 o 3 000 a 18 000 T1. Tato zpoždění se počítají od signálu kliky. Nenalezla se vazba, která by některý takový termín definovala jako mechanickou HÚ nebo otevření ventilu.
- **Okno klepání.** Při vysokém P2.15 v `3F08` používá `3F22–3F90` čas CC15 a krok `floor(D/30)`. Pro D odpovídající 180° je krok přibližně 6°. Začátky 3–4 a konce 6–9 z `115E8–116E7` popisují umístění měřicího okna od zachycené hrany. HÚ není samostatným vstupem. Výpočet okna v příkladu předpokládá běžnou včasnou větev. [Předchozí rozbor HIP9010](../RE_2026-12-04/audit_klepani_ustalene_zatizeni.md)

## Proč ani přesnější odečet kolem 210° nestačí

Vezměme syntetické D = 9 000 T1 za půlotáčku. Pro test jsou hrany na 0°, 48°, 180°, 224°, 226,4° a 228° od hlavní hrany souvislého úseku. Členění zubu je modelové. Předpokládáme nízkou úroveň uvnitř výřezu mimo zub a správnou mechanickou nulu na začátku. I za těchto příznivých předpokladů jsou současné informace nejednoznačné.

| Dvě záměrně zvolené polohy nuly | První změna na vysokou úroveň | Úroveň při nule | Úroveň v šesti odhadech koncové polohy z fotek |
|---|---:|---|---|
| 42° po hlavní hraně | po 6° | nízká | vždy vysoká |
| 46° po hlavní hraně | po 2° | nízká | vždy vysoká |

Čísla 42° a 46° slouží pouze k důkazu nejednoznačnosti. Liší se o 200 T1, přitom v modelu zůstává stejných šest časů CC15, stejný výpočet CC4, okno klepání, vstřikovací zpoždění i diagnostika. Tím vzniknou dvě různé polohy HÚ se stejnými známými údaji. Skutečné mechanické a spalovací účinky posunu se zde nesimulují.

Skript navíc testuje přísnější předpoklad, že v poloze 210° přesně nastala náběžná hrana. V rozdělené části jsou dvě náběžné hrany, na zubu a na konci výřezu. V obou případech lze posunout referenci tak, aby počáteční stav byl nízký a změna nastala přesně ve 210°. Před tím už v modelu proběhly dvě nebo čtyři další změny. To platí i pro šest jednotlivých odhadů z fotografií. Proto samotný poslední bod neidentifikuje, která hrana byla zachycena.

**Co přesně chybí.** Pro souvislý úsek přiřazený k 1 a 4 je potřeba znát úhlový rozdíl mezi jeho konkrétní hlavní hranou a mechanickou HÚ této dvojice. Takový údaj by poskytl společný záznam G28 se značkou HÚ nebo kótovaná geometrie kola i snímače s určením polarity a spínacího bodu. K ověření skutečné jiskry je třeba také stopa zapalování. Šířka kolem 48° dál popisuje rozestup hran. `111BA` zůstává částečně doložená, inventář 172/184.

Reprodukce v kořeni projektu příkazem `python -B -X utf8 04_Skripty/verify_g28_pairs_136m.py`. Skript čte původní obrazy a uložený přepočet značek. Vytváří jen CSV a JSON.

## Kontrola polského oscilogramu, obr. 127 a 128

Vizuálně zkontrolovány oba obrázky na tištěné straně 58 v kapitole 9, [Poradnik Serwisowy, Oscyloskop w diagnostyce samochodowej, část 1](https://www.scribd.com/document/554567133/Oscyloskop-cz1) (v prohlížeči strana 56 z 60). [Katalog publikace 03/2003](https://www.motowiedza.pl/p98%2Coscyloskop-w-diagnostyce-samochodowej-czesc-1.html) potvrzuje název a vydání.

- Obr. 127 uvádí Felicii 1.3 MPI při 800 ot/min. Na ose času 0–100 ms je jediný napěťový průběh Hallova snímače. Je vidět jednoduchý i přerušený úsek. Nula časové osy není označena jako HÚ. Chybí druhá stopa, svislá značka mechanické nuly i údaj o spouštění záznamu podle HÚ.
- Obr. 128 označuje snímač a kotouč čísly 1 a 2. Šipka ukazuje směr otáčení. Chybí kóta vůči HÚ, označení konkrétního válce i informace, že nakreslená poloha kotouče odpovídá HÚ.

Popisky neidentifikují 136M/AMH ani 5WP4326. Při rovnoměrných 800 ot/min odpovídá otáčka 75 ms. Tento převod umožňuje určit rozdíl úhlů mezi hranami, ale neposkytuje čas HÚ na stejné ose. Ani jedna z obou ilustračních poloh nuly proto není vyloučena. Také náběh na zubu a náběh na konci výřezu zůstávají pro poslední uživatelův odečet nerozlišitelné. Mechanický úhel zůstává nedoložený. Kontrola nemění inventář 172/184.
