# Felicia 1.3 MPI · kontrola šířky segmentů na zveřejněném oscilogramu

17. 12. 2026 · [Odečtené souřadnice](oscilogram_2008_hrany.csv) · [Výpočty a otisky](oscilogram_2008.json) · [Ověřovací skript](../../04_Skripty/verify_felicia_published_trace.py) · [Předchozí rozbor CC15 a CC25](hrany_a_horni_uvrat_136M.md)

**Zveřejněná stopa podporuje jmenovitou šířku kolem 48°.** Při přibližně rovnoměrném otáčení vychází složený úsek na 47,67° a jednoduchý na 46,89°. Tyto hodnoty vyjadřují vzdálenost mezi hranami. Poloha horní úvrati ani okamžik jiskry na obrázku vyznačeny nejsou.

## Podklad a jeho omezení

M. Dziubiński, S. Walusiak a W. Pietrzyk, [Computerized diagnostic for the fuel injection control system](https://www.combustion-engines.eu/Computerized-diagnostic-for-the-fuel-injection-control-system,117280,0,2.html), Combustion Engines 1/2008 (132), [strana 27, obrázek 1](https://www.combustion-engines.eu/pdf-117280-46474?filename=Computerized-diagnostic-f.pdf#page=3). Studie na straně 26 uvádí hatchback 1998 a pickup 1997, oba Felicia 1.3 MPI se Simosem 2P. U obrázku není doložený konkrétní kód motoru, číslo ECU ani číslo setrvačníku. Autoři označují signál za vadný a popisují rušení v ustálených úrovních. Chybějí původní vzorky osciloskopu. Odečteny jsou polohy čáry v publikovaném obrázku. Desetinná místa slouží k reprodukci výpočtu.

## Odečet

Skript ověřuje SHA-256 článku a čte první vložený obrázek třetí strany PDF v původním rastru 1 394 × 623. V rozsahu x = 97 až 1021 vybere na každé výšce y = 201 až 266 souvislé úseky modré čáry. Použije čtyři prahy převahy modré složky nad ostatními (50, 80, 110, 140). Z 264 řezů téhož obrázku dalo 260 právě šest skupin. Z jejich středů vychází postupně mediány x = 349, 427,5, 435,5, 440,5, 694,5 a 784,5 px. Jde o opakované odečty stejné stopy.

| Veličina | Rozdíl souřadnic v pixelech | Výsledek |
|---|---|---:|
| D mezi hlavními sestupnými hranami | 694,5 − 349 | 345,5 px |
| P složené včetně vnitřního zubu | 440,5 − 349 | 91,5 px |
| P jednoduché | 784,5 − 694,5 | 90 px |
| Kontrolní vzdálenost mezi koncovými vzestupnými hranami | 784,5 − 440,5 | 344 px |

Při D odpovídajícím 180° a konstantní úhlové rychlosti je šířka `180 × P / D`. Pro 48° by měla čára zabrat 92,13 px, pro 54° 103,65 px. Při použití kontrolní vzdálenosti 344 px vychází 47,88° a 47,09°. Při zkoušce všech 64 kombinací posunu každé z šesti hran o ±2 px a původním výběru D vychází 45,59–49,75° a 44,29–49,55°. Jde o citlivost odečtu na polohu čáry. Neurčuje statistický interval spolehlivosti ani chybu vlivem nerovnoměrnosti otáčení, rušení, provedení snímače nebo vstupního obvodu.

## Zkouška s programem 4326

Pro přehrání je pořadí přiřazeno jako začátek složeného úseku, dvě vnitřní hrany, jeho konec, začátek a konec druhého úseku. Počítáme s odpovídající polaritou. Nezachycenou část další otáčky nedoplňujeme. Měřítka 10, 20, 50 a 100 modelových kroků na pixel dovolují otestovat celočíselnou aritmetiku, neurčují skutečný takt.

Například při měřítku 20 je trojice 1 570, 160, 100. Kontrola `051A–0687` ji přijme a nastaví P = 1 830, zatímco počáteční odhad D = 45 × (160 + 100) = 11 700. Po další mezeře 5 080 stav `06D6` přepíše D na 6 910. Stav `07E2` změří druhé P = 1 800. **První odhad D se od následujícího intervalu výrazně liší.** Proto se pro úhlový poměr používá přímo vzdálenost skutečně viditelných hran. Průchod krátkým úsekem nenahrazuje test celé synchronizace ani nezaručuje správnost rušeného signálu.

Výsledek se shoduje v původním čtení 5WP4326, OK4326, AC4329 a 5WP4352. Použité úseky jsou ve vlastní 4326 zachované. Neznamená to, že některá z těchto jednotek byla skutečně ve vozidle z článku.

## Číslo setrvačníku a mechanická nula

[Katalog OEMWolf](https://oemwolf.com/skoda/czech_republic/felicia/1999/engine/crankshaft_camshaft_piston.html) přiřazuje `047 105 269 A` k 135/136 MPI v období 01.96 až 07.97. [AMD Autodíly](https://www.amd-autodily.cz/motor/setrvacnik-1-3-mpi.html) uvádí stejný kód pro 1.3 MPI od 08.97 a náhradní kód bez A. Dokládají použitelnou stopu k dílu, přesné osazení konkrétního auta zůstává otevřené. Kód `047 105 269 B` je v [katalogu Štancl](https://www.autodily-stancl.cz/felicie/spojka-setrvacnik-prevodovka/setrvacnik/setrvacnik-bez-mpi-felicia-original) výslovně vedený pro verzi bez MPI.

V dohledaných katalozích, technických článcích a studiích chybí kótovaný vztah snímací hrany vůči ose snímače při mechanické HÚ 136M. [Montážní obrázek S13-0067](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=34) dokládá orientaci segmentu při montáži. [Český popis setrvačníku](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-spojka-setrvacnik.php) rozlišuje výřez se zubem a bez zubu. Ani přesné změření samotné šířky nenahradí chybějící polohu. Ke stanovení nuly je potřeba společná časová reference G28 a mechanické HÚ nebo odpovídající kótovaná geometrie včetně snímače a přiřazení elektrické hrany. Pro kontrolu reálného předstihu je navíc potřeba synchronní záznam jiskry.

Stav inventáře je stále 172/184. `111BA` zůstává částečně doložená.

## Reprodukce

Z kořene projektu příkaz `python -B -X utf8 04_Skripty/verify_felicia_published_trace.py` přepočte výsledky z uložených souřadnic. Volitelný argument `--pdf cesta_k_clanku.pdf` znovu provede i odečet z ověřeného PDF pomocí pypdf a Pillow. Skript nekomunikuje s autem, programátorem ani internetem.
