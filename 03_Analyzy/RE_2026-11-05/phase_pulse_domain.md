# Časová doména fázových pulzů

5. 11. 2026. Read-only shrnutí základních T1 termů, jejich výchozích korekcí a intervalu opakovaného compare přechodu. Nominální ms jsou převod počtů T1 při kroku 4 µs/count, nikoli měření výsledného pulzu.

## Základní term F758

`0x11D88` a `0x11D98` jsou osmibodové interpolující u16 křivky podle společné napěťové osy `0x105EC`. Vstup je `E252`; raw uzly `[49,63,77,92,107,122,138,153]` odpovídají diagnostickým hodnotám 4,9 až 15,3 V. Výstup je základní term `F758` v počtech T1:

| Napětí uzlů | 4,9 | 6,3 | 7,7 | 9,2 | 10,7 | 12,2 | 13,8 | 15,3 V |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `0x11D88` T1 counts | 4000 | 3250 | 2125 | 1500 | 1150 | 885 | 750 | 625 |
| `0x11D98` T1 counts | 6250 | 3375 | 2375 | 1850 | 1550 | 1075 | 825 | 650 |

Kód v `0x7C54–0x7CBA` nejprve načte napěťovou osu. Při `E24E < 41` a `E253 < 77` (prahy 1312 RPM a 9,75 °C) vybere `11D98`, jinak `11D88`. Výstup se skládá jako:

```text
F758 = sat_u16(interpolated_table_word + 16 * s8(F696))
```

Výchozí loader hodnoty jsou `ROM[0x10095] → F696 = 0` a `ROM[0x102AE] → F760 = 0`. Proto ve výchozím stavu signed příspěvek F696 nepřidává hodnotu a člen škálovaný přes F760 je nulový. Mezní faktory `ROM[0x101B6]=31/256` a `ROM[0x101B5]=255/128` v tomto stavu ponechávají každý u16 vstup beze změny; verifier ověřil všech 65 536 hodnot. `F758` přesto zůstává základním termem před dalšími provozními korekcemi a state limity.

Při 13,8 V jsou základní hodnoty 750 a 825 T1 counts, tedy nominálně 3,000 a 3,300 ms při 4 µs/count. CSV obsahuje všech osm napěťových uzlů a nominální převod.

## Opakované přechody: F764 z 0x11E8C

`0x11E8C` je další osmibodová interpolující u16 křivka na téže napěťové ose. Její výsledek se uloží do `F764` a bez dalšího škálování se přičítá k registru `CC5` na `362C` a k `CC4` na `377C`. Při `E24E < 41` a `E253 < 91` (prahy 1312 RPM a 20,25 °C) se nastaví příznak FD4E.1. Opakování má i další stavové podmínky.

| Napětí uzlů | 4,9 | 6,3 | 7,7 | 9,2 | 10,7 | 12,2 | 13,8 | 15,3 V |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `F764` T1 counts | 944 | 944 | 496 | 384 | 304 | 192 | 144 | 128 |
| Nominálně při 4 µs/count | 3,776 ms | 3,776 ms | 1,984 ms | 1,536 ms | 1,216 ms | 0,768 ms | 0,576 ms | 0,512 ms |

Na `3696` a `37E6` se používá druhý interval `F762`. Hodnota načtená z `ROM[0x101C8]` je 35 počtů T1 (nominálně 140 µs). Volba intervalu závisí na stavu.

## Časová jednotka a hranice důkazu

T1 je časovač počítaný s děličem 64, takže jeden count je `64/fCPU`. Při nominálním 16MHz CPU je to 4 µs; skutečný aktivní takt ECU nebyl změřen. Uvedené ms proto zůstávají nominální. T1 count tabulek není zárukou výsledného intervalu na compare výstupu: navazující korekce, `F76A/F770` minimum spacing, phase clipping, pozdní zotavení a opakované přechody mohou konečný pulz změnit.

Tabulky, jejich napěťová osa, loader defaulty a 27 raw kotev jsou shodné ve vlastním 5WP4326, OK4326 a AC4329. Celé compare consumers byly ověřeny v úplných referencích OK4326/AC4329 (16 kontrol). Ve vlastním obrazu jsou `0x35C0–0x35FF` a `0x36C0–0x36FF` `FF` díry; chybí tak část CC5 stavové větve a CC4 dispatcher/počáteční stav. Základní křivky platí i pro own, ale kompletní návaznost na všechny compare stavy je v těchto oblastech důkazem z úplných referencí, ne potvrzenou celou cestou ve vlastním dumpu.

Fyzický konektor, zátěž a akční člen nebyly trasovány ani měřeny. Výklad jako doba sepnutí cívky zůstává hardware-level hypotézou.

## Evidence

- [Strukturovaný audit](phase_pulse_domain.json)
- [Napěťové uzly a T1 counts](phase_pulse_voltage_reference.csv)
- [Cílený listing](pulse_aux_probe/targeted_listing.tsv)
- [Reprodukční skript](../../04_Skripty/verify_phase_pulse_domain_2026_11_05.py)
- [Own FF mezery v compare cestě](../RE_2026-11-03/angle_chain.md)
- [Primární T1 prescaler/CAPCOM kontext](../RE_2026-10-24/capture_compare_path.md)

Verifier zaznamenal 27 společných raw kotv, 16 compare-consumer kontrol v referencích, 65 536 identických případů mezního omezení a 48 syntetických kontrol šířky. Vstupní BINy zůstaly beze změny.
