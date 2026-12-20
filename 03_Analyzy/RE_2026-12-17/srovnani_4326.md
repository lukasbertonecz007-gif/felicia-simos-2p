# Kde V3 mění povel vstřiku oproti sérii

17. 12. 2026 · Felicia 136M · Simos 2P 5WP4326 · offline výpočet

**V3 umí změnit dávku i před sepnutím plné zátěže.** Při 4 000 ot/min a 92 kPa absolutního tlaku vychází v modelu o 2,82 % delší povel těsně pod prahem klapky a o 4,92 % delší po doběhnutí přídavku při plné zátěži. Procenta popisují délku interního povelu F742 včetně napěťového členu. Výkon, skutečné množství paliva a složení směsi z nich nelze určit.

[208 srovnání v CSV](srovnani_4326.csv) · [Přechod přes práh](prechod_4000.csv) · [Vliv předchozího tlaku](historie_tlaku.csv) · [Kontroly a SHA-256](kontroly_4326.json) · [Skript](../../04_Skripty/compare_virtual_4326_2026_12_17.py)

## Co dělají obě změny

V tabulce jsou počty časovače T1 pro povel vstřiku. Každý řádek začíná s čistým stavem simulátoru. MAP a poloha klapky jsou samostatně zadané vstupy. Dosažitelnost jejich kombinací v autě není ověřená.

| Ot/min | MAP v kPa | Poloha klapky | Plná zátěž | Série | V1 | V2 | V3 | V3 vůči sérii |
|---:|---:|---:|:---|---:|---:|---:|---:|---:|
| 2 880 | 92 | 74,5° | ano | 1 891 | 1 897 | 1 909 | 1 909 | +0,95 % |
| 4 000 | 86 | 74° | ne | 1 781 | 1 781 | 1 781 | 1 781 | 0 % |
| 4 000 | 86 | 74,5° | ano | 1 928 | 1 947 | 1 966 | 1 966 | +1,97 % |
| 4 000 | 92 | 74° | ne | 1 878 | 1 878 | 1 878 | 1 931 | +2,82 % |
| 4 000 | 92 | 74,5° | ano | 2 033 | 2 054 | 2 074 | 2 133 | +4,92 % |
| 4 448 | 92 | 74,5° | ano | 2 131 | 2 153 | 2 181 | 2 265 | +6,29 % |
| 5 216 | 92 | 72° | ano | 2 010 | 2 037 | 2 064 | 2 144 | +6,67 % |

- Série → V2 izoluje křivku `10C50`. Při 4 000 ot/min a 92 kPa přidá po ustálení 41 T1. Těsně pod prahem po startu z nuly je rozdíl nulový ve všech 104 zkoušených dvojicích otáček a tlaku.
- V2 → V3 izoluje 18 změněných slov základní mapy `11EAC`. Pod prahem se výsledek liší v 54 ze 104 bodů. V uvedeném bodě jde o 53 T1 pod prahem a 59 T1 při plné zátěži. Rozdíl zahrnuje i další přepočty dávky. V součtu je při plné zátěži změna proti sérii 41 + 59 = 100 T1.
- [Průchod při 4 000 ot/min](prechod_4000.csv) drží tlak na 92 kPa. Při přechodu E275 ze 148 na 149 krok 4 teprve čeká na časovač. Krok 5 povolí přídavek. Po návratu na 148 v kroku 12 příznak zhasne ihned. U V3 přídavek E0FE klesá přes 382, 300, 218, 136 a 54 na nulu v kroku 17. Rozdíl 53 T1 v základu zůstane při stejném MAP. Kroky nemají přiřazený čas v sekundách.
- Ve všech 2 110 párovaných krocích na každý obraz se shodují mimo jiné E2C4, E2C5, diagnostický bajt, povel prvního slotu i oba relativní výpočty časovače při stejných vstupech. Reálné klepání ani skutečný předstih vůči HÚ simulátor neurčuje.

## Proč předchozí zpráva uvádí 2 230 T1

Při 4 000 ot/min, 92 kPa a klapce 80° se podařilo zopakovat také [starší příklad](../../07_Testy_programatoru/5WP4326_WOT_V3/OVERENI.md). Stejné palivové obrazy dávají při změně předpokládaných adaptací následující hodnoty.

| Modelové korekce | Série | V1 | V2 | V3 |
|---|---:|---:|---:|---:|
| E144 = 4 096 a E13E = 0 | 2 033 | 2 054 | 2 074 | 2 133 |
| E144 = 4 224 a E13E = 32 | 2 127 | 2 148 | 2 170 | 2 230 |

Pro V3 se v obou případech shodují E0F0 = 1 787 a G = 2 280. Do násobení G/2 048 jde poprvé 1 787, podruhé `floor(1787 × 4224 / 4096) + 32 = 1874`. Po celočíselném násobení a přidání 144 T1 vyjdou oba výsledky. Skutečné aktuální adaptace vozu neznáme. [Pořadí operací v kódu](../RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md)

## Předchozí zatížení může výsledek změnit

V příkladu [3 168 ot/min a 98 kPa](historie_3168.csv) se nejprve drží deset kroků 97 nebo 99 kPa a potom dvacet kroků 98 kPa. Klapka zůstává na 74,5°. U každé větve se posledních deset výsledků shoduje.

| Předchozí MAP → cílový MAP | E291 série | E0F0 série | Série T1 | V3 T1 | Rozdíl T1 |
|---|---:|---:|---:|---:|---:|
| 97 → 98 kPa | 114 | 1 744 | 2 044 | 2 108 | 64 |
| 99 → 98 kPa | 115 | 1 760 | 2 062 | 2 108 | 46 |

Příčina je v [teplotní korekci](../RE_2026-12-04/audit_kalibraci.md). Předchozí E0F0 určuje vstup do `114D4`. U série vrací tato tabulka 39 nebo 38. Celočíselný přepočet vrátí příslušný E291 a stejný E0F0 i v dalším kroku. V3 v tomto bodě končí v obou případech na E291 = 115, E0F0 = 1 777. Při 4 000 ot/min a 92 kPa vychází pro oba obrazy jediné řešení E291 = 117.

Skript zkusil všech 256 možností E291 pro každou ze 104 dvojic otáček a MAP. Více hodnot, které po přepočtu samy sebe zopakují, vyšlo v 9 bodech série a 10 bodech V3. Při příchodu z tlaku o 1 kPa nižšího a vyššího vznikly různé povely v 6 bodech série a 7 bodech V3. U tří bodů na horním uzlu 104 kPa se druhé řešení tímto postupem neprojevilo ani v jednom obrazu. Jde o výsledek vybraného modelu s pevnými teplotami a zadaným tlakem. Záměrnou hysterezi v ECU ani výskyt v provozu tím nelze prokázat.

## Rozsah a reprodukce

Z kořene projektu spusť `python -B -X utf8 04_Skripty/compare_virtual_4326_2026_12_17.py`. Skript kontroluje otisky souborů a všechny rozdíly oproti OK4326. Kromě dvou palivových oblastí se liší jen uložený kontrolní součet. Z vlastní 4326 pochází shodná horní polovina včetně tabulek. Složený průchod používá úplný OK4326 kvůli mezerám FF ve spodním kódu vlastního čtení. [Hranice modelu a zdroje kódu](../RE_2026-12-16/virtualni_ecu/rozbor.md)

Model používá vodu 80,25 °C, sání 30 °C, E25A = 92 kPa, 13,8 V, režim 3, E0F2 = E10C = 0 a neutrální korekci prvního slotu. D a P jsou pevné testovací vstupy pro porovnání shody. Mřížka používá vždy polohu o jeden krok pod prahem `10CE0` a přesně na prahu. Ukládá desátý krok po ověření shody posledních tří výsledků palivové větve. Na každém kroku proběhla i kontrola proti samostatnému aritmetickému přepočtu. Počet doložených softwarových funkcí zůstává [172/184](../RE_2026-12-03/prehled_inventury.md).
