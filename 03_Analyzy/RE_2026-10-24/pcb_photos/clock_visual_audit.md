# Vizuální audit hodin a strapů na desce AC ECU

Datum: 24. 10. 2026. Prohlédl jsem osm dodaných fotografií desky označené uživatelem jako AC ECU. Originály zůstaly beze změny. Neproběhla žádná manipulace s deskou, měření, napájení, reset, připojení ECU ani úprava dalších reportů.

## Hlavní závěr

Fotografie jasně potvrzují označení procesoru `Infineon SAK-C167SR-LM` a samostatnou součástku s viditelným označením `8.0000`. Nepotvrzují však, že tato součástka je skutečně připojena na `XTAL1/XTAL2` procesoru, ani nedokládají úrovně resetových strapů `P0.15–P0.13`. Skutečné `fCPU` proto z fotografií určit nelze.

Přesná varianta `SAK-C167SR-LM` má podle produktové tabulky Infineonu limit 25 MHz. Pokud by aktivní vstup byl 8 MHz, aritmetický výsledek módu `CLKCFG=111` je 32 MHz, tedy nad specifikovaným limitem této varianty. Tento režim nelze pro tuto desku označit za potvrzenou ani specifikovanou frekvenci. Hodnota `8.0000` a výchozí strap procesoru samy nestačí.

## Co je vidět na fotografiích

| Fotografie | Pozorování | Důvěra |
|---|---|---|
| `IMG_20261024_123632_467.jpg` | Čitelné označení `SAK-C167SR-LM`, řádek `GA-T`, značení Siemens; pouzdro má vývody na čtyřech stranách. Při čitelném nápisu je viditelný zkosený roh a malá značka u dolního levého rohu, konzistentní s pinem 1. | Vysoká pro typ čipu; středně vysoká pro orientaci pinu 1, protože pouzdro má i další tmavé výrobní důlky. |
| `IMG_20261024_123638_835.jpg` | Druhý pohled potvrzuje stejné označení procesoru a rozložení desky. | Vysoká pro typ čipu. |
| `IMG_20261024_123712_950.jpg` | Na kovové součástce je čitelný nápis `8.0000`; jsou vidět její pájecí vývody. | Vysoká pro viditelné označení; střední pro interpretaci jako 8MHz zdroj, protože označení součástky ani její výrobní list zde ověřen nebyl. |
| Zbývající pohledy (`123635`, `123643`, `123649`, `123702`, `123721`) | Doplňují úhly a další části téže dodané desky; neukazují jednoznačný elektrický spoj od krystalu k pinům procesoru ani čitelné úrovně strapů. | Nízká pro elektrické propojení. |

Pozice součástky vedle CPU není důkazem její funkce. V žádném snímku není vidět souvislá, jednoznačně sledovatelná cesta od obou vývodů součástky `8.0000` až k vývodům procesoru `XTAL1/XTAL2`; odlesky, zalakování, via a překryté vrstvy brání bezpečnému přiřazení netu.

## Orientace pouzdra a čísla pinů

Oficiální datasheet zobrazuje pouzdro `P-MQFP-144-8` shora s pinem 1 vlevo nahoře. Fotografie s čitelným označením procesoru je vůči tomuto výkresu otočená přibližně o 90° proti směru hodinových ručiček: značka pinu 1 je při čitelném nápisu vlevo dole a pin 109 odpovídá hornímu levému rohu. V této orientaci vycházejí následující polohy:

| Signál | Číslo pinu dle datasheetu | Poloha v orientaci fotografie |
|---|---:|---|
| `P0.13` = `P0H.5` = `AD13` | 115 | levá hrana pouzdra, 7. vývod od horního konce při počítání pinu 109 jako prvního |
| `P0.14` = `P0H.6` = `AD14` | 116 | levá hrana, 8. vývod od horního konce |
| `P0.15` = `P0H.7` = `AD15` | 117 | levá hrana, 9. vývod od horního konce |
| `XTAL2` | 137 | levá hrana u dolního levého rohu |
| `XTAL1` | 138 | levá hrana u dolního levého rohu |
| `RSTIN` | 140 | levá hrana poblíž dolního levého rohu |

Tato mapování jsou převzata z výkresu Figure 2 a pinové tabulky Table 2 datasheetu. Označení `P0.15–P0.13` je v datasheetu svázáno s resetovanou konfigurací `CLKCFG`; fyzické číslo pinu zůstává 115/116/117 i po otočení desky. Lokální render výkresu je [mqfp144_pinout.png](reference/mqfp144_pinout.png).

Na fotografiích jsou jednotlivé jemné spoje z levé hrany procesoru vidět jen částečně. Nelze bez přímého sledování nebo měření určit, zda každý z pinů 115–117 vede na pull-up, pull-down, jiný obvod, nebo sdílenou sběrnici. Z žádného snímku tedy neurčuji hodnotu bitů `CLKCFG`.

## Důsledek pro fCPU a důvěra v závěr

- **Vysoká důvěra:** procesor je označen `SAK-C167SR-LM`; na desce je součástka označená `8.0000`.
- **Středně vysoká důvěra:** při zvolené orientaci fotografie je pin 1 vlevo dole; oficiální výkres pak umisťuje `P0.13/P0.14/P0.15` na piny 115/116/117 na levé hraně. Číslování pinů je ověřené v datasheetu; orientace značky v fotografii je méně ostrá než nápis čipu.
- **Nízká / neurčená důvěra:** `8.0000` je aktivní clock vstup tohoto CPU; resetové úrovně `P0.15–P0.13`; skutečná hodnota `fCPU`. Žádný z těchto údajů nelze vyčíst z fotek.
- **Riziko interpretace:** stejné fotografie ani viditelný typ čipu nedokazují, že tato konkrétní deska je fyzickým zdrojem dumpů `own_0`, `OK4326` nebo `AC4329`. V sadě není identifikační štítek ECU, který by tato zařízení svázal.

## Jaké pasivní ověření by chybělo

Na odpojené a nenapájené desce by ohmmetrem/continuity šlo nejprve ověřit vývody `8.0000` vůči pinům 137/138 a zmapovat piny 115/116/117 k pasivním pull-up/pull-down součástkám a napájecím referencím. Součástí by bylo nezávislé potvrzení značky pinu 1 a kontrola z druhé strany PCB. Takové měření by ověřilo zamýšlené propojení desky, nikoli samo o sobě skutečné kmity krystalu nebo resetem zachycenou úroveň pinů.

Skutečný režim `CLKCFG` by se definitivně potvrdil čtením resetového latch `RP0H` po startu nebo vysokoimpedančním odečtem úrovní pinů 115–117 během resetu. To jsou další pozorovací kroky; při tomto auditu neproběhly. Report žádné takové měření ani frekvenci netvrdí.

## Primární reference

- [Infineon C167CR/C167SR Data Sheet V3.3](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf?fileId=db3a304412b407950112b4361fac649a): Table 1 na tištěné s. 6 uvádí `SAK-C167SR-LM` 25 MHz a `SAK-C167SR-L33M` 33 MHz; Figure 2 na s. 8 zobrazuje top-view pouzdra `P-MQFP-144-8`; Table 2 na tištěných s. 14–15 uvádí pinová čísla `P0H`, `XTAL1/XTAL2` a `RSTIN`; Table 15 na tištěné s. 67 spojuje `P0.15–P0.13` s `CLKCFG` a režimy generování hodin.
- Dodané fotky: `C:/Users/Lukasbertone/Desktop/fotky PCB ECU klíma/IMG_20261024_123632_467.jpg` až `IMG_20261024_123721_301.jpg` (osm souborů uvedených v zadání).