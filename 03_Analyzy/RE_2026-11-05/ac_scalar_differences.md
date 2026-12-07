# Další rozdíly 4326 a 4329: pevné parametry

**25 rozdílných bajtů patří 20 pevným parametrům.** Přehled níže uvádí devět parametrů řízení, přírůstek prahu otáček a pět dvojic mezí pro výsledky ADC. [CSV všech 82 adres](4326_4329_calibration_diff.csv) · [Úplný účet rozdílů](ac_lookup_paths.md)

| Offset parametru | 4326 → 4329 | Doložené použití |
|---|---:|---|
| `100E7` | 60 → 100 | Práh pro výsledek absolutní hodnoty E004; větev `99BC–99D4` podle něj nastavuje nebo maže FD30.3. |
| `10131` | 80 → 60 | Počáteční hodnota odpočtu E0E2; zapisuje se při nesplněné podmínce obou bitů FD30.3/.4 a po uložení E0B4 do E0AA. Jednotka času zde přiřazená není. |
| `10216` | 3277 → 6554 | Na `99B0` prahové porovnání s výsledkem předchozí absolutní hodnoty; ovládá FD30.4. |
| `1020E` | 20 → 40 | Na `9AF0` se přičte ke sledovanému minimu otáček E0D6. Překročení součtu aktuálními otáčkami E002 nastaví FD2E.1, vynuluje F6DE a smaže FD30.6. Platí pro větev, která minimum sleduje. |
| `103CC` | 50 → 120 | Při FD28.1=1 se hodnota přičte k požadovaným volnoběžným otáčkám E0D0. Následuje horní mez `0x1FE0`. |
| `103DC` | −5898 → −6666 | Dolní podepsaná mez aktualizace E0AC/E0AE; nezměněná horní mez 5243. |
| `103DE` | −2621 → −3389 | Dolní podepsaná mez aktualizace E0B0; nezměněná horní mez 2621. |
| `103E6` | −2621 → −6018 | Dolní podepsaná mez pro cíl E0B2 v jedné větvi; nezměněná horní mez 1966. |
| `103E8` | −2621 → −5243 | Druhá dolní mez pro cíl E0B2; nezměněná horní mez 3277. |
| `103EA` | −2621 → −6018 | Dolní podepsaná mez pro cíl načtený z E0BC; nezměněná horní mez 19660. |

`103CC` mění přírůstek požadavku, nikoli základní volnoběžný cíl. Podmínka `FD28.1` a omezení jsou přímo v `A1A0–A1BA`. Diagnostika ve skupině 008 posílá E0D0 posunutý o pět bitů, takže přírůstek v interním slově se obecně neprojeví stejně velkým přírůstkem diagnostického bajtu. Chování motoru ani souvislost spínače FD28.1 s klimatizací toto porovnání neměří.

Meze `103DC/103DE` předávají volající `9A26/9A48/9A82` do `98BC`; podepsaný clamp je na `9930–993C`. Meze `103E6/103E8/103EA` předávají volající `9DEE/9E00/9DAC` do `A270`; tento helper nejprve omezí cíl a pak k němu mění E0BC po krocích. Je tedy doložené místo a znaménko použití. Fyzikální škálu těchto interních mezí neodvozujeme ze samotné velikosti čísel.

## Rozsahy analogových vzorků

`DFA2–DFC2` připraví přenos ADC výsledků do RAM. `3A8A–3AA2` maskuje vzorky z F7A4 a F7AC na 10 bitů a ukládá je do dvou kruhových polí. `5BD2` u uvedených volání vrací celočíselný průměr pěti vzorků. Stavové větve na `53B4–584E` kontrolují, zda průměr leží v mezích. Při hodnotě mimo rozsah nastavují bity ve slově FD02 a v některých větvích FD1A.4. Dekódování těchto bitových operandů odpovídá mapování interní bitové oblasti procesoru. [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf) · [Infineon C167CR User’s Manual, ADC a PEC](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf)

| Průměr / větev | Dolní a horní offset | Rozsah 4326 → 4329 v počtech ADC | Místo kontroly |
|---|---|---|---|
| E036 / E03A, pole F6C2–F6CA | `102A8` / `102A6` | 647–906 → 626–931 | `53C4/53CA`, `5816/581C` |
| E038 / E03C, pole F6CC–F6D4 | `1029C` / `1029A` | 716–955 → 696–976 | `543A/5440`, `583E/5844` |
| E03E, pole F6CC–F6D4 | `1029E` / `102A0` | 890–1003 → 870–1023 | `55C8/55CE` |
| E040, pole F6C2–F6CA | `102A2` / `102A4` | 557–763 → 536–784 | `5716/571C` |
| E042, pole F6CC–F6D4 | `10296` / `10298` | 532–818 → 512–839 | `578E/5794` |

Výše uvedené intervaly zahrnují oba krajní body. Stejná dvojice `102A2/102A4` má ještě samostatné porovnání na `553A–5540`, kde kód vyžaduje hodnotu přísně uvnitř mezí. Rozsahy jsou v počtech ADC. Vazba obou vzorkovaných kanálů na konkrétní vývody konektoru zůstává otevřená.

Převod paměťových operandů na offsety používá běžnou inicializaci DPP0=4. Všechny instrukční kotvy zde sedí ve vlastním 4326, úplném OK4326 i AC4329. [Hodnoty, kotvy a SHA-256](4326_4329_calibration_diff.json) · [Reprodukční skript](../../04_Skripty/verify_ac_residual_2026_11_05.py)
