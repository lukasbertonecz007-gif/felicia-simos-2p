# Výsledek prohlídky fotografií desky s klimatizací

24. 10. 2026. Prohlédnuto všech osm JPEG z uživatelovy složky `C:/Users/Lukasbertone/Desktop/fotky PCB ECU klíma`. Podle uživatele jde o desku ECU s klimatizací; používáme ji jako podklad pro tuto variantu. Všechny záběry zachycují stejnou stranu PCB. [Seznam původních souborů a jejich SHA-256](photo_manifest.json).

## Co fotografie přidaly

| Přímý nález | Co z něj plyne pro rozbor |
|---|---|
| Čitelné `Infineon SAK-C167SR-LM`, `GA-T`, `0424` | Typ procesoru je potvrzený obrazem této desky. Číslo `0424` nepřevádíme automaticky na datum nebo revizi PCB. |
| Jasný potisk `8.0000` na kovové součástce | Potvrzeno nominální označení krystalu; skutečné kmity ani úplné připojení na XTAL nebyly změřené. |
| ST logo a `93C56` | Odpovídá rodině malé 2Kbit sériové EEPROM, tj. 256 B. Není to kapacitou 128KiB programový obraz z AM27C010. Účel jejích dat nebyl určen. |
| HIP9010AB, TLE4226G, TPIC0107B | Lze identifikovat procesor signálu klepání a dva typy výstupních obvodů. Připojení konkrétních zátěží zatím doložené není. |
| Další obvod s potiskem `DPS 326718` | Funkce zůstává neurčená; bez ověřeného datasheetu mu nepřiřazujeme ROM, dekódování adres ani konkrétní výstup. |

Potisky a obecné role potvrzují [primární datasheety v katalogu součástek](component_roles.md). Oříznutí slouží jen pro detailní prohlídku; původní fotografie nebyly upravované.

## Takt procesoru zůstává otevřený

Oficiální výkres `P-MQFP-144-8` určuje `P0.13/P0H.5 = pin 115`, `P0.14/P0H.6 = pin 116`, `P0.15/P0H.7 = pin 117`. Tyto tři signály volí `CLKCFG` při resetu. `XTAL2` je pin 137 a `XTAL1` pin 138. V orientaci fotografie s čitelným nápisem je zkosený roh/pin 1 vlevo dole; clock-config piny jsou na levé hraně v horní části. [Pinout, orientace a fotografie](clock_visual_audit.md).

Z fotek nejde spolehlivě dosledovat všechna jejich propojení přes prokovy a nevyfotografovanou stranu desky. Hodnotu `CLKCFG`, skutečný takt ani převod timeru na mikrosekundy proto nepovyšujeme na potvrzený údaj. Pro zachovaný startup platí dříve doložené `T1 = fCPU/64`; absolutní hodnota dál závisí na taktu CPU.

Rozhodující další pozorování by bylo čtení resetem zachycené hodnoty `RP0H` nebo měření odpovídajícího hodinového signálu. Nenapájené měření kontinuity by pomohlo zmapovat krystal a pasivní nastavení pinů 115–117, ale samo nepotvrzuje průběh hodin za provozu. Žádné z těchto měření při tomto rozboru neproběhlo.

## Srovnání variant s klimatizací a bez ní

Softwarová část uživatelovu domněnku podporuje. Referenční OK4326 a vlastní AC4329 mají shodných dolních 65 536 B i hlavní tabulku `0x11EAC–0x120AB`. Z celkem 383 rozdílných bajtů je 380 v CRC-kontrolované oblasti `0x10000–0x125E9`, dva tvoří CRC word a poslední je změna ASCII identifikátoru `5WP4326 → 5WP4329` na `0x18006`. Žádný změněný bajt nezasahuje do instrukce dekódované v dosavadních Ghidra exportech.

To je slučitelné se společným programem a odlišnými kalibračními daty. Všechny změněné oblasti ale nejsou pojmenované mapy a srovnání souborů neměří osazení PCB. Pro potvrzení stejného hardwaru by bylo potřeba porovnat i standardní desku, její revizi a příslušné spoje. [Přesné bajtové porovnání a CSV](ac_vs_standard_software.md).

Vlastní standardní čtení s bloky FF zde nepoužíváme jako přímý počet rozdílů způsobených klimatizací. Fotografie AC desky nevysvětlují příčinu FF mezer standardního obrazu. V těchto záběrech také není celá programová EPROM/patice spolehlivě zachycená. [Samostatný audit pamětí a výřezy](memory_audit/memory_visual_audit.md).

## Dopad na mapy

Potvrzené struktury, raw hodnoty a CRC platí dál. Fotografie zatím nedodaly chybějící důkaz pro časovou jednotku tabulky `0x11EAC`, fyzikální význam `0x111BA` ani konkrétní zapojení CC0/CC3 ke vstřikování nebo zapalování. Definice s těmito jednotkami proto stále nejsou označené jako hotové pro ladění.

Při prohlídce se neovládal programátor, ECU ani auto a nebyl vytvořen upravený BIN.
