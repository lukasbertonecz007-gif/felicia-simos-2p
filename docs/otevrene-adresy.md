# Dvanáct otevřených adres v Simosu 2P 5WP4326

V [editoru 1.1](../10_Simos2P_Map_Editor/README.md) otevřete **12 adres**. Vyberte adresu a klikněte na žlutý řádek nad tabulkou. U každé položky je vidět, co je třeba ověřit. Samotná odlišnost hodnot mezi obrazy ještě nepotvrzuje spuštění funkce.

U sériové Felicie 1.3 MPI je **softwarová funkce doložena u 172 ze 184 identifikovaných tabulkových adres (93,5 %)**. U zbývajících 12 známe rozměry, formát, osy a místo čtení v programu. Otevřený zůstává další účinek, podmínka použití v sériové jednotce nebo převod na fyzickou veličinu. Adresy tabulek jsou hexadecimální offsety v obrazu EPROM. `u8` označuje neznaménkový bajt a `u16 LE` neznaménkové 16bitové slovo s nižším bajtem jako prvním.

Vlastní, neúplný obraz 5WP4326 obsahuje hodnoty a osy všech dvanácti tabulek. Pro porovnání slouží úplné obrazy OK4326, AC4329 a 5WP4352. Například u `125DA` jsou obě čtení přímo ve vlastním obrazu, zatímco vznik `E10E` a konec součtu vstřiku se opírají o úplné reference. [Inventář](../03_Analyzy/RE_2026-12-03/inventar_kalibraci.json) · [Audit čtení](../03_Analyzy/RE_2026-12-15/audit_zbyvajicich_adres.md) · [Kontrola výkladu](../03_Analyzy/RE_2026-12-22/kontrola_vykladu_12.md)

## Tři tabulky s nedoloženým navazujícím účinkem

U `10D24` je v sériové Felicii nejpravděpodobnější, že se tato tabulka nevyužívá. Mechanický náhon rychloměru sám o sobě nevylučuje další snímání. Rozhodující je souběh tří mezer v důkazech popsaných níže.

| Adresa | Vstup a formát | Doložený výsledek | Co chybí |
|---|---|---|---|
| `10D24` | Rychlost `E251`, osa `1064C` 30, 70, 120, 160, 200 km/h. Diskrétní výběr z 5 × u8. | `169D4` vrátí pro každý vstup 18. `169D8` ukládá výsledek do `F690`. | Dosažitelné volání `16998`, zdroj a časová základna `F674` a čtenář `F690`. Diagnostika 002.3 a 013.3 čte `E251`. V prověřených schématech Felicie se přívod rychlosti do J361 nenašel. |
| `10D29` | Teplota nasávaného vzduchu `E254 × 0,75 − 48` °C, osa `10657` −9,75, 30, 51, 81 °C. Diskrétní výběr ze 4 × u8. | Ve větvi pro `E2CF = 4` ukládá `1598E` do `E2CE` postupně 0, 70, 160 a 211. | Následné čtení `E2CE`, které by určilo význam výstupu. Diagnostika 005.4 potvrzuje vstupní teplotu. |
| `10D31` | Otáčky `E24E × 32`, osa `10652` 1 216, 2 496, 3 200, 4 896 ot/min. Interpolace ze 4 × u8. | Po vstupní kontrole `FD22.3` se při zavřené klapce (`FD34.0 = 1`), `FD12.0 = 0` a nulových `F6E8` a `FD30.0` uloží `F6E8 = 4 × v`. Na uzlech to v 4326 dává nominálně 5,12, 5,12, 6,40 a 7,20 s. Po doběhu `FD30.0` blokuje opětovné založení téhož čítače. | Další použití `FD30.0` mimo tuto blokaci. |

[Příručky, rychlost a diagnostické skupiny](../03_Analyzy/RE_2026-12-16/prirucky_a_rychlost.md)

## Čtyři tabulky s nedoloženou aktivací větve

| Adresa | Vstup a formát | Doložený výsledek | Co chybí |
|---|---|---|---|
| `10D71` | Teplota motoru `E253 × 0,75 − 48` °C, osa `1067E`. Interpolace ze 4 × u8, všechny hodnoty 63. | `1567C` čte příspěvek do `E2CD`. Pro jeho výběr u `8932` musí být nastaveny `FD1A.2` a `FD16.11`. Po dalších mezích může být výsledek vyšší než 63. | Dosažitelný zdroj `FD1A.2`. Známý zápis vyžaduje znaménkovou hodnotu `E24F` pod −128, mimo rozsah −128 až 127. |
| `125DA` | Teplota motoru `E253 × 0,75 − 48` °C, osa `10713`. Diskrétní výběr z 8 × u16 LE. | `49D2` při návratu plánování vstřiku přidává hodnotu k `E108` se saturací. `48D0` ji při přepočtu přidává k předchozímu `E10C` a následuje odečet `E10E`. | Opět dosažitelný zdroj `FD1A.2`, který obě čtení vybírá. |
| `10FA8` | Otáčky `E24E × 32`, osa `10762` 1 216 až 5 792 ot/min. Interpolace ze 6 × u8, všechny hodnoty 255. | Příznak rychlého poklesu polohy `FD32.8` může vzniknout i při zavřené klapce. Sledovaná větev vyžaduje tento příznak a `E253 > 117`. Testuje `E01D = max(E019 − E258, 0)`, kde `E019` je tlaková hodnota se zpomalenou reakcí při poklesu. | Cesta přes `7634` vyžaduje `E01D > 255`. Následující test u `7642` by vyžadoval i `E019 > 255`. Ani jeden bajt tuto mez nepřekročí. Jiná dosažitelná cesta nebyla doložena. |
| `11406` | Otáčky `E002`, osa `10B18` 1 152, 1 400, 2 800, 4 000 ot/min. Interpolace ze 4 × u8. | Při `FD42.5 = 1` přičítá `8722` k internímu součtu `R6` hodnotu `v − 128`. Na uzlech jde o −114, −114, −114 a −128 interních kroků před dalšími mezemi. | Dosažitelný zdroj `FD42.5`. Známý zápis `7764` závisí na `FD1A.3`, jehož nastavení sledovanými tlakovými testy je neprůchodné. |

## Čtyři teplotní křivky alternativního požadavku klapky

Každá křivka interpoluje **6 × u8** podle teploty motoru `E253 × 0,75 − 48` °C na společné ose `10673` (−30, −15, 0, 20,25, 39,75 a 80,25 °C). Výsledek se násobí 256. Ve všech čtyřech obrazech obsahují křivky samé nuly. Pro celou sadu platí podmínka `FD18.15 = 1`. Zkoumané obrazy ji při běžné inicializaci nenastaví. Chybí doklad sériové konfigurace, která sadu aktivuje, a odlišitelný účinek v provozu. Pole 019.2 sleduje jiný bit, `FD18.6`. Samo o sobě aktivaci sady nedokládá.

| Adresa | Čtení | Výběr výsledku v alternativní sadě |
|---|---|---|
| `11514` | `15710` → `E08C` | Maska `FD18 & 0x50` má hodnotu `0x00`. |
| `11488` | `15730` → `E08E` | Maska má hodnotu `0x40`. Běžná větev `E08E` nuluje. |
| `118F0` | `15740` → `E092` | Maska má hodnotu `0x50`. Běžná větev `E092` nuluje. |
| `10E76` | `15750` → `E0A0` | Záložní složka pro `E09E`, předání závisí i na `FD22.6`. V běžné větvi se čte `10E70`. |

## Jedna tabulka s otevřenou mechanickou referencí

**`111BA`** je interpolovaná matice **16 × 16 u8**. První osu `10AF6` tvoří otáčky `E002` od 448 do 5 856 ot/min. Druhou osu `1081D` tvoří absolutní tlak v sání `E258 × 0,5` kPa od 14 do 104 kPa. Při `FD16 & 7` mimo hodnoty 1 a 2 jde výsledek ze čtení `4260` přes `E2C4`, `E2C5`, korekce a meze jednotlivých pozic k časování výstupů CC4 a CC5. V jedné ověřené větvi vyšší výsledný povel zkracuje vypočtený časový posun. Pokud její vstupní interval odpovídá 180° kliky, jde před zaokrouhlením o přibližně 0,352° na krok výsledného povelu. Chybí ověřená poloha snímané hrany G28 vůči skutečné horní úvrati motoru 136M. Z buňky ani z diagnostiky 018.4 proto nelze určit absolutní předstih.

## Jak doplnit důkaz

Pokud máte podklad k některé adrese, přiložte do hlášení k projektu anonymizovaný výřez a uveďte označení ECU, verzi softwaru, offset a původ podkladu. Pomůže zejména rozbor navazujícího čtení, doklad použité varianty nebo datovaný výkres či oscilogram pro 136M se společným signálem G28 a nezávislou značkou horní úvrati. Stačí část potřebná k ověření. Vynechte VIN, registrační značky a osobní údaje.
