# Felicia Simos 2P · jak česká 409.1 přepočítává skupinu 018

[Doplnění podle starší anglické příručky a českých schémat](prirucky_a_rychlost.md) propojuje 019.2 se stavem voliče v diagnostické definici a vysvětluje omezení 002.3, 013.3 a 013.4 u sériové Felicie.

16. 12. 2026 · [Otevřít offline převodník](../../docs/diagnostika-4091.html) · [Všech 61 výsledků 018.4](018_pole_4.csv) · [Profil pro vlastní diagnostiku](profil_4091cz.json) · [Otisky a kontrolované rozsahy](overeni_4091.json)

**V českém programu s údajem verze 409.1 má čtvrté pole skupiny 018 při běžném převodu vzorec `(q − 128) × 38 × 0,01`.** Jednotka v programu je ° a formát obsahuje jedno desetinné místo. Bajt `21` hex je 33 v desítkové soustavě. Vyjde −36,10°, na jedno místo −36,1°. Toto je výsledek diagnostického přepočtu. Poloha jiskry vůči skutečné horní úvrati zůstává otevřená.

## Původ a omezení

| Podklad | Co bylo ověřeno |
|---|---|
| Dodané PDF, 88 stran | Shodné po bajtech s [projektovou příručkou](../../02_Stazene_podklady/MPI_Simos_2P.pdf). Na straně 26 PDF, tištěná 01-20, vydání 11.99, Škoda výslovně vynechává skupiny 013, 014 a 018 z opravárenského přehledu. Strany 27–30 PDF, tištěné 01-21 až 01-24, doplňují ostatní skupiny. |
| `Release4091us/VagCom.exe` | Soubor uvádí verzi 409.1. V jeho staticky čitelných datech nebyly nalezeny stejné záznamy a instrukční rozsahy jako v českém souboru. Anglické verzi nelze z tohoto srovnání přisoudit konkrétní převod. |
| `VagCom-cz.exe` o složku výš | Samostatný soubor ze stejného balíčku. Údaj verze 409.1, odlišný SHA-256. Z tohoto souboru pochází níže ověřený převod. Původ a shoda s oficiální distribucí se z čísla verze nedají určit. |
| 180 souborů LBL v `Release4091us/Labels` | Nenalezeno přiřazení k 047 906 030 N, 5WP4326 ani Simos 2P. `032-906-030.lbl` je pro Felicii 1.6 s jinou ECU, `6X0-907-379.lbl` pro ABS. Dva soubory `06A-906-019-XX/XXX` s označením časování v poli 018.4 jsou pro 1.6 AEH/AKL Golf/Bora. Jejich hodnoty nelze přenést na 1.3 MPI. |
| Vlastní 4326, OK4326, AC4329 a 5WP4352 | Ve všech čtyřech obrazech je na `18014` identifikace 047906030N. Všech 24 zkoumaných diagnostických hlaviček i vazby na adresy dat jsou shodné. Kód skupiny 018 je zachovaný ve vlastním obrazu. |

Obě aplikace byly otevřené pouze jako binární soubory. Nebyl spuštěn žádný z programů VAG-COM ani použit sériový port, programátor nebo vůz. Součástí výsledku nejsou spustitelné programy třetí strany. Obecnou úlohu převodů a popisků vysvětluje [Ross-Tech v dokumentaci měřených bloků](https://www.ross-tech.com/vag-com/tour/m-blocks.html). Konkrétní čísla níže jsou z místních souborů.

## 1. Jak se ze zprávy F4 stane úhel na obrazovce

Adresy v EPROM jsou offsety v souboru. U českého programu jsou adresy virtuální adresy PE při bázi `00400000`. Převod na offset se řídí jednotlivými sekcemi souboru.

| Krok | Místo | Důkaz |
|---|---|---|
| Hlavička 018 | ECU `19578 → 19674`, data `1842E` | Poslední trojice začíná na `1843A`. Je to `8F 26 00`, typ 8F, parametr 0x26 = 38 a nulová délka další křivky. |
| Pole 4 | ECU `19886 → 19A2C`, výpočet `19A44–19A6C` | První uložení E2C5 do E67D se přepíše. Odesílá se `q = min(64, (E2C5+17) >> 2)`. |
| Příjem hlavičky | CZ `0040EFC0 → 0040EFFD → 00412A5F` | Větev typu 02 ukládá u každého pole typ, parametr a případné doplňující uzly. Krok struktury pole je 0x10C. |
| Příjem hodnot | CZ `0040EFB2 → 0040F009 → 00412AEA` | Po předchozí hlavičce spojí typ a parametr s jedním bajtem F4. Na `00412B3E–00412B5B` vznikají interní trojice. Čtvrtá je `8F 26 q`, na přenosové lince byly čtyři samostatné hodnoty F4. |
| Výběr převodu | CZ `0040F772–0040F77F → 00416BD7` | V běžné číselné větvi se použije záznam na `00477210 + typ × 48`. Pro 8F je to `00478CE0`, souborový offset `770E0`. Jiné režimy zobrazení mohou použít surové bajty. |
| Záznam 8F | CZ `00478CE0` | Kód výpočtu 2, bez zvláštní funkce, koeficient 0,01 na +0x10, posun −128 na +0x18. Symbol ° na +0x20, identifikátor textu 269 a formát `%1.1f`. |
| Výpočet | CZ `00416D5E → 00416D78 → 0041700C` | Načte oba bajty bez znaménka. K bajtu hodnoty se přičte posun. Výsledek se vynásobí parametrem z hlavičky a koeficientem. Následuje formátování. |

Tím je pro český soubor rozhodnut [dřívější rozpor dvou veřejných dekodérů](../RE_2026-12-15/overeni_fora_a_winols.md). Program odpovídá variantě s odečtením 128. Pro q = 33 by vynechání posunu posunulo výsledek o 48,64° na +12,54°.

### Co s poznámkou −37,5°

| Vnitřní E2C5 včetně mezí | q hex | q desítkově | Výpočet | Model zobrazení |
|---|---|---:|---:|---:|
| 0–2 | 04 | 4 | −47,12° | −47,1° |
| 99–102 | 1D | 29 | −37,62° | −37,6° |
| 103–106 | 1E | 30 | −37,24° | −37,2° |
| 115–118 | 21 | 33 | −36,10° | −36,1° |
| 123–126 | 23 | 35 | −35,34° | −35,3° |
| 239–255 | 40 | 64 | −24,32° | −24,3° |

Ze všech 256 vnitřních hodnot vychází 61 různých výsledků. Hodnotě −37,5° je nejblíž −37,62°. Přesně −37,5° se neobjeví ani po zaokrouhlení na jedno místo. Původní obrázek mohl popisovat odhad nebo jinou stupnici. Ze samotné poznámky to nerozlišíme.

**Proč z toho nedělat převod mapy `111BA`.** E2C5 už zahrnuje volbu základu a korekce. Jednomu odeslanému q může odpovídat několik vnitřních stavů. Třeba 239 a 255 mají totožný výsledek. Až po E2C5 program zpracuje opravy po slotech, omezení a plánování výstupu proti zachycené značce. Bez [fyzické vazby značky na HÚ](../RE_2026-12-03/absolutni_predstih.md) zobrazené stupně neurčují skutečný úhel jiskry.

## 2. Nová možnost sledování volby při volnoběhu

Skupina 019 má hlavičku `1843D`. Pole 2 až 4 používají `88 01 00`. Typ 88 v české verzi pracuje s maskou bitů, parametr 1 ponechá bit 0. ECU ve všech čtyřech obrazech připravuje právě 0 nebo 1.

| Pole | Zdroj v kódu ECU | Význam |
|---|---|---|
| 019.2 | `199F6` testuje FD18.6 a uloží E67B | V příručce na 01-23 se při opravách nevyhodnocuje. Pro výběr složky v kódu je to bit masky 0x40. Přesná funkce přívodu zůstává otevřená. |
| 019.3 | `19A06` testuje FD18.4 a uloží E67C | Stav klimatizace, bit masky 0x10. |
| 019.4 | `19A16` testuje FD18.5 a uloží E67D | Kompresor A/C. Tato konkrétní maska jej nepoužívá. |

Při stejném stavu příznaků v okamžiku výpočtu `8F5C–8F90` odpovídá maska hodnotě `64 × pole 2 + 16 × pole 3`.

| 019.2 | 019.3 | Maska | Čtená složka | Příprava FD18.15 = 0 | Příprava FD18.15 = 1 |
|---:|---:|---|---|---|---|
| 0 | 0 | 00 | E08C | 1151A | 11514 |
| 0 | 1 | 10 | E090 | 1148E | 118F6 |
| 1 | 0 | 40 | E08E | přímo nula | 11488 |
| 1 | 1 | 50 | E092 | přímo nula | 118F0 |

`9650–965A` v běžné variantě FD18.6 maže. Při FD18.15=1 může do bitu přenést FD62.9. **Z 019.2 = 0 nelze zpětně rozlišit obě sady.** Skupina 019 přímo neobsahuje FD18.15 a nedokládá současnost vzorku s aktualizací křivek. Nalezené přiřazení proto nezvyšuje počet plně uzavřených adres. [Podmínky jednotlivých větví](../RE_2026-12-15/dalsi_overeni_12.md)

## 3. Další použitelné vazby

- **002.3 a 013.3** přebírají E251 z `19CF8` a `19B18`. Převod 86 s parametrem 1 dává číselně km/h. Příručka pro 002.3 tento údaj nevyužívá. Čtení vstupní hodnoty neposkytuje důkaz o běhu `16998` nebo o čtenáři výsledku `10D24` ve F690.
- **005.4** čte E254. Typ 8C používá 17 uzlů se sklonem 12 na 16 vstupních kroků a odečte 48. V celočíselném výpočtu je to `floor(0,75 × E254) − 48`. Změny křivky `10D29` při 104, 132 a 172 raw odpovídají 30, 51 a 81 °C. Skupina neposílá E2CE. Hodnota na dolním uzlu 51 vychází v programu −10 °C, v nezaokrouhlené škále −9,75 °C.
- **014, 015, 016 a 018.3** používají pro korekce stejný číselný posun i faktor jako 8F. U typu 97 je ale jiný popisek, `CF` a dvě desetinná místa. Skupina 014 obsahuje v pořadí F6A2, F6A5, F6A3 a F6A4. Tato čtveřice je shodná se zdroji polí 3 a 4 skupin 015 a 016. `16CE8–16D04` přebírá E2E9 až E2EC. Příručka na 01-23 přiřazuje 015/016 ke snížení úhlu při klepání a rozlišuje jen dvojice válců.
- **017** používá horní bajty F676, F67C, F678 a F67A. Při typu 8A a parametru 20 vychází `0,020 × B` ve voltech. Manuál zde používá Vss. Z hodnot nelze samostatně rozhodnout o skutečném klepání motoru.
- **Typ 98** dostává ve všech deseti nalezených skupinách včetně 018.2 bajt E258. V české verzi má samostatnou rutinu `00418644`. Její číselný výpočet je `B × 217 × 0,025`. Například bajt 0x50 dá programu 434,00, zatímco v [interním měřítku E258](../RE_2026-12-04/audit_castecne_zatizeni.md) odpovídá 40 kPa. Jde o tlakový signál, který může mít i náhradní zdroj. Obecný popisek hmotnosti vzduchu není důkaz měření hmotnosti.

## 4. Jak výsledek použít

[Offline stránka](../../docs/diagnostika-4091.html) obsahuje převody 24 skupin s hlavičkou 02 a čtyřmi bajty dat F4. Výchozí hodnoty jsou vytvořené příklady. Číslo skupiny pochází z kontextu záznamu, samotná odpověď F4 ho neobsahuje. Zvláštní desetipolová skupina 000 je mimo tento formát.

[Samostatný Python dekodér](../../04_Skripty/simos_4091_decode.py) načte lokální profil JSON a pracuje bez instalace VAG-COMu. Přijímá čtyři hexadecimální bajty nebo blok s délkou 07, počítadlem, typem F4 a volitelným koncovým 03. Příklady z kořene projektu jsou syntetické.

```powershell
python -B 04_Skripty/simos_4091_decode.py 018 "19 50 80 21"
python -B 04_Skripty/simos_4091_decode.py 019 "07 42 F4 19 00 01 00 03"
```

[Ověřovací skript](../../04_Skripty/verify_vag4091_simos_2026_12_16.py) vyžaduje místní podklady a Python s knihovnou pefile. Porovnává oba PDF, verze a otisky souborů, signatury vybraných instrukcí, cíle volání a popisovače 17 typů. Pro všech 96 polí prochází 256 vstupních bajtů, celkem 24 576 případů modelu. U 018 kontroluje každou možnou hodnotu E2C5 včetně zpětného intervalu a u 019 každou hodnotu dolního bajtu FD18. Kontroly představují statický rozbor a výpočet nad uloženými bajty. Není to test skutečného uživatelského rozhraní VAG-COMu ani záznam z auta. Ostatní pole používají převod před formátováním a desetinný formát modelovaný v Pythonu. Na hranicích zaokrouhlení a v lokalizaci se skutečné zobrazení může lišit.

Po ověření lze [obnovit data ve stránce](../../04_Skripty/build_simos_4091_view.py). Oba nástroje mají výstup v projektu. Zdrojové obrazy a programy ponechávají beze změn.
