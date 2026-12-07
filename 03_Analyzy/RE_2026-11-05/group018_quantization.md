# Diagnostická skupina 018: čtvrté pole

Do čtvrtého pole skupiny 018 se nakonec odešle **`min(64, floor((u8(E2C5)+17)/4))`**. První uložení kopie E2C5 do E67D se v téže větvi přepíše. Dosavadní popis, který končil u první kopie, tedy neodpovídal odeslanému bajtu.

Na `19A44` se načte E2C5, na `19A48` se poprvé uloží do E67D. Poté kód byte rozšíří bez znaménka a porovná s bezprostřední konstantou 239. Pod hranicí přičte 17, posune aritmeticky o dva bity doprava a výsledek zapíše na `19A5C`. Od 239 zapíše na `19A68` přímo 64. Společný závěr doplňuje údaje rámce mimo tento slot.

Ověření všech 256 vstupů dává 61 různých výstupů, **4 až 64**. Například 0→4, 3→5, 238→63 a 239 až 255→64. Z odeslaného bajtu tedy nelze jednoznačně rekonstruovat E2C5. Skupiny 015 a 016 posílají vlastní pole F6A2–F6A5 přímo; tento převod se na ně nepoužívá.

Příručka skupinu 018 ve svém přehledu vynechává. Vzorec potvrzuje kódování pole, ale neurčuje jeho fyzikální jednotku ani nulu úhlu před horní úvratí.

[Raw kotvy, hashe a model](group018_quantization.json) · [Všech 256 převodů](group018_field4_quantization.csv) · [Cílený výpis](pulse_aux_probe/targeted_listing.tsv) · [Reprodukční skript](../../04_Skripty/verify_group018_quantization_2026_11_05.py)
