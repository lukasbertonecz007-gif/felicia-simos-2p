# Palivový násobitel: počáteční4096, skutečný2048 a dvě nové korekce

4. 11. 2026. Offline rozbor úplných OK4326/AC4329 referencí a zachovaných kódových/datových částí vlastního obrazu. [Raw a modelový audit](fuel_factor_paths.json), [cílený Ghidra výpis](fuel_factor_probe/targeted_listing.tsv), [hashe před/po](fuel_factor_probe/verification.json). Nevznikl změněný BIN a nebyl ovládaný hardware.

## Důležitá oprava předchozího výkladu

Nastavení `E0EC=4096` na4876–487A samo o sobě **neznamená dvojnásobný vstřik** v normální výpočetní větvi. Na454E se E0EC načte do R12 a instrukce4552 `7C1C` provede `SHR R12,#1`. Teprve potom se přidávají další členy a výsledný násobitel se na45E4–45E8 dělí2048.

```text
4876 E6F40010    MOV R4,#4096
487A F6F4ECE0    MOV E0EC,R4
...
454E F2FCECE0    MOV R12,E0EC
4552 7C1C        SHR R12,#1
4554 F2FDF2E0    MOV R13,E0F2
4558 DA016ABF    CALLS01:BF6A
...
45E0 F2FDECE0    MOV R13,E0EC       ; už upravená hodnota
45E4 E6FE0008    MOV R14,#2048
45E8 DA0160C1    CALLS01:C160
```

Bez přídavků tedy vychází `(4096>>1)/2048 = 1`. Dřívější příklad „setup4096 ⇒8 µs na lookup krok“ vynechal SHR a pro tuto cestu je opravený. Matematický faktor2 by odpovídal **efektivní** hodnotě4096 až u spotřebitele45E0, nikoli samotnému počátečnímu zápisu4096.

Tato cesta platí při `FD12.1=0`; druhá větev4442 má jiný výpočet. Volba fyzikálního názvu bitu se zde nepředpokládá.

## Jak vzniká efektivní násobitel

Označme X hodnotu E0EC na vstupu do tohoto výpočtu, v výsledek mapy11448 a r výsledek otáčkové křivky112BA. HelperC080 provede přesně:

```text
q = floor(v*r/256)
G0 = sat_u16(sat_u16(floor(X/2) + E0F2) + 8*q)
```

Při `FD2E.1=1` se k G0 přičte podepsaná korekce `8*(z−128)` z lookupu10D6B, omezená do0..65535. Jinak se přičte `floor(E0FE/2)` se saturací. Tento výsledekG se uloží zpět do E0EC. Spotřebitel používá `G/2048`.

C080 nejprve oba argumenty zero-extenduje jako u8, násobí a vezme horní byte dolního wordu produktu. Pro všech **65 536 u8 dvojic** byl porovnán instrukční model s `floor(v*r/256)`; žádný přídavek pro zaokrouhlení se nepoužívá.

## Matice11448: tlak a výškový korekční signál

Nový objekt je8×8u8, interpolující. Řádková osa108A8 přijímá E25A, který diagnostická skupina006 označuje jako korekční koeficient nadmořské výšky; jeho číselná fyzikální škála zůstává neurčená. Sloupcová osa108B1 přijímá E258, absolutní tlak v sání.

| E25A raw / tlak | 20 kPa | 32 kPa | 44 kPa | 56 kPa | 68 kPa | 80 kPa | 92 kPa | 104 kPa |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|112|17|13|12|9|9|0|0|0|
|124|16|13|11|9|9|0|0|0|
|136|13|12|9|8|8|6|0|0|
|148|13|11|8|7|7|6|0|0|
|160|12|10|7|6|6|6|5|0|
|172|11|9|6|6|5|5|5|0|
|184|0|0|0|0|0|0|0|0|
|196|0|0|0|0|0|0|0|0|

Tabulkové hodnoty i osy jsou shodné v own/OK/AC. Konzument4508–454A je ověřený v úplných OK/AC referencích; vlastní dump má v4500–453F FF blok, přestože data i následná normalizace jsou zachované. Nulové buňky znamenají nulový příspěvek tohoto členu, nikoli vypnutí základní dávky paliva.

## Křivka112BA: otáčková váha matice

Nový interpolující objekt8×u8 používá E24E a osu1082E:

| RPM |800|1216|1696|2240|3104|4352|5440|5824|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| r raw |255|255|255|255|239|199|172|150|

Vliv společné dvojice do násobitele je `q/256`, kde `q=floor(v*r/256)`. Nejvyšší tabulkové v=17 a r=255 dávají q=16, tedy příspěvek **+6,25 procentního bodu** do `G/2048` vůči neutrálnímu základu. Byte255 není přesný faktor1: například17×255/256 se usekne na16. Ostatní členyG a finální saturace tím nejsou vyloučené.

## Křivka10C50: přesná steady-state normalizace

Při zapnuté podmínceFD16.10 vytvoří lookup cílové `E0FE=16*v`; skutečné E0FE na cíl rampuje. Pokud je výše uvedená větevFD2E.1=0 a rampa dosáhne cíle, přidává se doG přesně `8*v`. Příspěvek do násobitele je tedy:

```text
delta_multiplier = v/256
1 raw krok v = 0,390625 procentního bodu příspěvku
```

Ve standardních obrazech mají všechny uzly v=23, což znamená příspěvek8,984375 procentního bodu. Platný stažený50.TUN má `[23,23,23,23,23,23,23,24,25,26,27,28,29,30,31,31]`; maximum je **31=0x1F**, nikoli32. Maximum příspěvku tedy činí12,109375 procentního bodu. S jinak neutrálními členy by poměr celých násobitelů byl287/279, tedy přibližně+2,867%; nejde o důkaz výkonu ani doporučení kalibraci přenášet mezi4352 a4326.

[Všechny RPM uzly a podmíněné srovnání](10C50_steady_gain_reference.csv). Fyzikální význam aktivujícího bituFD16.10 se posuzuje samostatně; tento aritmetický výsledek platí i bez jeho pojmenování.

## Neutrální reference hlavní tabulky11EAC

Při X=4096, nulových přídavcíchE0F2/q/E0FE, FD2E.1=0, E291=128, E144=4096, F69C=128, nulových dalších offsetech a k=ROM10194=0 vznikne `E0E8=max(288,E0EE)`. Model to ověřil pro všech65 536 u16 vstupů. Všech256 skutečných buněk11EAC má hodnoty334..2350, takže v této referenci minimum nezasáhne a **E0E8 je přesnou kopií lookup hodnoty v počtechT1**.

Je to výslovně definovaný softwarový referenční stav, nikoli pozorovaný stav RAM při chodu motoru. Jedna konkrétní ROM buňka má mimo svůj uzel také interpolační váhu; skutečný pulz zahrnuje další korekce a napěťový přídavekF746.

[CSV všech256 buněk s RPM/kPa a referenčním převodem](11EAC_neutral_reference.csv) má časový sloupec označený `nominal_base_ms_if_T1_4us`: rozsah1,336..9,400ms je podmíněný nominálním krokemT1=4µs. PočtyT1 a sekundy se tím nezaměňují; takt nebyl elektricky změřen.

## Pořadí producerů

Producer15000 ukládá do jedné FIFO postupně eventy11,12,13. V normálním DPP2=6 tabulka186AA mapuje11→15160,12→8390,13→4442. Handler15160 volá4110 a pak482C, který připravuje počáteční E0EC; pozdější event13 provádí půlení a výsledný palivový výpočet. Při plné frontě existují větve zahazování položek. Pořadí proto předpokládá obslouženou FIFO bez přetečení a nevydává se za živý trace nebo celoprogramový invariant.

Audit obsahuje21 společných raw kotev,4 kontroly producerů v úplných referencích, datové/osové readbacky a dva uvedené aritmetické modely. [Reprodukční skript](../../04_Skripty/verify_fuel_factor_paths_2026_11_04.py).
