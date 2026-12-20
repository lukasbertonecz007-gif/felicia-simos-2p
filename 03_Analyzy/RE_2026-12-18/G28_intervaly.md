# Které polohy G28 připouštějí dva odečty

18. 12. 2026 · Felicia 136M · [Všechna pásma v CSV](G28_intervaly.csv) · [Vstupní údaje a kontroly](G28_intervaly.json) · [Výpočet](../../04_Skripty/solve_g28_static_intervals_136m.py)

**Oprava předchozího výkladu. Dva odečty samy o sobě nezvýhodňují koncovou hranu přesně v HÚ ani těsně u ní.** Vyhovuje celý souvislý interval. Například při poloze hrany 1°, 10° i 20° po HÚ vychází ve sledovaném modelu stejná dvojice úrovní. Jsou to příklady pro kontrolu rozlišitelnosti. Nejde o hodnoty předstihu.

## Podmínky

- Vycházím z [odečtů u auta](../RE_2026-12-17/rysky_a_casovani_JMJM.md). Přibližně 0,7 V na začátku a 5 V na konci považuji pro účely testu za nízkou a vysokou úroveň stejného signálu. Samostatnou kontrolu napájení do výpočtu nezahrnuji.
- Výchozí model předpokládá nízkou úroveň v souvislém výřezu. Poloha nula je vztažená k označené rysce pro válce 1/4. [Přiřazení výřezů v programu](../RE_2026-12-17/G28_dvojice.md) zůstává stejné. Obrácená polarita je samostatný případ v CSV.
- δ je úhel koncové hrany před skutečnou HÚ, ε chyba rysky po skutečné HÚ. Měření zjišťuje pouze kombinaci β = δ + ε. Níže uvedené polohy vůči HÚ platí jen při ε = 0. Záporné β odpovídá hraně po označené nule.
- Přesně na přechodu není úroveň předem dána. Proto jsou intervaly otevřené. Nulu, která leží na hranici, nelze z jediného údaje 0,7 V potvrdit ani zavrhnout.

## Výpočet bez předvolené polohy nuly

Po celé otáčce jsem rozdělil průběh na nízké a vysoké úseky podle hran. Pro koncové pootočení s v rozmezí L až H a vysoký úsek (a,b) může druhý odečet vyjít vysoko alespoň jednou při β v (a−H,b−L). Vyjde vysoko v celém rozmezí při β v (a−L,b−H). Pro oba požadavky samostatně následuje průnik s nízkými úseky pro první odečet, včetně přechodu přes 360°.

| Uvažovaná poloha druhého odečtu | Jedno celé pásmo vyhovující pro každou takovou polohu, při šířce 48° a výchozí polaritě |
|---|---|
| Přesně 210° | Více než 0° a méně než 30° po nule |
| 206,64 až 215,93° podle šesti odečtů z fotografií | Více než 0° a méně než 26,64° po nule |
| 201,78 až 221,42° při změně souřadnic značek | Více než 0° a méně než 21,78° po nule |

Pro obrázek s přesnými 210° je vysvětlení přímočaré. Posuneme-li konec výřezu například 10° po nule, při nule zbývá do konce ještě 10°. Další výřez skončí při 190°, takže při 210° je signál vysoký. Při posunu 20° skončí další výřez při 200° a obě čtení se shodují s prvním příkladem. Ani přesné změření poslední polohy by tyto případy neoddělilo.

**Hodnota 21,78° není horní mez skutečného úhlu.** Tabulka ukazuje jen jedno pásmo řešení, které vyhoví dokonce pro všechny pootočené polohy ve zvoleném rozsahu. Při požadavku shody jen pro některou polohu vyjde širší množina. Fotky zobrazují tutéž koncovou polohu. Rozsah není statistický interval spolehlivosti.

Pro šířku 54° vychází stejné příklady 1°, 10° a 20°. I při převzetí nestejných šířek z [publikovaného záznamu 2008](../RE_2026-12-17/oscilogram_2008.md) všechny tři příklady při výchozí polaritě vyhovují. Tím není potvrzena přesnost tohoto rušeného oscilogramu. U polohy 6° před HÚ se při přesné rysce nadále očekávají stejné úrovně v obou polohách, viz [předchozí srovnání](G28_start_overeni_HU.md). K odmítnutí této polohy na autě by musely platit i předpoklady o měření.

## Omezení při vypnutí a zapnutí zapalování

[Navazující test inicializace G28](../RE_2026-12-19/G28_v_klidu.md) rozlišuje zachování stavu od rozpoznání zubu po zapnutí. Schopnost při nulových otáčkách a pevnou počáteční úroveň současně dokumentuje také [ATS625, str. 13](https://www.allegromicro.com/~/media/Files/Datasheets/ATS625-Datasheet.ashx#page=13).

Původní postup počítal s oddělenými odečty po obnovení napájení. [Příručka Simos 2P, str. 28-5](../../02_Stazene_podklady/MPI_Simos_2P.pdf#page=87) popisuje kontrolu napájení na vnějších kontaktech rozpojené svorkovnice a kontrolu vedení. Nepotvrzuje, že prostřední kontakt při každém zapnutí se stojícím motorem ukazuje totéž co při plynulém průchodu výřezem.

Tento rozdíl je u Hallových snímačů skutečná konstrukční vlastnost. Například [Allegro ATS622, Power-on state operation](https://www.allegromicro.com/-/media/files/datasheets/ats622-datasheet.ashx#page=9) začíná vysokou úrovní bez ohledu na zub. Naproti tomu [ATS673/674, True Power-On State](https://www.allegromicro.com/~/media/files/datasheets/ats673-datasheet.ashx#page=11) umí za definovaných podmínek rozpoznat zub už při zapnutí. Jde o příklady odlišného chování. Osazení těchto obvodů v konkrétním G28 doloženo není. Bez ověření této vlastnosti nelze statické odečty vydávat za záznam spínacích hran.

## Kontrola mechanických výkresů

U [převodovky Felicie](https://epowering.cz/data//vozidla/skoda-felicia/Podvozek_a_p%C5%99evodovky/P%C5%99evodovka.pdf) byl zkontrolován soubor se shodným SHA-256 jako v [předchozím inventáři příruček](../RE_2026-12-16/prirucky_17.csv). Strana 00-6 výslovně přiřazuje obr. 3 provedení 14SK mimo jiné pro 136M. Strana 34-5 odkazuje při demontáži snímače na Simos 2P. Sestavy S34-0215 a S34-0216 na stranách 34-17/18 a 34-20/21 nezakótují osu G28 vůči mechanické nule kliky. Totéž platí pro nákresy vypínání spojky 30-5.1/2.

[Mechanická příručka, obrázek S13-0067](../../02_Stazene_podklady/Skoda_Felicia_1_3L_Workshop_Manual_500.5202.pdf#page=24) určuje montážní orientaci výřezu se zubem. [Diskuse o umístění snímače](https://skoda-virt.cz/cz/forum/motor-1/115764-umisteni-cidla-polohy-klikovky-fa-vs-fe/) popisuje podobnost umístění u příbuzných převodovek, ale chybí měřený úhel. Z perspektivních montážních obrázků proto žádné stupně neodečítám.

## Kontroly a interpretace souborů

Příkaz z kořene projektu je `python -B -X utf8 04_Skripty/solve_g28_static_intervals_136m.py`. Skript ověří hash vstupů a řeší pět tvarů signálu, dvě polarity a tři varianty pootočení. U každé z 30 kombinací počítá samostatně shodu pro alespoň jednu polohu (`some`) a pro všechny polohy (`all`). Souřadnice mezí jsou v CSV zaokrouhlené na šest desetinných míst pouze pro reprodukci. Interval, který protíná 180°, zůstává pohromadě. Všechny výsledky jsou modulo 360°.

Přímá kontrola vyhodnotila 990 bodů na hranicích a mezi nimi. Pro čtyři dřívější modely jsou navíc výsledky porovnané s původním výpočtem úrovní po 0,1° na všech 86 400 kombinacích. Tato kontrola ověřuje matematiku v modelu. Počet měření na autě se nezměnil.

**Stav 172/184.** Přesná poloha mechanické HÚ a skutečné jiskry zůstávají nedoložené. Skutečná shoda s HÚ, malé zpoždění i chyba označení jsou různé možnosti. Další zpřesňování jediného koncového odečtu nepřinese chybějící nezávislou referenci.
