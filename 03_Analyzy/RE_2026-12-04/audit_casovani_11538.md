# Aktivace tabulky 11538 a časový práh pro opakovaný přechod

4. 12. 2026. **161 ze 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové funkce.** Přibyla `11538`. Ve vlastním 5WP4326 jsou zdrojový příznak, oba zápisy do FD54.14, výběr callbacku, osy i tabulka. Část konečné obsluhy CC4 doplňují úplné referenční obrazy. [Aktuální inventura](../RE_2026-12-03/prehled_inventury.md) · [Raw rozsahy, osy, kotvy a zkoušky](casovani_11538_raw.json)

## Spoušť v sériovém kódu

`17D7E→1705E` spouští `TRAP 0x60`. Vektor `180` vede do `0C4A`, které připraví R0=0208 v kontextu CP=F87E. `17080` povolí přerušení CC15. Jeho vektor `007C` vede do `0200`, kde se použije tento kontext. Při prvním zachycení ve stavu `0208` instrukce **`025C: EF 2B`** nastaví **FD56.14**. Starý výpis označuje operand jako `T1REL.14`. Pro bitový offset 0x2B však dokumentace C166 přiřazuje interní RAM slovo FD56. [Zachycení startupu a přechodů CC15](../RE_2026-11-04/capture_state_chain.md) · [Infineon ISA, krátké bitové adresy a BMOV](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

Při kvalifikovaném krátkém intervalu jsou v ustáleném automatu dvě cesty:

| Větev | Podmínka a časový záznam | Zápis požadavku |
|---|---|---|
| `084E–0866` | FD6E.4=0. `0852/0856` zapisují krátký interval F7CA:F7C8. | `085E: 4A 2B 2A EE` kopíruje FD56.14 do **FD54.14**. |
| `0BCC–0BF0` | FD6E.5=1. `0BD0–0BE4` vytvoří rozdíl časových značek a uloží F7EA:F7E8. | `0BEC: 4A 2B 2A EE` kopíruje FD56.14 do **FD54.14**. |

Bezprostředně před oběma zápisy běží `BOR FD58.14,FD54.14`. Zachytí předchozí nenulový požadavek před přepsáním bitu. Obě capture větve následně spustí `TRAP 0x61` s vektorem `184→3F02`. Vyhodnocení samotné `11538` probíhá později v plánovači. Pro běžný start je doložené, že se bit FD56.14 po inicializaci nastaví. Následující kopie do FD54.14 se tedy mohou aktivovat z normální cesty CC15.

## Co FD54.14 maže a kdy běží callback

- **Při startu** test RAM zapisuje od F630 do FDEE včetně obou slov FD54 a FD56. `17C34` uloží vzor 0x5555 s bitem 14=1. Následuje 0xAAAA a na `17C4A` nula. Při chybové větvi testu `17C64` rozsah také nuluje. Hlavní obsluha plánovače začíná později z `17DF4`.
- **Za běhu** čte `179F6` FD54 a pro nenulovou masku určí `179D0` pomocí PRIOR nejvyšší čekající bit. Bit 14 odpovídá indexu 1. `179DE` vymaže obsluhovaný bit maskou 0xBFFF z `1870C`. `179EA–179F2` použije far pointer `18576→00:87F2` při běžném DPP2=6. Pokud je současně nastaven bit 15, jeho callback dostane přednost. Další vyhodnocení pending bitů je na `179F6`.

Prohledání variant bitových zápisů zahrnulo cílový operand BMOV, jehož offset je ve třetím bajtu instrukce. Tím se našly obě provozní kopie. Stejná kontrola přiřadila přímé nastavení zdroje FD56.14 na `025C`. Samotné hledání opkódu BSET pro FD54.14 nebo literálu adresy FD54 by tyto provozní zápisy minulo. [Infineon ISA, BMOV a PRIOR](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

## Osy, převod a použití hodnoty

`2632–263E` nebo `267A–2686` zachytí v obsluze CC25 příslušný krátký periodický údaj do F768:F766. `87F2–880C` použije poslední dostupný snímek a omezuje jej na 65535 v E128. První osa `10B6A` má 8 uzlů **2560 / 3200 / 5760 / 9985 / 12545 / 14975 / 22528 / 32640 počtů T1**. Druhá osa `108D8` má 6 uzlů E253 **17 / 24 / 31 / 37 / 44 / 51 raw**, tedy **−35,25 / −30 / −24,75 / −20,25 / −15 / −9,75 °C**. Tabulka je **8×6 u8**, po řádcích podle E128 a se sloupci podle E253. `C50A/C4E0/C54A` vybírají dolní uzly včetně rovnosti a mimo rozsah použijí krajní. `8830` zapíše výsledek do F871 bez dalšího škálování. V sérii jsou hodnoty 36–71, v posledním teplotním sloupci je všech osm hodnot 36.

Spotřebitel v CC5 na `3662–3682` a v CC4 na `37B2–37D2` čte F871 a krátkou periodu P příslušné dvojice oříznutou na 65535. Tvoří práh:

```text
limit = round_half_up(P × F871 × 481 / 65536) mod 65536 v počtech T1
```

Například při P=3200 a F871=53 vychází práh **1245 T1 počtů**. Při stejné periodě a F871=36 vychází **846 T1 počtů**. Jde o výpočet v časových počtech. `3692/37E2` porovnají interval proti vypočtenému prahu. Při přísně menším intervalu se přičte F762 (**35 počtů T1**) k plánovanému compare času a nastaví se příznak opakování. Další obsluha aktivní stav použije s odlišným intervalem F764. Rovnost v testu prahu opakování touto větví nepovolí. [Dřívější ověření F762, F764 a výstupů](../RE_2026-11-05/phase_pulse_domain.md)

Použití v rozhodování CC4/CC5 vyžaduje **FD4E.1=1, F762≠0, F764≠0** a nulový příznak již běžícího opakování FD4E.5 pro CC5 nebo FD4E.8 pro CC4. Běžný producent `7CE6–7D12` nastaví FD4E.1 při **E24E<41 a E253<91**. To odpovídá mezím 1312 ot/min v binované škále a 20,25 °C. Callback může běžet i mimo tyto meze. Výstupní rozhodování pak jeho výsledek touto větví nepoužije. F871 se také může přepsat na 255 v `266A/26B0`, takže konkrétní další compare závisí na pořadí obsluh a posledním zápisu. Tato tabulka určuje časový práh uvnitř obsluhy výstupu. Základní fázový plán E2C4 se vytváří jinou cestou.

## Vlastní dump a úplné reference

Obě instrukce BMOV, přímé nastavení FD56.14, RAM test, plánovač, callback a oba deskriptory os jsou **přímo ve vlastním 4326** a shodné s OK4326, AC4329 a 5WP4352. Totéž platí pro buňky `11538` i celý relevantní spotřebitel CC5. Ve vlastním obrazu má CC4 mezeru **37C0–37FF**. Násobení a další rozhodnutí v tomto rozsahu dokládají shodné úplné reference.

Uzavření platí pro aktivaci a interní T1 časování. Fyzická polarita napětí na cívce, okamžik skutečné jiskry a absolutní úhel vůči horní úvrati vyžadují provozní důkaz. [Reprodukční skript](../../04_Skripty/verify_11538_dispatch_2026_12_04.py)
