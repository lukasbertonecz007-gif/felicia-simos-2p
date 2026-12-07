# C166 lookup helpery: rozložení a celočíselná aritmetika

Datum: 23. 10. 2026. Rozsah: statická kontrola raw bajtů tří 128KiB EPROM obrazů, byteově ověřeného Ghidra final listingu a instrukční dokumentace C166/C167. Nebyl spuštěn motor ani hardware; výstup není simulátor motoru.

## Závěr

Struktura staré tabulky 16×16 je ve volacím kódu potvrzena: index první osy je řádek a index druhé osy je sloupec. Pro volání na 0x041D4 se první osa prohledává jako 16bitová tabulka od 0x1099A a druhá jako 8bitová tabulka od 0x107A1. Přijde-li první souřadnice přes E002 a druhá přes E258 nebo E01B, odpovídá starému pořadí „řádky první osa, sloupce druhá osa“. Názvy „RPM“ a „zatížení“ zůstávají přiřazením podle okolního softwarového kontextu, nikoli významem, který by dokazoval samotný lookup helper. Jednotky ani fyzikální význam výsledku z těchto helperů určit nelze.

Interpolace není výpočet v plovoucí desetinné čárce. Je to posloupnost unsigned 16bitových rozdílů, 16×16bitového unsigned násobení, unsigned 32/16 dělení s celočíselným podílem v MDL a následného sčítání nebo odčítání tohoto podílu. Není vložen žádný člen pro zaokrouhlení. 2D lookup nejdříve celočíselně interpoluje sloupce v každém řádku a potom celočíselně interpoluje mezi řádky, takže se truncation uplatní v každém stupni zvlášť.

## Vstupy a shoda obrazů

Všechny tři obrazy mají 131 072 B. SHA-256:

| Obraz | SHA-256 |
|---|---|
| own_0 | 67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06 |
| OK4326 | c852f0d413a6c8b5bdb2dda33b7c1fd7010ce78a486fbec67e8ca70bec179fa7 |
| AC4329 | 5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056 |

Kód helperů a interpolátorů v rozsahu 0x1C264–0x1C4B9 je bajtově shodný ve všech třech souborech (SHA-256 rozsahu d65db24a8874e004d1160264424170f118e1046551f724765a867d3938e8f717). Shodné jsou také callsite sekvence 0x041A6–0x041DB, popisy obou os a 512B oblast matice 0x11EAC–0x120AB. Ghidra final export ověřil všech 131 072 bajtů každého obrazu a jeho 9 probe adres na obraz; Ghidra status ale uvádí DPP_context=UNKNOWN_NOT_INJECTED. DPP mapování níže jsem proto odvodil z raw startup instrukcí a pravidel výrobce, ne z automatického Ghidra kontextu.

## Volací cesta hlavní matice

Ve všech třech obrazech jsou na těchto offsetech stejné raw instrukce:

| Offset | Raw bajty | Ověřené použití v cestě |
|---|---|---|
| 0x041A6 | E6 FC 9A 09 | MOV R12,#0x099A |
| 0x041AA | F2 FD 02 E0 | MOV R13,0xE002; 16bitový vstup první osy |
| 0x041AE | DA 01 B4 C2 | CALLS 01:C2B4 |
| 0x041B2 | 8A 17 07 B0 | JB bitoff 0x17, bit 11, k druhé větvi |
| 0x041B6 | E6 FC A1 07 | MOV R12,#0x07A1 |
| 0x041BA | C2 FD 58 E2 | MOVBZ R13,0xE258; druhý vstup zero-extend byte |
| 0x041BE | DA 01 54 C3 | CALLS 01:C354 |
| 0x041C4 | E6 FC A1 07 | MOV R12,#0x07A1 |
| 0x041C8 | C2 FD 1B E0 | MOVBZ R13,0xE01B; druhý vstup zero-extend byte |
| 0x041CC | DA 01 54 C3 | CALLS 01:C354 |
| 0x041D0 | E6 FC AC 1E | MOV R12,#0x1EAC |
| 0x041D4 | DA 01 2C C4 | CALLS 01:C42C |
| 0x041D8 | F6 F4 EE E0 | MOV 0xE0EE,R4; uloží výsledek helperu |

JB je podle instrukčního formátu C166 „jump if bit set“. Raw formát 8A QQ rr q0 dává QQ=0x17 a bit=0xB. Pravidlo bitoff výrobce mapuje bitoff 0x17 na RAM word 0xFD00+2×0x17=0xFD2E, takže podmínka je bit FD2E.11. Je-li bit nastaven, cesta skočí na 0x041C4 a použije E01B; jinak použije E258. Identita tohoto řídicího bitu ani fyzikální význam obou vstupů zde nejsou pojmenovány.

Startup kód na 0x017A9E nastavuje DPP0=4, DPP1=5 a DPP2=6; ve finálním listingu není nalezen zápis do DPP3. C167 po resetu nastavuje DPP3=3. Podle pravidla dlouhé adresace C166/C167 se 16bitová long adresa 0x099A v DPP0 stránce 4 mapuje na 0x1099A; 0x07A1 na 0x107A1; a 0x1EAC na 0x11EAC. E002, E258, E01B, F66x a FE0E jsou v DPP3 stránce, která se při výchozím DPP3=3 mapuje identicky. Převod ukazuje CPU data-space adresaci; vztah adresy procesoru k pinům a dekódování konkrétní desky nebyl měřen.

## Hlavičky os a pořadí matice

Raw data v každém obrazu:

| Oblast | Hlavička | Body |
|---|---|---|
| 0x1099A | little-endian u16 count = 16 | 16 little-endian u16: 448, 768, 1088, 1408, 1696, 1920, 2144, 2240, 2528, 2880, 3168, 3488, 4000, 4448, 5216, 5856 |
| 0x107A1 | u8 count = 16 | 16 u8: 28, 40, 52, 64, 76, 88, 100, 112, 124, 136, 148, 160, 172, 184, 196, 208 |
| 0x11EAC | bez hlavičky v lookup helperu | 256 u16 little-endian, 512 B celkem, konec 0x120AB |

Axis helper C2B4 čte word count a word body; C354 čte byte count a byte body. Přiřazení callsite proto je: axis1 = u16 descriptor at 0x1099A, index ve F66F; axis2 = u8 descriptor at 0x107A1, index ve F66E. C302 je alternativa u16 helperu pro axis2 a C264 u8 alternativa pro axis1.

Row-major pořadí je doloženo přímo u C42C:

1. MOVBZ načte axis2 count F670; MOVBZ načte axis1 index F66F.
2. MULU vytvoří axis1_index × axis2_count; MDL obsahuje dolní 16 bitů tohoto součinu.
3. MOVBZ načte axis2 index F66E; ADD R1,MDL přičte jej k součinu.
4. ADD R1,R1 vynásobí cell index dvěma a word se načte z R12+byte_offset.

Tedy cell index = řádek(axis1) × počet_sloupců(axis2) + sloupec(axis2). U C3DE, 8bitové 2D varianty, je stejný index bez ×2. U C3C4 je 1D word index ×2; u C3A8 je 1D byte index beze škálování.

## Význam osových helperů a clamp stav

| Helper | Raw chování doložené instrukcemi |
|---|---|
| C264 | u8 osu v R12; počet bodů je první byte; porovnává low byte R13; výstupní stav osy1 ve F66F/F66A/F66C |
| C2B4 | u16 osu v R12; počet bodů je první LE word; porovnává word R13; výstupní stav osy1 ve F66F/F66A/F66C |
| C302 | u16 osu v R12 pro druhou osu; výstupní stav ve F66E/F666/F668 a width F670 |
| C354 | u8 osu v R12 pro druhou osu; zero-extenduje low byte R13; stejná druhá-osová stavová pole |

První osa používá u8 index ve F66F, delta-input/span F66A/F66C a clamp bit 0xFD0C.2. Druhá používá u8 index ve F66E, F666/F668, count/row stride F670 a clamp bit 0xFD0C.3. Obě osy se prohledávají od nejvyššího bodu dolů. CMP/CMPB porovnává op1−op2; carry je nastaven při borrow a cc_NC znamená C=0, tedy unsigned greater-or-equal. Pro vnitřní interval helper uloží dolní index, input−lower a upper−lower. Při vstupu pod minimum nastaví index 0 a clamp bit; při vstupu na/za maximum nastaví index count−1 a clamp bit.

BCLR/BSET bajty 2E 06 / 2F 06 znamenají bitoff.2 s bitoff=0x06; 3E 06 / 3F 06 znamenají bitoff.3. C166 manual mapuje bitoff 0x00–0x7F na 0xFD00+2×bitoff, takže jsou to IRAM FD0C.2 a FD0C.3. C167 manual uvádí horní 256 B interní RAM FD00–FDFF jako bit-addressable. Tato pole nejsou MDH.2/MDH.3 ani SFR bity. Ghidra final zobrazuje stejnou adresu a odpovídá tomuto ručnímu dekódování raw opcode.

C3A8/C3C4 při clamp bitu osy1 přeskočí neighbor interpolation. C3DE/C42C obdobně testují clamp bit osy2 a pak osy1; na clamped ose použijí endpoint cell bez interpolation. U osy2 používají počet bodů F670 jako řádkový stride. Helpers ukládají osové indexy do byte polí, takže u u16-header variant jsou count/index stále zúženy na byte; současné osy mají pouze 16 bodů.

## Přesná interpolation aritmetika

C476 interpoluje podél osy1 z endpointů R4=y0 a R2=y1 s čitatelem F66A=dx a jmenovatelem F66C=span. C498 dělá stejný výpočet podél osy2 s F666/F668. Jejich raw instrukční jádro:

1. SUB R2,R4 spočítá y1−y0. cc_NC volí větev pro unsigned y1≥y0; při borrow se R2 neguje na absolutní unsigned rozdíl.
2. MULU R2,R5 vytvoří unsigned 16×16 součin, 32bit v MDH:MDL.
3. DIVLU R11 vydělí unsigned 32bitový dividend MDH:MDL unsigned 16bitovým spanem v R11. MDL dostane celočíselný podíl; MDH zbytek.
4. C476/C498 přičtou quotient k y0 pro rostoucí hodnoty nebo jej odečtou od y0 pro klesající hodnoty.

Tedy pro běžný validní interval:

    q = floor(abs(y1 - y0) * dx / span)
    result = y0 + q, pokud y1 >= y0
    result = y0 - q, pokud y1 < y0

Žádné zaokrouhlení na nejbližší, bias konstanta ani signed division nejsou v této sekvenci. DIVLU vrací integer quotient a remainder; následný ADD/SUB pracuje se 16bitovým R4. 2D helper nejprve volá C498 pro sousední sloupce v horním řádku a znovu pro dolním řádku, pak C476 mezi těmito dvěma řádkovými výsledky. Truncation tak nastane v horizontálním i vertikálním kroku; není to jediná přesná real-valued bilinear expression.

Osy v aktuálních obrazech jsou přísně rostoucí, takže vybrané spans nejsou nula. Kód po DIVLU nekontroluje V; nulový span nebo quotient overflow by tedy nebyl ošetřen touto cestou. Pro platné osové intervaly je dx≤span a abs(y1−y0)≤65535, takže quotient se vejde do MDL. Žádné fyzikální měřítko výsledku z tohoto chování neplyne.

## Potvrzené hranice a dekodér

- Raw code block C264–C4B9 je stejný v own_0, OK4326 i AC4329. Callsite sekvence 0x041A6–0x041DB, oba axis descriptors a 512B matrix 0x11EAC–0x120AB jsou také totožné.
- Starý disassembler může špatně vykreslit nepřímý registr: jeho cRw helper může z dvoubitového Ri pole vyrobit chybné R12. Příklad raw 48 5B na 0x1C2CC je v Ghidra final CMP R5,[R3]. Význam zde odvozuji z raw instrukce a Infineon operand/opcode pravidel, ne z Perl operand textu ani z UNVERIFIED decompileru.
- Všechny osy, adresy, indexy a cell values jsou bitově/wordově potvrzené. Pojmenování axis1=RPM, axis2=load je kompatibilní s dřívějším popisem a callsite order, ale raw kód neobsahuje engineering jednotky ani důkaz, co přesně E002/E258/E01B reprezentují.
- Nejde o model paliva, zapalování, motoru, checksumu ani chování auta. Žádná fyzikální jednotka nebo bezpečnostní závěr se zde nepřipisuje.

## Manuály

- [Infineon C167 Derivatives User's Manual V2.0](https://community.infineon.com/gfawx74859/attachments/gfawx74859/LegacyMicrocontrollers/6434/1/2594108.pdf): DPP/data-page addressing and reset values; MDH/MDL SFR addresses; internal RAM and bit-addressable FD00–FDFF; DPP0/1/2/3 reset values.
- [Infineon C166 Family Instruction Set Manual V2.0, March 2001](https://www.dtsheet.com/doc/1625391/c166-family-instruction-set-manual): byte/word MOV and indirect pointer increments; bitoff/bitaddr formats; cc_NC=unsigned greater-or-equal; MULU and DIVLU word widths and MD register outputs; branch and subtraction behavior. The linked copy is the Infineon-authored manual.
