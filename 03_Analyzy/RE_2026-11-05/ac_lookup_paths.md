# Úplný účet rozdílů 4326 a 4329

Úplný standardní obraz OK4326 a obraz AC4329 se liší ve **383 bajtech**. Ve vlastním 4326 je celá oblast kalibrace shodná s OK4326. Všechny rozdílné bajty mají přiřazenou strukturu nebo čtení v programu. Pro některé příznaky a interní signály dál chybí přiřazení ke konkrétnímu vstupu nebo provoznímu stavu.

| Kategorie | Bajtů |
|---|---:|
| Položky a hlavičky čtyř aktivních kopírovacích seznamů | 298 |
| Devět uložených adres v seznamu s nulovým počtem položek | 18 |
| Buňky sedmi tabulek a jeden bod osy | 37 |
| Pevné prahy, limity a další parametry | 25 |
| Změny v textových identifikátorech | 3 |
| Uložené CRC | 2 |
| **Celkem** | **383** |

Původní výřez CSV dál eviduje 82 bajtů mimo čtyři aktivní seznamy v oblasti kryté CRC. Obsahuje i 18 bajtů neaktivních položek a dva bajty textových identifikátorů uvnitř této oblasti. Text mění `6→b` v názvu `2p0s905*.DAT` na `10007` a `7014→7016` v řádku SIMOS 2P na `10082`. Třetí změna identifikace je `4326→4329` na `18006`. [Úplný CSV rozpis 383 adres](4326_4329_full_diff.csv) · [Výřez 82 adres](4326_4329_calibration_diff.csv) · [Strojový protokol](4326_4329_calibration_diff.json)

## Palivová matice 12498

Při `FD12.1=1` větev `444E–4472` předá čítač E0F4 do první osy `10B7C` a teplotní byte E253 do druhé osy `108E4`. Helper C42C načítá u16 buňku na `12498 + 2*(index_E0F4*10 + index_E253)` a interpoluje přes obě osy. Tím je doložen rozměr **10 × 10**, pořadí os i konec dat na `1255F`. Čtyři změněné buňky leží v posledním řádku.

| Teplota | 4326, řádek E0F4=13 | 4329, řádek E0F4=20 |
|---:|---:|---:|
| 20,25 °C | 1898 | 1536 |
| 54,75 °C | 1187 | 778 |
| 84,75 °C | 186 | 102 |
| 110,25 °C | 186 | 102 |

V předchozích devíti řádcích se buňky shodují. Změna posledního uzlu `10B90` prodlužuje interval interpolace mezi předposledním a posledním řádkem z 11–13 na 11–20 kroků čítače. Kód nuluje E0F4 mimo jiné na `7504` a `7AA4`. Po tomto výpočtu ho zvyšuje o jedna do saturace `FFFF`. Samotný zápis na `4500` je doložen v úplných referencích, protože tam má vlastní dump mezeru FF. Převod kroků na sekundy vyžaduje znát četnost volání v aktivním stavu.

Výsledek matice E0F8 vstupuje do výpočtu přes koeficienty E286, E285 a F69C. `44B0–44EE` po jejich započtení přidá základ 2048 a výsledkem násobí E0F0 s dělitelem 2048. Tím vzniká E0E6. Následují další kroky před dobou vstřiku E0E8. Čísla v matici tedy popisují vstup palivové korekce. Procentní změna finálního vstřiku závisí na těchto koeficientech a provozním stavu. [Raw kotvy, osy a celé matice](ac_lookup_paths.json) · [Dříve doložená cesta E0E6 → E0E8](../RE_2026-11-04/fuel_unit_chain.md)

## Další tři křivky

| Offset | Vstup | Doložené použití | Změna v 4329 |
|---|---|---|---|
| `10D55` | E253, −30 / 9,75 / 39,75 / 99,75 °C | `155BC–155D0` uloží hodnotu do F68B. `7A12` porovnává E24E s F68B. Druhý převod dává `floor(7500000/(32*raw))` do dvojice F748:F74A pro porovnání zachyceného intervalu. | Poslední bod 22→17, tedy **704→544 ot/min** ve škále E24E. Křivka je práh uvnitř sledovaného režimu. |
| `10E64` | E002, 800 / 1216 / 1696 / 2600 / 4500 / 5200 ot/min | `8F40–8F58` dává výsledek ×256 do E0A2 při FD18.15=0. `8F90–8F9A` ho přičítá k vybrané složce požadavku klapky. | 64→54 při 1696 ot/min a 96→89 při 2600 ot/min. |
| `10E6A` | Stejná osa E002 | Alternativní křivka do E0A2 při FD18.15=1. | Všechny buňky shodné. |

Volba větve i vlastní jednotky se odvozují z programu. F68B zde označuje dílčí prahový údaj, jehož účinek závisí na dalších stavových bitech. E0A2 používá interní jednotky požadavku, následný převod na naprogramovaný úhel klapky má vlastní mapu. [Cesta požadavku klapky](aux_throttle_tables.md)

## Devět adres za nulovým počtem

`5FE6` předá helperu `16CA8` logický pointer `02B0`, tedy při běžném DPP0=4 file offset `102B0`. Kód `16D28–16D3E` po pevném snapshotu načte počet jako u16 a kontroluje ho před čtením první adresy. Počet je ve vlastním 4326, OK4326, AC4329 i staženém 5WP4352 vždy **0**. Rozdílných 18 bajtů za hlavičkou tak smyčka touto cestou přeskočí. V AC4329 i 5WP4352 jsou v nich slova `F606 F607 FDF0 FDF1 F604 F605 F691 FD26 FD27`. Každé z nich je současně přítomné ve všech čtyřech aktivních seznamech AC4329. Tento souběh potvrzuje formát adres. [Aktivní seznamy](../RE_2026-11-04/ac_copy_lists.md)

Formát nepřímého adresování a bitových operandů vychází z dokumentace procesoru. [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

[Ověření čtyř nových tabulek](../../04_Skripty/verify_ac_lookup_paths_2026_11_05.py) · [Ověření úplného účtu bajtů](../../04_Skripty/verify_ac_residual_2026_11_05.py)
