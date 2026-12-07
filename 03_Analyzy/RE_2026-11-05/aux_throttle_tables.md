# Teplotní příspěvky k požadavku klapky

Ve všech třech obrazech je ověřeno **11 dalších interpolujících objektů se 76 buňkami**. Deset je jednorozměrných teplotních křivek, jeden je matice podle otáček a výškového korekčního signálu. Jejich výstupy jsou v interních jednotkách. Pozdější převod požadavku přes mapu `11E5C` dává programovaný úhel, takže jednotlivé příspěvky nelze přímo vydávat za stupně otevření.

## Společná teplotní osa a větve

Na `156FC` program rozhodne podle `FD18.15`. Obě větve nastaví osu `10673` přes `C264`. Následující volání interpolují hodnoty s už připravenými indexy a vahou. Uzly jsou raw `24, 44, 64, 91, 117, 171`, tedy **−30, −15, 0, 20,25, 39,75 a 80,25 °C** podle škály E253. Všechny níže uvedené křivky mají šest buněk u8.

| Podmínka | Offset → výstup | Následný převod |
|---|---|---|
| FD18.15 = 1 | `11514→E08C`, `118F6→E090`, `11488→E08E`, `118F0→E092`, `10E76→E0A0` | výsledek ×256 |
| FD18.15 = 0 | `1151A→E08C`, `1148E→E090`, `10E70→E0A0` | výsledek ×256; E08E a E092 se přímo vynulují |
| Obě větve | `118FC→E0C6`, `11902→E0C8` | přímo do složek kroku rampy; další výběr a posun závisí na stavu |

Čtyři křivky jsou nulové v každém ze tří obrazů: `11514`, `11488`, `118F0`, `10E76`. Nula znamená nulový příspěvek dané křivky. Ostatní příspěvky a samotná regulace tím nejsou vyřazené.

## Čtvrtá odlišná tabulka mezi 4326 a 4329

`8F5C–8F9A` vybírá podle masky `FD18 & 0x0050`: 00→E08C, 40→E08E, 10→E090, 50→E092. K vybrané složce se přičítá E0A2; následující kód rampuje E082 směrem k vypočtenému cíli a kopíruje výsledek do E084. Bit FD18.4 má doloženou vazbu na stav A/C; bit 6 nemá přiřazený fyzický význam. Na cestě s FD18.15=0 a maskou 00 se tedy využije **1151A**, přestože stavový bit klimatizace je v tomto výběru vypnutý. Normální načtení konfigurace nastavuje FD18.15 na 0; to samo o sobě nedokládá hodnotu bitu v každém provozním režimu.

| Chladicí kapalina | 4326 raw | 4329 raw | Změna v interní složce |
|---|---:|---:|---:|
| 0 °C | 49 | 48 | −256 |
| 20,25 °C | 27 | 25 | −512 |
| 39,75 °C | 17 | 14 | −768 |

Ostatní tři uzly se shodují. Rozdíly v tabulce samy neurčují, o kolik se skutečně otevře klapka. Křivky `118FC/11902` dodávají složky kroku; kód je dál kombinuje a posouvá podle E271. Pevný převod těchto buněk na čas nebo °/s není doložený.

## Matice 115A8

`9348–936C` načte osy `108F9` (E24E, **800 / 1216 / 2400 / 4000 RPM**) a `108FE` (E25A, raw **130 / 140 / 160 / 190**). Instrukce na `9360` předá pointer `15A8`, tedy při běžném DPP0=4 offset **115A8**. Následuje 2D interpolace 4×4 u8 přes C3DE a uložení výsledku ×32 do E0A4. Starší údaj 11598 byl chybný. Výstup je složka interního požadavku; fyzická škála E25A ani jednotka celého požadavku E094 nejsou z této matice určené.

[Raw data, osy a 48 instrukčních kontrol](aux_throttle_tables.json) · [Srovnání všech šesti uzlů 1151A](1151A_temperature_comparison.csv) · [Cílený výpis](pulse_aux_probe/targeted_listing.tsv) · [Reprodukční skript](../../04_Skripty/verify_aux_throttle_tables_2026_11_05.py)
