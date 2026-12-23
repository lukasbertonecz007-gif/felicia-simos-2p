# Darklord, Simos 2P a horní mez tří tabulek

22. 12. 2026 · [Původní tip z Feliciaklubu](https://www.feliciaklub.cz/forum/viewtopic.php?t=25660) · [Škoda TechWeb, vlákno 22024](https://www.skoda-techweb.cz/forum/viewtopic.php?t=22024) · [Ověřovací skript](../../04_Skripty/overit_16x16_darklord.py) · [Výsledky](darklord_16x16.json) · [Hodnoty všech testů](darklord_16x16.csv)

**Veřejně doložené jsou práce s mapami a zkoušení elektroniky.** Sám autor na TechWebu popsal omezení svého pokusu rozebrat program. Ve veřejném textu jsem nedohledal jím publikovaný seznam adres pro 7016, odpovídající sériový a upravený BIN, kalibrační definici ani měřenou polohu elektrické hrany G28 vůči mechanické HÚ 136M.

## Odkud tvrzení pochází

Ve [vlákně na Feliciaklubu](https://www.feliciaklub.cz/forum/viewtopic.php?p=447644#p447644) přisuzuje jiný přispěvatel Darklordovi znalost sériové palivové mapy. [Následující odkaz](https://www.feliciaklub.cz/forum/viewtopic.php?p=447649#p447649) míří na TechWeb. U daného tématu jsem prověřil veřejně dostupný text všech 19 stran, čítač uváděl 285 příspěvků. Čerpám z příspěvků označených přezdívkou, bez zjišťování osobní totožnosti. Na checksum.cz se vyskytuje stejná přezdívka a velmi podobný projekt. Totožnost účtů jsem nezávisle neověřil. Neověřené staré přílohy a soukromé soubory nelze vyloučit.

| Kde | Jakou informaci přidává |
|---|---|
| [TechWeb, str. 1](https://www.skoda-techweb.cz/forum/viewtopic.php?t=22024) | Cílem je vyzkoušet řízení MPI z Felicie na přestavěném 1,4 l se změněnou vačkou. Neznáme přesnou verzi jeho ECU. |
| [Str. 5, 28. 4. 2010](https://www.skoda-techweb.cz/forum/viewtopic.php?f=6&t=22024&start=60) | Autor hledá další potvrzení adres, rozměrů a šířky buněk, něco získal z podkladů ECM. |
| [Str. 10, 29. 6. 2010](https://www.skoda-techweb.cz/forum/viewtopic.php?f=6&t=22024&start=135) | V souvislosti s úpravou map jmenuje ECM2001 a WinOLS. |
| [Str. 11, 7. 12. 2010](https://www.skoda-techweb.cz/forum/viewtopic.php?f=6&t=22024&start=150) | Popisuje rozpoznávání plochy po řádcích a přístup k programu se známými adresami. Nepředává vlastní adresní seznam ani důkaz pro konkrétní SW 7016. |
| [Str. 13, 23. 12. 2010](https://www.skoda-techweb.cz/forum/viewtopic.php?f=6&t=22024&start=180) | Popisuje komunikaci s jednotkou na stole a odečet teploty. |
| [Str. 15, 14. 4. 2011](https://www.skoda-techweb.cz/forum/viewtopic.php?f=6&t=22024&start=210) | Uvádí potíže s úplným disassemblováním a záměr soustředit se na kalibrace paliva, zapalování a korekcí. |
| [Str. 16](https://www.skoda-techweb.cz/forum/viewtopic.php?f=6&t=22024&start=225) | Konkrétní čísla 2 900 ot/min a 56 % zatížení pocházejí od jiného autora, Pavuciny, v diskusi o přeplňovaném motoru. Nepřevádět na 136M. |
| [Str. 19, 22. 2. 2012](https://www.skoda-techweb.cz/forum/viewtopic.php?f=6&t=22024&start=270) | Darklord píše, že jedna jeho mapa už jezdí ve Felicii. Jeho vlastní motor podle něj v té době ještě neběžel. Bez identifikace obrazu nebo měřicího protokolu nelze určit, co změnil nebo jaký to mělo účinek. |

Odkazy na dílčí stránky jsou uvedené bez dočasného ID relace. Pokud se přímá adresa nenačte, stránky jsou očíslované v záhlaví původního tématu.

## Co vychází v našich souborech

[Dotaz na checksum.cz, příspěvek 16891](https://checksum.cz/forum/viewtopic.php?p=16891#p16891) popisuje přibližný konec rozsahu mapy u 5 900 ot/min. Porovnal jsem jej s naším inventářem a algoritmem interpolace. Ze 184 položek mají přesně tři tvar 16 × 16. U všech je nejvyšší uzel otáček 5 856. Z přibližného rozsahu ani tvaru nelze rozhodnout, kterou tabulku autor viděl.

| Adresa | Buňka | Osa otáček / druhá osa | Význam v našem kódu | Volání |
|---|---|---|---|---|
| 111BA | u8 | 10AF6 / 1081D | Základní povel zážehu podle tlaku | 4260 |
| 11EAC | u16 LE | 1099A / 107A1 | Základ dávky podle tlaku | 41D4 |
| 121D8 | u16 LE | 1099A / 107F2 | Hodnota podle klapky pro rozdílový přechodový výpočet | 4DE6 |

U 111BA je jeden z otáčkových uzlů 3 000 místo 3 168 u obou ostatních tabulek. Předposlední tlakový bod je u 111BA 100 kPa, u 11EAC 98 kPa. 121D8 používá polohu klapky E06B. [Vazba 121D8 na změnu signálu](../RE_2026-12-04/audit_121d8_a_historie.md)

Pro každou kombinaci tabulky, obrazu a všech 256 vstupů druhé osy se přehrály lookup rutiny při 5 856, 5 900, 6 000 a 6 200 ot/min. Pět vstupních souborů tvoří vlastní neúplné čtení, OK4326, AC4329, 50.TUN a V3. Vlastní a referenční 4326 mají v této části shodná data, nejde o pět různých verzí kalibrace. U všech **15 360 výpočtů** spadaly čtené buňky do posledního řádku a výstup se shodoval s nezávislou interpolací v tomto řádku. Ověřeno pouze pro zkoumané body a přímý vstup do vyhledávacích rutin. Pořadí dalších korekcí, skutečná aktivace mapy a chování běžícího motoru jsou odlišné otázky.

## Mechanická reference

Na [checksum.cz v příspěvku 28784](https://checksum.cz/forum/viewtopic.php?p=28784#p28784) přispěvatel pod jménem darklord popisuje přenesení polohy otvoru podle převodovky Felicie. Číselné rozměry ani oscilogram neuvádí. V [jiném vlákně Škoda‑Virt, 16. 9. a 11. 10. 2024](https://new.skoda-virt.cz/cz/forum/motor-1/103530-mpi-do-shade/) popisuje JRD McLAREN mechanickou šablonu a Robert 106 zmiňuje 5° v souvislosti s přemístěním snímače a klikou z Fabie. Jde o jiné autory.

[Fotografie Roberta 106](https://img.skoda-virt.cz/forum_upload/2024/09/16/7_539_103530__2024-09-16_20-10-29_96.webp) ukazuje sestavený motor a převodovku. Není na ní vyznačen střed kliky ve společné čelní rovině s kótou otvoru ani poloha hrany setrvačníku v HÚ. Nelze rozhodnout, k jaké nule se číslo 5° vztahuje. Zvláště nelze z fotografie stanovit okamžik elektrického přechodu G28. [Dříve ověřené výřezy a dvojice válců](../RE_2026-12-17/G28_dvojice.md)

**Stav 172/184 beze změny.** Případná užitečná informace přímo od autora by byla identifikace tehdejší verze programu, dochovaný nákres se souřadnicemi otvoru a montážními referencemi nebo záznam G28 se současně vyznačenou HÚ. Bez odesílání zpráv, změn BINů a zásahu do zařízení. Reprodukce z kořene projektu příkazem `python -B -X utf8 04_Skripty/overit_16x16_darklord.py --check`.
