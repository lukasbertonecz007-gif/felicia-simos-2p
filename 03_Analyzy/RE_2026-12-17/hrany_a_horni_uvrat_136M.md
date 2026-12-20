# Felicia 136M · co v 5WP4326 znamená 48° a 54°

17. 12. 2026 · [Skript](../../04_Skripty/verify_cc15_steady_4326.py) · [Otisky a mezní zkoušky](cc15_overeni.json) · [Průběh CC15](cc15_prubeh.csv) · [Volba větví CC25](cc25_faze.csv) · [Všech 256 povelů](cc5_hranice.csv)

**Pro jmenovitou šířku sledovaného úseku vychází z programu nejsilněji 48°.** Je to závěr o poměru dvou intervalů při rovnoměrné rotaci a přiřazení D k půlotáčce. Sériový program přijme i syntetický vzor široký 54°. V žádném z obou testů není měřená poloha pístu.

Zde D označuje interval mezi hlavními hranami. P měří dobu od hlavní hrany ke konci sledovaného úseku v dané půlotáčce. Na straně s rozlišovacím zubem P zahrnuje tři intervaly. Vzorec `šířka = 180° × P/D` vyžaduje, aby se kliková hřídel otáčela přibližně rovnoměrně a D odpovídalo 180°. Úhel mezi konkrétní hranou a horní úvratí je samostatný údaj.

## Proč dávám přednost 48°

| Kontrola v programu | Výsledek při 48° | Výsledek při 54° | Omezení závěru |
|---|---|---|---|
| Inicializace `061C–0636` a `0672–0684` při přijetí vzoru | Odhad mezery 33/45 z D doplní P přesně na D. | Odhad mezery a P překročí D o 6° v přepočtu. | Jde o výchozí odhad. Mezery se následně měří znovu. |
| Rozhodnutí `2726/2E76` podle P a `2878/2A10/2B90/2FCA/3162/32E2` podle D | P = 4 400 T1 a D = 16 500 T1 označují stejnou rychlost, protože `4400/16500 = 4/15`. | P při D = 16 500 vychází 4 950 T1. Mez 4 400 nastane dřív při rostoucím D. | Větve se provádějí v různých fázích. Různé meze by samy o sobě byly možné. |
| Volba minima v obou kanálech na `2D20` a `3472` | První krok, jehož výpočet D dosáhne konce P, je 136. Přesně tady program přepne zdroj minima. | První odpovídající krok by byl 153. | Instrukce volí časový limit. V kódu u něj není popisek fyzické hrany. |
| Konstantní člen dvou po sobě jdoucích výpočtů CC5 | P + 7P/8 = D/2. | P + 7P/8 odpovídá 101,25° místo 90°. | Rovnost se týká jen konstantního členu při nulovém povelu. Směrnice se liší. |

Tyto vazby pocházejí z téhož programu. Nejde o čtyři nezávislá fyzická měření. Údaj 48° zde nepochází z jiného motoru.

### Kontrola všech hodnot povelu

V běžné větvi CC5 se počítá `round(D/2) − round(a×D/512)`. V registru R6 je doplněk `r = 255 − a`. V CC4 odpovídá doplňku R7. Pro test jsme zvolili D = 23 040, což je násobek 512 i 180. Za této podmínky se výsledek před omezeními dá vyjádřit jako `45 × (r + 1)` v T1. Test volby minima vložil dvě různé pomocné hodnoty do modelové RAM F75A a F75C a ověřil zdroj vybraný na obou kanálech. Čísla 111 a 222 použitá ve skriptu jsou značky pro rozlišení zdroje.

| Doplněk r | Povel a | Offset z D v T1 | Podmíněný úhel po hlavní hraně | Zdroj minima |
|---:|---:|---:|---:|---|
| 135 | 120 | 6 120 | 47,8125° | F75A |
| 136 | 119 | 6 165 | 48,1641° | F75C |
| 152 | 103 | 6 885 | 53,7891° | F75C |
| 153 | 102 | 6 930 | 54,1406° | F75C |

Samostatný přepočet CC5 na `2D50–2DA6` používá `round(7P/8) − round(P×a×502/65536)`. Po přepočtení na stejný počátek a P = 48° je při a = 119 výsledek o 245 T1 dřívější než z větve D v tomto testu. Při a od 115 výše vyjde v tomto příkladu před převodem na 16 bitů záporný rozdíl. CSV odděluje algebraický rozdíl a obsah 16bitového registru. Nelze zprůměrovat oba časy ani z nich určit skutečný vznik jiskry. Záleží na dřívějších přechodech výstupu, mezích, obsluze přerušení a stavu příznaků.

## Udržení synchronizace po první detekci

[Původní akvizice](prujezd.md) končila u počátečních odhadů. Nový interpret čte přímo instrukce od `06D6` po `0C20` ze zachovaného čtení vlastní 4326. Model dostává čas zachycení CC15, správné horní slovo času a T1 o jeden krok později. Předpokládá včasnou obsluhu bez dalších přerušení. Volání TRAP 61h zaznamenává, jeho vlastní výpočet okna klepání do této simulace nezahrnuje.

| Stav | Událost v modelu | Příklad pro D = 1 800 T1 a 48° | Příklad pro D = 1 800 T1 a 54° |
|---|---|---:|---:|
| `06D6` | Mezera od konce složeného úseku, zápis F7DC | 1 320 | 1 260 |
| `07E2` | Celé P na straně bez zubu, F7C8 | 480 | 540 |
| `0874` | Druhá mezera, zápis F7CC | 1 320 | 1 260 |
| `0980` | První část složeného úseku | 440 | 500 |
| `09FC` | Druhá část | 24 | 24 |
| `0A78` | Poslední část, kontrola poměrů a zápis celého P do F7E8 | 16 | 16 |

Rozdělení posledních tří intervalů je syntetické. Pro každou šířku proběhlo osm hodnot D, čtyři počátky časovače včetně přetečení a čtyři opakování. Celkem 1 536 zachycených hran v 256 šestistavových cyklech. Oba vzory prošly všemi těmito případy. Při 54° se po první půlotáčce přepíše počáteční odhad mezery 1 320 hodnotou 1 260, po druhé se přepíše i druhá mezera. V testované cestě kvůli tomu synchronizace nespadne.

Pro kontrolu chybových cest vedlo 9 T1 ve všech šesti stavech do větve příliš krátkého intervalu. Hodnota 10 T1 v příslušných příkladech prošla. Záměrně porušené trojice 440/24/50 a 600/24/10 vedly k odchodu na `0C02` s FDF0.7 nebo FDF0.8. Jde o test programových cest bez modelu analogového snímače, dalších hlídacích časovačů a přerušení zbytku ECU.

## Která hrana spouští který výpočet

U akvizice `048C` při nízké úrovni P2.15 přeskočí větev pokračující na `04CA`. Cesta přes `04C6` mine kontrolu poměrů a pokračuje rovnou na `05D4`. Při počátečním vynulovaném FD6E.2 tedy úspěšná nová detekce přes `05D0` vyžaduje vysokou úroveň. Za předpokladu jednotlivých střídajících se hran a včasného čtení úrovně odpovídá konec složeného úseku náběžné hraně **na vstupu procesoru**. Elektrickou polaritu před vstupním obvodem desky to samo neurčuje.

P2.15 současně slouží jako CC15IO a T7IN. Konfigurace `1707C` volí zachycení obou hran proti T1. Na `17090` má dolní část T78CON po zápisu maskou 4F hodnotu 0B v příslušných bitech, tedy externí čítání obou hran, které startuje `069C`. `1726A` přiřazuje CC25 časovači T7 v režimu compare 1. Společná úroveň přerušení je 12, skupina CC15 má hodnotu 3 a CC25 hodnotu 2. Při současné arbitráži má přednost CC15. [Infineon, sdílený vstup P2.15](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=141) · [volba obou hran T7](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=302) · [přiřazení CC25](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=308) · [priority přerušení](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=88)

Při úspěšné akvizici se přes `06C8` vyžádá CC25. Přenos `2628–262C` používá poslední čas F7C4 jako F77E. První stav `2632` nastaví cíl 1. Další stavy přidají postupně 1, 1 a 3. Při konci složeného úseku `0BF8` nuluje T7. Pro model se předpokládá zachování již vzniklého požadavku CC25 a dokončení CC15 před načtením F7C4. Tabulka ukazuje ustálenou rychlejší větev například při D = 1 800.

| Číslo hrany T7 | CC15 | Úroveň po hraně v modelu | Fáze CC25 | Návaznost na výpočet |
|---:|---|---|---|---|
| 1 | `06D6` | nízká | `2652` | CC4 počítá z D na `340A` |
| 2 | `07E2` | vysoká | `267A` | CC4 počítá z P na `349C` |
| 3 | `0874` | nízká | `269A` | CC5 počítá z D na `2CB8` |
| 4 | `0980` | vysoká | bez shody | první vnitřní hrana |
| 5 | `09FC` | nízká | bez shody | druhá vnitřní hrana |
| 6 | `0A78` | vysoká | `2632` | CC5 počítá z P na `2D48` |

Při D = 15 300 je rozdíl dobře vidět. Pro 48° je P = 4 080 a `2E76` nastaví další stav CC4 na `340A`. Pro 54° je P = 4 590 a první volba vede na `2F7E`. Pak rozhodne delší perioda. V obou případech se sled stavů v dalších cyklech srovná. Jednorázová odlišná volba není zamítnutí vzoru. Skript ověřuje 16 porovnávacích větví po 10 vstupech. Pro sedm hodnot D přehraje pro obě šířky po 17 událostech CC25. Model sleduje přepnutí stavů přes instrukce porovnání a zápisy ukazatelů. Neprovádí celý obslužný program CC25 ani elektrické výstupy.

**Původ důkazů.** Od akvizice po celý šestistavový blok, oba prahy P, přepínače `2D20/3472`, výpočty CC5 a hlavní rozvrh T7 jsou přímo ve vlastní 4326. Výskyty mezer FF u CC4 se vyhodnocují podle úplné OK4326 se shodou v AC4329 a 5WP4352. Patří sem části `32E2` a `30DA`, část `349C` a další úseky podle větve. V CSV je u každého přechodu uveden souhlas celého zkontrolovaného rozpětí s vlastním čtením. [Starší rozbor výstupů CC4 a CC5](../RE_2026-12-03/absolutni_predstih.md)

## Kde přesně je horní úvrať

Žádný z výše uvedených testů neurčuje, kolik stupňů zbývá od hlavní sestupné hrany P2.15 do HÚ. Při otočení celého vzoru vůči klikové hřídeli o stejný úhel zůstávají všechny měřené intervaly i právě ověřená rozhodnutí stejné. Ani [montážní poloha pro 135M/136M na S13-0067](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=34) tento úhel nekótuje. [Sekundární článek o Felicii MPI](https://www.skoda-techweb.cz/clanek.php?id=391) by při výkladu 60° až 6° dával 54° mezi hranami. Přesné přiřazení jeho údajů ke vstupu procesoru zůstává nepotvrzené.

Pro ověření obou veličin by stačil společný záznam **signálu odpovídajícího P2.15 a mechanické HÚ známé dvojice válců** při rovnoměrné rotaci. Dvě sousední půlotáčky dají jmenovatele součtem D1 + D2. Šířka je `360° × P/(D1+D2)` a poloha hlavní hrany vůči HÚ používá místo P příslušný interval od hrany ke značce HÚ. Pro potvrzení fyzického zážehu je navíc potřeba současná stopa jiskry. Samotné dva kanály G28 a jiskra bez spolehlivé vazby na HÚ mechanickou nulu neposkytnou. [Dosavadní podmínky měření](../RE_2026-12-03/absolutni_predstih.md)

Závěr pro inventář zůstává **172/184**, `111BA` je částečně podložená. Reprodukce z kořene projektu příkazem `python -B -X utf8 04_Skripty/verify_cc15_steady_4326.py`. Skript ukládá jen tabulky CSV a soubor JSON v této složce.
