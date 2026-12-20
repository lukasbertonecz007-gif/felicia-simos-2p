# Virtuální ECU · Felicia 136M, Simos 2P 5WP4326

16. 12. 2026 · [Otevřít simulátor](../../../docs/virtualni-ecu.html) · [Průchody v CSV](scenare.csv) · [Adresy instrukcí a čtených bajtů](prubehy.json) · [Kontroly](overeni.json)

**Výsledek.** Pro `111BA` se podařilo provést přímo ze sériového čtení všech 256 uzlů a celkem 2 500 dvojic vstupů. Známe relativní časový účinek povelu ve dvou vybraných větvích. Pro motor 136M chybí úhlová poloha příslušné hrany snímače vůči mechanické horní úvrati. Počet zůstává **172 plně doložených ze 184 pevných adres** podle [kritérií inventáře](../../RE_2026-12-03/prehled_inventury.md).

## 1. Od buňky k časovači

U `41EC` se vybírá podle `FD16 & 7`. Režim 1 má `10FBE`, režim 2 používá `10FB6` a ostatní hodnoty vedou na `4244`. Scénáře pokrývají režim 2 a režim 3. Ve větvi 3 čtou `4244–4260` osy `10AF6` pro E002 v ot/min a `1081D` pro E258 v krocích 0,5 kPa absolutního tlaku. Uvnitř matice `111BA–112B9` jde o 16 řádků po 16 bajtech. Nejprve se interpoluje v tlakovém směru, potom mezi řádky. V každém kroku se změna zkrátí směrem k nule. Rozsah buněk je 104 až 239 v interní stupnici.

Při 4 000 ot/min a 92 kPa jde o řádek 12 a sloupec 13 od nuly, offset `11287`. Rutina čte také `11288`, `11297` a `11298`, ale na přesném uzlu je váha těchto sousedů nulová. Výsledek E2C4 je 175. V ukázce má voda 80,25 °C a sání 30 °C. `1595A` získá E2CA přes `11A88`. `1521A–15296` vybírá `11A40/11A64` a tvoří E2CC = 126. `84A8–84B4` tedy přičte −2. Při zvolené přímé cestě do omezení `8C26` a neutrální `113BA` je E2C5 = 173.

**Důležitý test rozlišitelnosti.** Oba scénáře níže mají stejná data motoru, časovačový interval D = 1 875 a nulovou místní opravu F698. Druhá předvolba zadává modelovou odchylku prvního slotu. Výskyt klepání se tím nepředpovídá.

| Předvolba | E2C4 | E2C5 | 018.4 raw | Přepočet 409.1 CZ | E2E9 | Povel a | F76E před dalšími mezemi |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plná zátěž | 175 | 173 | 47 | −30,8° | 128 | 173 | 304 T1 |
| Korekce −4 | 175 | 173 | 47 | −30,8° | 124 | 169 | 319 T1 |

`19A44–19A6C` odesílá `min(64, floor((E2C5 + 17) / 4))`. Skupina 018.4 nezahrnuje pozdější zásah na `ACF6–AD1C`. Proto i při naprosto stejném diagnostickém údaji vychází v druhém případě termín o 15 počtů T1 později. [Ověřený diagnostický převod](../VAG_4091_Simos.md)

Kód `2CC0–2D18` počítá `round(D/2) − round(a×D/512)`. Větev `2D50–2DA8` počítá `round(7×P/8) − round(a×P×502/65536)`. Zaokrouhlení je při polovině nahoru. Výsledný registr má 16 bitů, takže záporný rozdíl se zobrazí modulo 65 536. Například P = 480 a a = 173 dají −216, tedy 65 320. Velké číslo po přetečení nelze číst jako fyzickou dobu čekání. Jsou to dva samostatné výpočty, jejichž volbu by v autě provedl plánovač. Zkoušeny jsou výpočty CC5 s vynecháním přípravy procesorového kontextu, bez následných časových hlídačů a bez měření zapalovací lišty.

## 2. Mechanická nula 136M a srovnání s AHT

[Škoda Felicia 1.3, obrázek S13-0067, str. 13-18](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=34) určuje montážní orientaci výřezu se zubem pro 135M/136M. Nedává úhlovou kótu konkrétní elektrické hrany při průchodu kolem G28. [České příručky a zapojení](../prirucky_a_rychlost.md) dokládají vstup snímače otáček a rozdíly mezi verzemi.

Nově dohledaný [výukový dokument SEAT 58, str. 4, 14 a 17](https://www.vag-technique.fr/ext_files/ssp/seat/SSP_058_Moteur_1.0L_Simos.pdf#page=17) popisuje pro **AHT 1.0** signál 48° před HÚ a druhou dvojici o 180° dál. [Volkswagen SSP 203, str. 14](https://www.volkspage.net/technik/ssp/ssp/SSP_203.pdf#page=14) uvádí u příbuzného motoru také montážní údaj 24,5° u souvislého segmentu. Jde o odlišné geometrické veličiny. V příručce pro 136M nebyl nalezen doklad shody příslušné hrany, polohy snímače a přiřazení k obsluze CC25. Ani jedno číslo proto nebylo použito jako konstanta Felicie.

Proč důkaz chybí i při přesném výpočtu časovače, ukazuje čistě geometrický příklad. Zvolíme 15 000 počtů na otáčku, D = 7 500 a a = 180. Firmware dává 1 113 počtů, tedy při rovnoměrné rotaci posun o 26,712°. Pokud by vstupní hrana byla 35° před HÚ, výsledná plánovaná hrana vyjde 8,288° před HÚ. Při 45° vyjde 18,288° se zcela stejným průběhem programu. Obě vstupní polohy jsou záměrně vymyšlené pro matematický test. Nejsou odhadem pro konkrétní vůz.

[Servisní příručka Lupa, oddíl Technické údaje](https://www.scribd.com/document/709261667/vw-lupo-simos-injection-system-eng) identifikuje AHT jako 047 906 027. [Druhotný katalog jednotky](https://bazar.bg/obiava-56527289/047906027-047-906-027-motoren-kompyutar-vw-lupo-1998-2005g-5wp4331-02) spojuje tuto řadu s 5WP4331. Vyhledávání podle obou označení nevedlo k ověřenému veřejnému programovému obrazu s odpovídající identifikací. Do srovnání se nepřidával žádný neověřený soubor. Pro porovnání firmwaru stále chybí čitelný programový obraz AHT se známým původem. Samotná data 93C56 ho nenahradí.

## 3. Co simulátor umí

[Interpret vybraných úseků C167](../../../04_Skripty/virtual_4326.py) provádí omezenou podmnožinu instrukcí, nenačítá celý systém od resetu. Skoky a výběr tabulek provádí podle kódu. Lookupy zajišťuje existující interpret `1C264–1C563`. Některé aritmetické podprogramy jsou vyjádřené přímo jako celočíselné operace. Přechod E106 → E102 → E100 používá [samostatný ověřený interpret](../../../04_Skripty/verify_transient_e102_2026_12_04.py). Kvalifikaci plného zatížení a časovač přebírá číselný model CAB8 a FullLoad. Neimplementované instrukce na procházené cestě způsobí chybu.

- **Palivo.** Vstupem je přímý MAP. E25A = 92 kPa, napětí 13,8 V, E144 = 4 096, E13E = 0, E0F2 = E10C = 0, F69C = 128. Teplotní člen vychází z předchozího E0F0, počáteční hodnota nula. E0E6 se dopočítá ve větvi od `4508`. Pro model F742 před dalšími zásahy přidáváme 144 T1 z `11052` při nulovém vyhlazení a bez F756. Při 4 000 ot/min a 92 kPa je základ 1 898 a po ustálení přídavku výsledek 2 033 T1. [Dřívější model s odlišnými naučenými korekcemi](../../RE_2026-12-15/neprima_cteni_a_korekce.md)
- **Režim.** Režimy 2 a 3 jsou zadané. Předvolba plné zátěže obsahuje jednu obsluhu banky po první kvalifikaci, následovanou průchody s E0FE = 82, 164, 246, 328 a 368. Při změně klapky je práh v daném bodě 149 kroků, tedy 74,5°. Předvolba přejezdu hranice má samostatný krok čekání. Četnost kroků nepředstavuje časovou osu motoru.
- **Volnoběh.** Při 800 ot/min, E253 = 171, se přepíná volba mezi `1151A` a `1148E`. Součet s `10E64` před rampou vychází 12 544 a 15 360. Další regulátor klapky a zátěž kompresoru zde nejsou v uzavřené smyčce. Uvedené scénáře volnoběhu a chladu demonstrují příslušné dílčí výpočty se společnou palivovou větví. Nepopisují úplnou startovací nebo volnoběžnou strategii.
- **Zážeh.** U režimu 3 se použije E2CC. U režimu 2 držíme další zásahy neutrální. Předpokládáme přímý přenos do omezení na `8C26`. Simulujeme první slot a nulovou místní opravu. D a P jsou explicitní vstupy v počtech T1. Neodvozujeme napětí cívky, skutečnou jiskru, výkon ani směs.
- **Rozlišení zdrojů.** Pro izolovaný test `111BA` i obě výpočetní větve CC5 se používají přímo zachované bajty vlastní 4326. Pro složené scénáře používáme celé OK4326 se shodnou horní polovinou a shodnými prověřenými instrukcemi AC4329 a 5WP4352. Kompletní seznam chybějících intervalů FF v prověřovaných řezech obsahuje [JSON](overeni.json). Pole `reference_pcs` jsou adresy navštívených začátků instrukcí s odlišným prvním slovem. Binární soubory se neskládají ani nepřepisují.

## 4. Aktivace dvanácti zbývajících adres

| Adresy | Výsledek | Co chybí |
|---|---|---|
| `111BA` | Volba, hodnoty, interpolace, diagnostika a relativní časování potvrzeny na vybrané cestě. | Mechanická vazba na HÚ a nezávislé ověření jiskry na 136M. |
| `10D29` | Při vstupu do příslušné části události 02 se pro všech 256 hodnot E254 ukládá do E2CE jedna ze čtyř hodnot. | Následný spotřebitel E2CE. |
| `10D31` | Při zavřené klapce a vynulovaném čítači se spustí odpočet. Zkouška všech 256 hodnot E24E potvrzuje, že běžící čítač ani nastavený FD30.0 se znovu nezaloží. | Další vliv po doběhu mimo vlastní blokaci. |
| `10D71`, `125DA` | `10D71` se opravdu čte do E2CD a vrací 63. Na větvi `151BC` ani jedna z 256 hodnot E24F při povolených ostatních vstupních podmínkách nenastaví FD1A.2. Tím je na této cestě přeskočeno použití E2CD i obě čtení `125DA`. | Jiný dosažitelný zdroj FD1A.2. |
| `10FA8`, `11406` | Všechny možnosti E01D končí před `763E` i se splněnou teplotou a příznakem poklesu. Při FD42.5=0 výběr na `86C2` jde mimo `11406`. | Jiná dosažitelná aktivace přes FD1A.3 a FD42.5. |
| `11514`, `11488`, `118F0`, `10E76` | Při sériovém FD18.15=0 zkouška všech teplot vybere `1151A`, `1148E` a `10E70`. Dvě zbývající složky se přímo nulují. | Aktivace alternativní sady. Samotné přepnutí požadavku klimatizace nestačí. |
| `10D24` | Vlastní funkce vrací konstantu 18. V tomto průchodu nepřibyl nový volající. | Přívod rychlosti, spuštění `16998` a čtenář F690. [Kontrola zapojení](../prirucky_a_rychlost.md) |

## 5. Reprodukce

Z kořene projektu lze spustit `python -B 04_Skripty/test_virtual_4326.py` a poté `python -B 04_Skripty/build_virtual_4326.py`. [Testy](../../../04_Skripty/test_virtual_4326.py) ověřují 2 500 bodů `111BA`, všech 256 uzlů, 4 608 časových kombinací, 350 pseudonáhodných průchodů a stavové testy čtyř ROM. [Stránka](../../../docs/virtualni-ecu.html) přehrává 61 průchodů v sedmi předvolbách. Posuvníky přepínají na matematický přepočet osmi kroků při konstantních vstupech. Tento přepočet byl porovnán s interpretem na 128 dalších sadách po osmi průchodech a na šesti konstantních předvolbách.

Přímý výpis dává `python -B 04_Skripty/virtual_4326.py`. Volitelný přepínač `--sequence` čte seznam JSON objektů s parametry metody `Lab.step`. Výstupy patří pouze k analýze. Simulátor neobsahuje přístup k programátoru ani export upraveného BINu.
