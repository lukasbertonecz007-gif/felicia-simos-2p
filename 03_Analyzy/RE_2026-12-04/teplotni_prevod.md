# Převod teplotních vzorků a náhradní výpočet

Tabulky 10C33 a 10E7C převádějí maskované analogové vzorky na programované teplotní byty E254 a E253. V obou případech odpovídá výstupní byte vztahu `T = 0,75 × raw − 48 °C`. Všechna data, osy a ověřené instrukce se shodují v own 4326, OK4326, AC4329 a 5WP4352. Výpočty níže začínají hodnotou vzorku v RAM. Přiřazení fyzického vstupu ADC a napěťová charakteristika čidla se z tohoto rozboru neurčují. [Diagnostická vazba E253/E254](../RE_2026-11-03/diagnostic_value_chain.md) · [Raw audit](teplotni_prevod_raw.json)

| Tabulka | Vstup a formát | Spotřebitel |
|---|---|---|
| `10C33` | `(F7AE & 0x3FF) >> 2`, 16 uzlů u8 na 105F5, 16 buněk u8 | `15352–15372` → E254, teplota nasávaného vzduchu |
| `10E7C` | `F7B0 & 0x3FF`, 16 uzlů u16 LE na 10A52, 16 buněk u8 | `15430–15456` → E253, teplota chladicí kapaliny |
| `11AD0` | E120, čtyři word uzly na 10C02, čtyři buňky u8 `[1,2,3,4]` | `15544–1556C` → náhradní růst E253 |

C3A8 používá index a zbytek z přípravy osy. Mezi uzly je výsledek `y0 + sign(y1−y0)×floor(abs(y1−y0)×(x−x0)/(x1−x0))`. Hodnoty mimo rozsah se přichytí ke krajnímu bodu. Kód `C476` odečte dva surové výsledky, rozdíl vynásobí nezápornou vahou a provede nepodepsané celočíselné dělení. Tím je doložen směr zaokrouhlení také u klesající křivky.

`10C33` dává výstup v rozsahu **11 až 237**, tedy přibližně −39,75 až 129,75 °C. Kontrola `>245` na `15376` pro tuto cestu nikdy nespustí náhradu. Spodní test na `1538C` může obnovit předchozí E254, pokud výsledek klesne pod 13 a FD22.9 je nastavený. Při skoku o více než 27 raw kroků (`20,25 °C`) kód při FD22.14=0 poprvé podrží starou hodnotu a nastaví FD22.14. U větve s nastaveným FD22.14 se při dalším průchodu tento bit smaže a výsledek se může propustit. Diagnostický stav FD46.0 spouští náhradu, jejíž hodnota je v těchto obrazech **144 (60 °C)**. Alternativní hodnota 64 je v jedné větvi podmíněná `E253<ROM[10135]`, ale tento limit je nula a E253 nepodepsaný.

U `10E7C` je horní test `>245` na `1545A` dosažitelný. Při maskovaných vstupech **0–29** požaduje obnovení předchozí hodnoty. Vstupy `26,27,28,29,30` dají po řadě `251,250,248,247,245`, takže 30 už touto kontrolou projde. Pro E253<13 kód po kontrole E254 a FD22.9 může taktéž obnovit předchozí hodnotu. Pokud je nastavený FD06.7, `154A4–154AE` příznak smaže a přijme právě vypočtený výsledek jako základ pro další kroky. Jinak proběhne skokový test `abs(new−old)>13` s latch FD22.12. To odpovídá prahu **9,75 °C**. Jedna překročená kontrola při nulovém latchi drží starý byte.

Náhradní křivka `11AD0` se používá při FD46.1=1, FD12.0=FD12.1=0 a E264=0. E120 vzniká na `4752–4762` jako `floor(E0F0×E24E/256)` v interních vstupních jednotkách. Z osy `55,183,366,549` se vybere interpolační přírůstek 1 až 4. Ten se přes 7FF2 přičte k uchované hodnotě E253 a současně se E264 nastaví na 10. Při nenulovém E264 se v této větvi čítač sníží o jedna a ponechá se uchovaná hodnota. Výsledek stále omezuje maximum ROM[1010B]=191. Tím je ověřen programovaný růst o **0,75–3 °C za aktualizaci křivky** před omezením. Krok čítače je počet průchodů větví.

[Reprodukční skript](../../04_Skripty/verify_temperature_transfer_2026_12_04.py) ověřil všech 1024 hodnot maskovaného vstupu u obou převodních tabulek, dokumentované instrukční úseky a konstanty ve všech čtyřech obrazech. Model ověřuje výpočet před stavovými náhradami a udané meze použití.
