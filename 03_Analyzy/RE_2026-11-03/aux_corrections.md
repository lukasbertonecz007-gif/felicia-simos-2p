# Další tabulky a přesná korekce hlavní matice

3. 11. 2026. Analýza pokračuje z existujících souborů. Úplný společný program se studuje v OK4326/AC4329; původní standardní BIN se neopravuje. Původ jednotlivých instrukcí a shoda dat jsou oddělené v [source_provenance.md](source_provenance.md).

## Šest dalších struktur, 120 buněk

| Tabulka | Data | Osa/osy (offset v souboru) | Doložená softwarová návaznost |
|---|---|---|---|
| `0x11052` | 8×u8 | `0x105EC`, 8×u8 | Z lookupu podle `E252` vzniká `F746 = výsledek << 3`; přičítá se k hodnotám použitým v časování CC0/CC3. |
| `0x1104A` | 8×u8 | `0x107B2`, 8×u8 | Výsledek podle `E254` se zvětší o 128 a násobí jím další lookup v přípravě korekce `E291`. |
| `0x114D4` | 8×8 u8 | `0x10B58`, 8×u16 LE; `0x108C3`, 8×u8 | Vstupy `E1EE` a `E28D`; výsledek vstupuje do `E122` a výpočtu `E291`. |
| `0x11E9C` | 8×u16 LE | `0x10661`, 8×u8 | Jiná větev výpočtu `E0E6` podle `E253`, ještě před násobením a přičtením `F746`. |
| `0x10C33` | 16×u8 | `0x105F5`, 16×u8 | Převod `((F7AE & 0x3FF) >> 2)` do `E254`, následovaný kontrolami a náhradními hodnotami. |
| `0x10E7C` | 16×u8 | `0x10A52`, 16×u16 LE | Převod `(F7B0 & 0x3FF)` do `E253`, následovaný kontrolami a náhradními hodnotami. |

Všechny tyto tabulky i jejich osy jsou přímo z BIN a jsou shodné ve vlastním 4326, OK4326 a AC4329. [Úplné hodnoty, osy a hash každého obrazu](aux_corrections.json). Společně s předchozími šesti strukturami obsahuje [sjednocený katalog](raw_map_catalog.json) **12 struktur a 692 buněk**. Fyzikální jméno každé tabulky zatím není doložené; katalog rozlišuje strukturu od přiřazení k motoru.

## Korekční koeficient E291 už má přesný matematický význam

Raw helper `01:C11A` na rozdíl od dřívějšího ověření `C106/C160` provádí:

```text
F6 FC 0C FE   MOV MDH,R12
F2 07 1C FF   MOV MDL,ZEROS
7B DD         DIVLU R13
5D 02         JMPR NV,...
F2 07 1E FF   MOV MDL,ONES      ; saturace při overflow
F2 F4 0E FE   MOV R4,MDL
7C 84         SHR R4,#8
DB 00         RETS
```

Pro nenulový unsigned dělitel je výsledek přesně:

```text
C11A(a,b) = min(255, floor(256*a/b))
```

Malý model skutečných uvedených instrukcí souhlasil s algebraickým zjednodušením v **10 210 případech**, včetně hran a saturace. Není to spuštění na fyzickém CPU; nulový dělitel je mimo model. Bajty helperu jsou shodné ve všech třech obrazech. [Reprodukční skript](../../04_Skripty/verify_aux_corrections_2026_11_03.py).

Na referenčním callsite `0x418E–0x41A2` jsou argumenty odvozené z konstant a `E122`. Při bootovém `DPP0=4` se ROM operand `0x0193` mapuje na `0x10193` a operand `0x01A5` na `0x101A5`; jejich byty jsou 91 a 0. Po přičtení `0x016C = 364` a násobení jmenovatele dvěma proto platí, pokud se vstupní word aritmetika nepřetočí:

```text
E291 = min(255, floor(256*455 / (2*(E122+364))))
E0F0 = min(65535, floor(E0EE*(2*E291)/256))
```

`E0EE` je výstup hlavní tabulky `0x11EAC`. **Hodnota E291=128 tedy znamená přesně násobek 1**. Jde o doloženou bezrozměrnou korekci hlavní tabulky; není to převod jejího výsledku na milisekundy.

| E122 (raw příklad) | E291 | Násobek E0EE před celočíselným ořezem |
|---:|---:|---:|
| 40 | 144 | 1,125 |
| 91 | 128 | 1 |
| 144 | 114 | 0,890625 |
| 200 | 103 | 0,8046875 |
| 400 | 76 | 0,59375 |

Příklady jsou syntetické raw vstupy, nikoli naměřené hodnoty motoru. Z rozsahů tabulek lze odvodit konzervativní `E122 <= 255+254 = 509`, takže jmenovatel této cesty zůstává kladný a nepřeteče. Úplný řetězec se zde dokládá v OK4326/AC4329: vlastní `0x4132` patří do FF bloku. Samotný helper a všechny uvedené kalibrační tabulky jsou ve vlastním obrazu přítomné.

`E122` se v referenčním kódu skládá z `E254`, škálovaného výstupu `0x114D4` a kalibračního bytu `0x101A5`, s unsigned saturujícími součty přes `BF6A`. `E28D` na `0x15570–0x1557C` vzniká jako absolutní rozdíl bytů `E253` a `E254` přes `BF C8`. Je to konkrétní návaznost dvou převodních tabulek na korekci hlavní matice. Přiřazení k teplotám bude vyžadovat propojení s konkrétní diagnostickou skupinou; samotná konstanta 364 k tomu nestačí.

## Přičítaná tabulka F746

Na `0x43DE–0x43F6` a znovu `0x7C54–0x7C6C` se podle `E252` interpoluje tabulka `0x11052`. Její hodnoty jsou:

```text
191, 89, 57, 40, 30, 22, 18, 15
```

Před uložením do `F746` se výsledek násobí osmi. Jde tedy o rozsah **120–1528 raw kroků**, který se pak přičítá k dalším hodnotám pro porovnávání s T1. To určuje softwarové měřítko tohoto přičítaného členu; absolutní délka kroku a pojmenování připojeného akčního členu z této tabulky samy neplynou. Dřívější [CAPCOM důkaz](../RE_2026-10-24/capture_compare_path.md) popisuje přičtení k T1 a zápisy CC0/CC3.

## Co tato práce řeší

Nové čtení čipu není podmínkou tohoto rozboru: úplné referenční obrazy obsahují potřebné instrukce, kalibrační tabulky jsou přímo ověřené ve vlastním dumpu. FF mezery zůstávají samostatnou otevřenou otázkou skutečného obrazu a jeho běhu. Nevznikla žádná upravená EPROM ani soubor určený k zápisu do ECU.
