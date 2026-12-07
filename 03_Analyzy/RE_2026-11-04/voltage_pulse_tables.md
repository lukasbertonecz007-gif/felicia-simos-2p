# Dvě napěťové křivky navazujícího výstupního impulzu

4. 11. 2026. Z raw bajtů byly ověřeny další dvě osmičlenné word tabulky a jejich společný kód ve vlastním 4326, OK4326 a AC4329. Vstupní BINy se neměnily.

**Doplnění 5. 11.:** [Navazující audit](../RE_2026-11-05/phase_pulse_domain.md) ověřil jednotku základní doby v počtech T1 a přidal křivku intervalu opakovaných přechodů `11E8C`. Časy v ms předpokládají nominální takt; skutečná výsledná doba pulzu a připojený akční člen se neměřily.

| Tabulka | Typ a délka | Raw hodnoty |
|---|---|---|
| `0x11D88` | 8×u16 LE, 16 B | 4000, 3250, 2125, 1500, 1150, 885, 750, 625 |
| `0x11D98` | 8×u16 LE, 16 B | 6250, 3375, 2375, 1850, 1550, 1075, 825, 650 |

Obě používají napěťovou osu `0x105EC`: raw uzly `[49,63,77,92,107,122,138,153]`, podle diagnostického převodu **4,9 až 15,3 V**.

## Proč je osa doložená i přes větvení

Na `0x7C54` caller nastaví osu `0x05EC`, vstupem je `E252`, a volá `C264`. Následný `C3A8` pro dříve rozebranou tabulku `0x11052` čte stejné indexy a váhy; nepřepisuje je. Pak několik porovnání vybere jeden ze dvou word lookupů. Mezi nimi a osovým helperem není jiný osový helper ani zápis indexu:

- `0x7C84` nastaví R12=`0x1D98`; `0x7C88` volá `01:C3C4`.
- Druhá větev na `0x7CA0` nastaví R12=`0x1D88`; `0x7CA4` volá stejný `C3C4`.
- Výsledek se po signed korekci `F696 << 4` uloží do `F758` na `0x7C9A` nebo `0x7CB6`.

Ghidra lookup xrefy obou `C3C4` volání jsou v [cíleném vlastním exportu](../RE_2026-11-03/ghidra_aux_probe/helper_callers.tsv). Tabulka má word hodnoty a používá dříve doloženou interpolující rodinu, nikoli nové diskrétní helpery.

Větev `0x11D98` se vybírá při `E24E < 41` a `E253 < 77`; jinak se použije `0x11D88`. Podle dokumentovaných diagnostických škál jde přibližně o hranici 1312 RPM a 9,75 °C. Tyto hodnoty byly ověřené přímo v konstantách `0x101B4` a `0x10143` ve všech třech obrazech.

## Co výstup znamená

`F758` a odvozené limity `F75A/F75C` vstupují do stejné CAPCOM stavové větve, která řídí délku a umístění impulzu `CC5/P2.5`. Tím je doložená role napěťově závislého požadovaného pulse-width mezivýsledku. Interpretace jako nabíjecí doba zapalovací cívky je s tvarem a souvislostmi slučitelná, ale tento konkrétní audit sám nepotvrzuje připojený akční člen ani absolutní měřítko v ms. Nezaměňuje se s diagnosticky přímo doloženou dobou vstřiku `E0E8`.

Převod logických pointerů `0x1D88/0x1D98` na file offsets předpokládá běžné `DPP0=4`. [Datové hodnoty, kódové rozsahy a hash](voltage_pulse_tables.json), [reprodukční kontrola](../../04_Skripty/verify_voltage_pulse_tables_2026_11_04.py).
