# Diagnostická vazba RAM korekcí předstihu klepáním

Datum: 4. 11. 2026. Omezený read-only rozbor čtyř skupinových výstupů v AC4329 a jejich zdrojových RAM bajtů. Nebyla připojena ECU, hardware, K-Line, COM port, programátor ani nativní diagnostické UI.

## Výsledek

Příručka pro skupiny 015 a 016 popisuje pole 3 a 4 jako snížení úhlu předstihu při regulaci klepání, udávané ve stupních na klikovém hřídeli. Firmware skládá tato pole ze čtyř RAM bajtů E2E9–E2EC přes mezilehlé bajty F6A2–F6A5 a poté je kopíruje do diagnostických slotů E67C/E67D:

| Skupina | Pole 3, E67C | Pole 4, E67D |
|---:|---|---|
| 015 | E2E9 → F6A2 | E2EC → F6A5 |
| 016 | E2EA → F6A3 | E2EB → F6A4 |

To propojuje E2E9–E2EC s diagnostickými hodnotami korekce předstihu při klepání. Report nepřiřazuje jednotlivý RAM bajt k jednomu konkrétnímu válci v páru a nevyvozuje z něj fyzické zapojení cívek.

## Kódová cesta

V cíleném C166 dekódování je dispatcher skupiny na adrese 019896 porovnává RL3 s 10 hexadecimálně a skáče na 019A9C pro skupinu 016. Porovnání RL3 s 0F na 01989E vede na 019AC0 pro skupinu 015.

Blok pro skupinu 015 čte F6A2 do E67C a F6A5 do E67D. Blok pro skupinu 016 čte F6A3 do E67C a F6A4 do E67D. Obě větve pokračují do stejného skupinového výstupu na 019E00.

Pomocná rutina v segmentu 01 na offsetu 6CA8 je volána z 005FE0, 005FEA, 005FFC a 00601C. V jejím bloku na 016CE8–016D04 jsou přesné kopie:

| Offset | Přenos |
|---:|---|
| 016CE8–016CEC | E2E9 → F6A2 |
| 016CF0–016CF4 | E2EA → F6A3 |
| 016CF8–016CFC | E2EB → F6A4 |
| 016D00–016D04 | E2EC → F6A5 |

Zdroje a mezilehlé buňky tak mají doložený software řetězec až po příslušné měřicí sloty. Přesný číselný převod bajtu na stupně není v tomto krátkém rozboru určen.

## Co říká servisní příručka

Originální strana 01-23 (PDF strana 29) uvádí:

- Skupina 015: pole 3 je snížení úhlu zážehu na 1. nebo 4. válci; pole 4 na 2. nebo 3. válci.
- Skupina 016: pole 3 je snížení úhlu zážehu na 2. nebo 3. válci; pole 4 na 1. nebo 4. válci.
- Obě pole se zobrazují jako hodnota v úhlech na klikovém hřídeli. Manuál zároveň výslovně říká, že diagnostika nerozliší, který ze dvou válců v páru je příčinou.

Lokální render stránky je [manual_groups_015_016.png](diagnostic_retard_reference/manual_groups_015_016.png).

## Meze závěru

Vazba na měřicí pole je staticky potvrzená z konkrétního group dispatcheru a kopií RAM bajtů. Nejde o živé měření. V Ghidra projektu nebyl nastaven DPP kontext, takže report nepřekládá tyto logické RAM operandy na neověřené fyzické bankové adresy. Diagnostický štítek neprokazuje, že E2E9–E2EC přímo řídí konkrétní zapalovací cívku nebo výstupní pin.

## Vstupy a reprodukovatelné podklady

| Vstup | Délka | SHA-256 |
|---|---:|---|
| Původní AC4329 BIN a read-only kopie AC4329.bin | 131072 B | 5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056 |
| MPI_Simos_2P.pdf | 8478785 B | 70cae5bf68e51c2562995861311d7e7ddae35437515c453ed502388a6464c7ca |

- Cílený Java probe: ProbeKnockRetardMeasurement04112026.java.
- Výstupní instrukční listing a status: ghidra_knock_probe/targeted_listing.tsv a ghidra_knock_probe/status.txt.
- Zdrojové manuálové řádky jsou v MPI_Simos_2P.pdf, strana 01-23; úplný původní PDF je [zde](../../02_Stazene_podklady/MPI_Simos_2P.pdf).
- Původní BIN a jeho Ghidra kopie mají shodný hash. Čtení Ghidra proběhlo přes -readOnly a -noanalysis; projekt nebyl uložen.
