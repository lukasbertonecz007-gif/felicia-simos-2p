# Diskrétní lookup helpers v AC4329

Datum: 4. 11. 2026. Read-only analýza cílených rutin C166 v existujícím AC4329 projektu. Žádný firmware nebyl importován ani změněn, Ghidra databáze nebyla uložena, hardware nebyl připojen.

## Výsledek

Pomocníci 1C4BA, 1C4E0 a 1C50A hledají v rostoucí ose dolní interval a vracejí jeho index. Výsledek je oříznutý na krajní uzly: pod nejnižším uzlem se vrátí index 0, na uzlu jeho vlastní index a nad nejvyšším uzlem index count−1. V těchto osových pomocnících se neprovádí interpolace. Následné funkce 1C532, 1C53E a 1C54A pouze načítají hodnotu z tabulky podle uloženého indexu či indexů.

Toto potvrzuje jak směr lower-bound hledání, tak chování na koncích os. Interpolační pomocníci 1C476 a 1C498 jsou samostatné rutiny a nejsou součástí této diskrétní větve.

## Jak funguje dolní interval

| Pomocník | Osa a vstup | Smyčka a výstup |
|---|---|---|
| 1C4BA | U8 count a U8 uzly od adresy v R12; hledaná hodnota z R13 | Uloží index do F66F. Začíná na posledním uzlu, snižuje ukazatel o 1 a porovnává hodnotu se současným uzlem. |
| 1C4E0 | U8 count a U8 uzly od R12; hledaná hodnota z R13 | Stejný dolní-interval algoritmus; uloží index do F66E a počet uzlů do F670. |
| 1C50A | U16 count a U16 uzly od R12; hledaná hodnota z R13 | Snižuje ukazatel o 2 bajty, porovnává slova a ukládá index do F66F. |

Při každém kroku kód před porovnáním posune ukazatel na předchozí uzel. Pokud hledaná hodnota není menší než uzel, instrukce JNC přeskočí větev a rutina vrátí právě jeho index. Pokud je menší, čítač klesne a smyčka pokračuje; po vyčerpání čítače se uloží nula.

Primární Infineon C166 Family Instruction Set Manual definuje CMP/CMPB jako odečtení op2 od op1 a nastavuje příznak C při borrow. Na tištěné straně 64 je formát CMPB Rb,[Rwi] uveden jako 49 n:10ii. Raw instrukce 49 AB proto znamená CMPB RL5,[R3]: n=10 určuje RL5 a nízký nibble B má tvar 10 11, tedy nepřírůstkový indirect operand přes R3. Obdobně 48 5B je CMP R5,[R3] podle formátu na tištěné straně 63. To potvrzuje, že CMP čte právě uzel, na který rutina předtím nastavila R3.

Ghidra final export AC4329 na 1C4CA zobrazuje CMPB RL5,[R3] a na 1C51C CMP R5,[R3], v souladu s raw bajty a manuálem. Starší Perl linear disassembler zobrazil u 49 AB registr R12; tento textový operand se pro určení ukazatele nepoužívá.

## Příklad s osou z větve 008C80

V calleru na 008C80 se před voláním 1C4BA nastaví R12=086C a hledaná hodnota se načte z RAM operandu E24E. Poté caller nastaví R12=13BA a zavolá 1C532, který načte bajt z tabulky na indexu F66F. Cílený výpis potvrzuje přímo instrukce:

| Offset | Instrukce | Účel |
|---:|---|---|
| 008C80 | MOV R12,#086C | adresa U8 osy |
| 008C84 | MOVBZ R13,E24E | U8 hledaná hodnota |
| 008C88 | CALLS 01C4BA | vybere dolní interval do F66F |
| 008C8C | MOV R12,#13BA | adresa U8 tabulky |
| 008C90 | CALLS 01C532 | načte tabulkový bajt |
| 008C94 | MOVB E2C3,RL4 | uloží lookup výsledek |
| 008CA2–008CA8 | ADDB RL4,#80; MOVBS R13,RL4; CALLS 01BF26 | převede posun s bias 80 na znaménkovou korekci a předá jej dál |
| 008CAC | MOVB E2C5,RL4 | uloží výsledek dalšího výpočtu |

Raw AC4329 bajty na file offsetu 1086C jsou 08 00 03 06 10 1B 5E 7D FA: count 8 a U8 uzly [0, 3, 6, 16, 27, 94, 125, 250]. Na file offsetu 113BA je osm bajtů 80. Jestli se logické adresy 086C a 13BA mapují právě na tyto file offsets, závisí na DPP0=4; DPP stav při tomto calleru nebyl potvrzen, proto je tato tabulka označena jako kandidátní fyzické mapování, ne jistý runtime pointer.

Pro osu [0, 3, 6, 16, 27, 94, 125, 250] byly všech 256 U8 vstupů porovnány s matematickou funkcí max(i: axis[i] <= x), omezenou na platné indexy. Všechny výsledky souhlasily. Například 2→0, 3→1, 5→1, 6→2, 15→2, 16→3, 249→6, 250→7 a 255→7. S kandidátní tabulkou plnou 80 vrací lookup 80 pro jakýkoliv z osmi indexů; následné ADDB 80 přeteče do 00 a MOVBS předá nulový znaménkový posun. To platí pod podmínkou, že DPP mapuje oba logické ukazatele na uvedené raw oblasti.

## Funkce načítající tabulkové hodnoty

| Pomocník | Operace |
|---|---|
| 1C532 | Načte U8 index F66F a vrátí bajt z R12 + index v RL4. |
| 1C53E | Načte U8 index F66F a vrátí slovo z R12 + 2×index v R4. |
| 1C54A | Vypočítá row-major U8 offset F66F×F670 + F66E, přičte R12 a vrátí jeden bajt. |

Tyto funkce nepočítají interpolovanou hodnotu. Přiřazení fyzických jednotek tabulce nebo její konkrétní ose vyžaduje nezávislé ověření tabulky, vstupního signálu a DPP mapování.

## Vstupní integrita a výstupy

| Soubor | Velikost | SHA-256 |
|---|---:|---|
| Původní AC4329 BIN a Ghidra kopie AC4329.bin | 131072 B | 5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056 |

Původní BIN a read-only kopie mají shodný hash. Cílený Ghidra probe neprováděl full-function seeding ani ukládání projektu.

- Cílený Java probe: ProbeDiscreteLookupHelpers04112026.java
- Jeho listing a status: discrete_lookup_probe/selected_listing.tsv a discrete_lookup_probe/status.txt
- Exhaustive U8 boundary cross-check: verify_discrete_axis_semantics_04112026.py a discrete_lookup_probe/axis_semantics_check.txt
- Primární ISA: [Infineon-c166_ism_v2.0_2001_03.pdf](../../08_Nastroje/RE_2026-10-22/ghidra_12.1.2_PUBLIC/Ghidra/Extensions/c166-ghidra-module/data/manuals/Infineon-c166_ism_v2.0_2001_03.pdf), CMP na tištěné straně 63 a CMPB na straně 64.
- Renderované zdrojové strany: discrete_lookup_probe/reference/c166_ism-068.png a c166_ism-069.png.
