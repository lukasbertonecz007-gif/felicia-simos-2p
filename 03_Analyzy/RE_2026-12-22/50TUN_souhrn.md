# Felicia 1.3 MPI · co se v 50.TUN skutečně liší

22. 12. 2026 · [76 rozdílných buněk](50TUN_76_bunek.csv) · [Účet bajtů a test po startu](50TUN_kontrola.json) · [Porovnání čtyř souborů po bajtech](rozdilne_bajty.csv) · [Kontrolní skript](../../04_Skripty/overit_50tun_souhrn.py)

**Proti OK4326 se liší sedm tabulek a tři samostatné kalibrační hodnoty.** Dvě tabulky zvyšují výpočet dávky, pět mění vyhodnocení a korekci klepání. Liší se dva otáčkové prahy a povolení jedné větve po startu. Základní zážeh 111BA zůstává stejný. Změny nelze se stoprocentní jistotou připsat autorovi úpravy bez ověřené sériové předlohy přesně této jednotky.

## Zdroj a kontrola

Platná místní kopie je [felda50mpi_898_7z/Felda50MPI/50.TUN](../../02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/50.TUN). Délka je 131 072 B, CRC32 souboru C853522E a SHA-256 `268ff44e09c289ed3a6f39ba6a553b568f96aef7ebbee24053702d86d609b762`. Stejnojmenný soubor ve složce s koncovkou `_extracted` obsahuje samé nuly. Proti vlastnímu neúplnému čtení 4326 nepřičítám výpadky čtení jako změny. Všechny pevné tabulky vlastní 4326 jsou v tomto rozsahu shodné s OK4326.

Uvnitř TUN je 5WP4352, 047906030N a SW 7014. [Poznámka v archivu](../../02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/SETUPXLG.TXT) uvádí 5WP4352 01 a datum 17. 10. 1997. Zmiňuje také další soubor 50kW7014.bin, který v této rozbalené složce není. Není prokázána univerzální kompatibilita. [Porovnání identifikátorů s dostupnými přehledy](feliciaklub_rozcestnik.md)

| Počet odlišných bajtů oproti 50.TUN | OK4326 / 7014 | AC4329 / 7016 | V3 / 7014 |
|---|---:|---:|---:|
| Tabulkové hodnoty | 89 | 125 | 76 |
| Osy | 0 | 1 | 0 |
| Samostatné parametry | 3 | 28 | 3 |
| Aktivní seznamy kopírování | 298 | 0 | 298 |
| Neaktivní položky seznamu | 18 | 0 | 18 |
| Texty identifikace | 14 | 15 | 14 |
| Kontrolní slovo | 2 | 2 | 2 |
| **Celkem** | **424** | **171** | **411** |

Přesně **108 pozic** má hodnotu odlišnou od obou sérií. Z toho je 92 bajtů tabulek a samostatných parametrů, 14 identifikace a 2 kontrolní slovo. Buňka u16 může zabrat dva bajty. Odtud rozdíl mezi 76 buňkami a 89 změněnými bajty jejich obsahu. Všechny nalezené rozdílné bajty mají přiřazenou kategorii. Není doložen rozdíl v prováděných instrukcích programu.

## Co mění jednotlivé tabulky

| Offset | Buňky | Ověřená změna oproti oběma sériím |
|---|---:|---|
| 11EAC | 36 z 256 | Šest řádků od 3 168 do 5 856 ot/min a šest sloupců 74 až 104 kPa. Každý změněný uzel je vyšší o 1,97 až 12,65 % původní hodnoty. Maximum 1 889 → 2 128 při 5 856 ot/min a 104 kPa. Interpolace může zasáhnout i pod prvním změněným uzlem. |
| 10C50 | 9 z 16 | Od uzlu 2 240 ot/min původních 23 přechází postupně na 24 až 31. Při výběru a doběhnutí rampy roste maximální příspěvek k násobiteli z 23/256 na 31/256, tedy o 3,125 procentního bodu. V3 používá tutéž křivku. |
| 10DC1 | 5 z 16 | Běžný odečet z interního stavu při zásahu jde z 10 na 4. První rozdíl v pásmu 3 392–3 583 ot/min, od 3 584 do 3 807 shoda a od 3 808 znovu změna. |
| 10DD1 | 4 z 16 | Větev při silnějším signálu. Od 3 808 ot/min přecházejí hodnoty 11, 12, 12, 13 na 8. |
| 11950 | 8 z 64 | Faktor prahu pro výpočetní pozice 0 a 2. Od pracovních 4 704 ot/min o 2 kroky vyšší, od 5 408 o 3 kroky, ve všech čtyřech sloupcích. |
| 11990 | 8 z 64 | Stejný typ změny pro pozice 1 a 3. |
| 11DA8 | 6 z 16 | Krok obnovy a mez pro převzetí jiné naučené hodnoty. Od 3 136 ot/min postupně 60, 60, 60, 60, 60, 50 → 56, 70, 78, 105, 137, 137. První změna návrat zpomaluje, ostatní ho zrychlují. |

U regulace klepání pracuje firmware s drženými vstupy E2E1 a E2E2. Ne každý okamžitý údaj z diagnostiky tedy nutně vybere odpovídající řádek. Při stejném pozadí mohou vyšší prahové faktory vyžadovat větší signál k zásahu. Menší odečet může méně opozdit povel a větší vratný krok jej rychleji vrátit. Jsou tu i další výběry, omezení a historie. Jde o možný méně konzervativní zásah, nikoli o důkaz úplného vypnutí regulace nebo fyzické odolnosti motoru vůči klepání. Změněná čísla nejsou stupně kliky. [Přímé vazby na regulátor](../RE_2026-12-04/audit_klepani_ustalene_zatizeni.md)

## Tři další prahy

- **100DB** se v běžné počáteční větvi AEFC promítá do F68E. Ve škále E24E jde o posun 6 016 → 6 304 ot/min. Jiné provozní stavy mohou vybrat a omezit jiný práh.
- **100E1** má podmínku ostrého překročení v již vybrané větvi. Porovnávaná hodnota je 6 208 → 6 336 ot/min. První vyhovující krok E24E pro nastavení E3F8.1 vychází 6 240 → 6 368 ot/min při uvedeném výchozím F68E. Při nenulové masce kód na AFCC maže P4.2. Skutečné otáčky fyzického zásahu z toho samy nevyplývají. [Stavový výběr](../RE_2026-11-04/rpm_limiter_candidates.md) · [Vazba P4.2 a J17](../RE_2026-12-19/G28_J17.md)
- **10153** posouvá podmínku E254 > 84 na E254 > 251. Ve škále teploty sání jde o práh 15 → 140,25 °C. První vyhovující hodnoty by byly 15,75 a 141 °C. Nové ověření všech 1 024 vstupů převodu 15352–15371 dává u všech čtyř obrazů výstup 11 až 237. Ani zdokumentovaná náhradní hodnota 144 mez v TUN nepřekročí. Na těchto cestách se F724, F702 a F6FA v tomto bloku nezaloží. Jiné startovací a teplotní korekce mohou dále pracovat. [Teplotní převod](../RE_2026-12-04/teplotni_prevod.md) · [Po roztočení](../RE_2026-12-04/audit_start_a_zahrivani.md)

### Co prakticky ovlivní 10153

Pro izolovaný vstup na 7A48, FD46.4/.5 = 0, E284 = 91 (počáteční voda 20,25 °C), E254 = 104 (sání 30 °C) a předem nulové čítače jsem přehrál instrukce do 7AA2. Obě série a V3 nastaví F724 = 15, F702 = 2 200 a F6FA = 800 a povolí FD22.6, FD36.6 i FD16.5. V TUN kód hned po porovnání tuto část přeskočí, všechny zadané nuly zůstanou. Nezáleží na změně obsahu 11AF2 nebo 12468, obě tabulky zůstávají shodné.

U sérií se při vyhovujícím sání zapíná nenulové F702 v pásmu E284 88–110, tedy při zachycené vodě 18 až 34,5 °C. F724 má vlastní podmínky a může být nastaven i mimo toto pásmo. FD22.6 povoluje příspěvek E0A0 do E09E pro řízení klapky a FD36.6 vybírá E10A pro přípravu násobitele vstřiku. Zánik může přijít dřív než po samotném vypršení čítačů. [Časovače a palivo](../RE_2026-12-04/audit_navrat_plneho_zatizeni_a_davka.md) · [Klapka](../RE_2026-12-04/audit_rizeni_klapky.md)

## Co je stejné, co patří jiné verzi a co zůstává otevřené

**Proti OK4326** je obsah 177 ze 184 tabulkových adres totožný, včetně základní mapy zážehu 111BA, přechodové 121D8 a všech dvanácti otevřených tabulek. Změna regulačních prahů ale může změnit výsledný zážeh, i když 111BA je stejná.

**Proti 4329/7016** je celkem 14 tabulek s jinými hodnotami. Sedm dalších rozdílů je už mezi sériemi a TUN zde používá hodnoty 4326. Jde o 10D31, 10D35, 10D55, 10E64, 1151A, 11570 a 12498 včetně osy 10B7C. Týkají se časovače, roztočení motoru, klapky, volnoběhu, ubrání a startovací dávky. Také 25 bajtů samostatných parametrů, včetně mezí adaptací volnoběhu, je převzato ve smyslu shody s 4326. Nelze z toho dovodit pořadí výroby úprav. [Adaptace obou sérií](adaptace_7014_7016.md)

**Proti V3** má TUN vyšších všech 36 změněných uzlů 11EAC. V3 z nich upravuje 18. V3 ponechává sériovou regulaci klepání i všechny tři uvedené prahy 4326. [Jmenovité porovnání při 92 kPa](model_92kPa.csv) v izolované ustálené větvi s aktivní rampou a neutrálními adaptacemi dává při 4 000 ot/min E0E6 = 1 889 / 1 989 / 2 049 pro sérii / V3 / TUN. Nejde o měření výkonu.

**Otevřené otázky**

1. Chybí výchozí neupravený obraz přesně odpovídající původu souboru 4352/7014. Nevíme, kdo provedl jednotlivé změny, proč zvolil dané prahy, ani pro jaký konkrétní stav motoru a palivo byly zamýšleny.
2. [Čtyři seznamy kopií](../RE_2026-11-04/ac_copy_lists.md) jsou bajtově shodné s 4329. U 147 záznamů známe způsob kopírování. Fyzický účel cílové oblasti zůstává neprokázaný. Dalších devět položek leží v seznamu s nulovým počtem. Nelze je počítat jako další výkonové mapy.
3. Z dvanácti otevřených adres je proti 7016 jiná pouze 10D31. Známe čas a vlastní blokaci, další dopad příznaku FD30.0 se nepodařilo doložit. Absolutní reference 111BA k HÚ z 50.TUN nevyplývá. Pokrytí zůstává 172/184 pro 4326.
4. Výsledný tlak ve válci, AFR, klepání, skutečný okamžik jiskry, výkon, bezpečnost a shoda s konkrétní jednotkou 7016 nejsou z binárního porovnání prokazatelné. Zatím jde o rozdíly proti dvěma dostupným sériím a model jednotlivých cest.

Kontrola z kořene projektu příkazem `python -B -X utf8 04_Skripty/overit_50tun_souhrn.py --check`. Vyžaduje předchozí tabulkové výstupy `overit_adaptace_7016.py`. Pracuje pouze se soubory v projektu.
