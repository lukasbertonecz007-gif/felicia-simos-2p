# Felicia 136M · modré značky, signál G28 a časování ventilů

17. 12. 2026 · [Přepočet a zdrojové souřadnice](rysky_G28.json) · [Ověřovací skript](../../04_Skripty/verify_4326_marks_and_phase.py) · [Program CC15 a CC25](hrany_a_horni_uvrat_136M.md) · [Publikovaný průběh G28](oscilogram_2008.md)

**Z fotek lze odhadnout, kde se klika zastavila při odečtu 5 V. Úhel první změny signálu se z nich určit nedá.** Dosavadních zhruba 210° se nesmí použít jako poloha hrany G28. Stejně tak nelze odečíst půlotáčku a použít zbytek jako předstih.

## Naměřené hodnoty a předpoklady

Uživatel uvádí rok 2000, původní motor i převodovku, napájení 5 V mezi kontakty 1 a 3 a údaj přibližně 0,7 V na signálu při předpokládaném srovnání s nulou. Další odečet signálu byl přibližně 5 V. Napájení a výstup čidla jsou dvě různé veličiny. Model předpokládá, že oba odečty signálu odpovídají stejnému zapojení a reprezentují nízkou a vysokou úroveň. Přesná poloha přechodu mezi odečty zaznamenána nebyla. Chybí i nezávislé ověření nuly podle polohy pístu.

Na fotografiích 8633–8635 byla za pevnou referenci použita horní modrá stopa vlevo od středu a za pohyblivou stopa na dolním okraji řemenice. Předpokládáme počáteční souběh obou značek a otáčení po směru hodinových ručiček při pohledu na řemenici. Tři pohledy na jednu koncovou polohu neposkytují tři vzorky signálu za sebou. Snímek 8626 před vytvořením značek neurčuje výchozí polohu. Pohled 8636 pod ostrým úhlem nepoužívám k výpočtu.

| Snímek | Střed podle šroubu | Střed odhadnutý kružnicí obvodu |
|---|---:|---:|
| 8633 | 207,5° | 206,6° |
| 8634 | 215,5° | 215,9° |
| 8635 | 215,7° | 215,1° |

Úhel je rozdíl dvou směrů od odhadnutého středu v rovině snímku, modulo 360°. Pro kontrolu se porovnala tři nastavení rozpoznání modré barvy a dva různé odhady středu. Posun obou souřadnic každého bodu o ±4 pixely v krajních kombinacích dává 201,8–221,4°. Jde o citlivost odečtu. Neřeší rozdíl hloubky obou značek, perspektivu, případnou chybu při označení nuly ani počet celých otáček.

## Proč chybí první přechod

Při dvou shodně rozmístěných hlavních hranách vzdálených 180° a úseku širokém 48° zbývá mezi úseky 132°. Druhá zvažovaná šířka 54° dává mezeru 126°. Ve vzoru složeném z [publikovaného oscilogramu Felicie 1.3 MPI, obr. 1](https://www.combustion-engines.eu/pdf-117280-46474?filename=Computerized-diagnostic-f.pdf#page=3) a opakování po 360° vychází nejdelší interval bez přechodu přibližně 133,1°. Autoři popisují rušený signál. Snímek nemá značku HÚ. Převod času na úhel předpokládá rovnoměrné otáčení.

Pro každou ze tří variant byly zkoušeny obě polohy rozlišovacího zubu, obě polarity a tři koncové polohy. Každý z 36 scénářů vyhodnocuje 3 600 možných počátečních natočení v krocích 0,1°. Při shodě počáteční a koncové úrovně se zadáním vyšlo **3 nebo 5 přechodů**. To je počet v idealizovaném vzoru při spojitém snímání. Nelze ho přisoudit skutečnému multimetru ani jednotlivým odečtům po zapnutí zapalování.

Příklad pro 48° a nejprve jednoduchý úsek ukazuje nejednoznačnost i při přesném zastavení na 210°. Následující polohy jsou zvolené pro matematický test.

| Předpokládaná poloha předchozí hlavní hrany | První změna po výchozí nule | Stav při nule | Stav při 210° |
|---|---:|---|---|
| 30° před nulou | +18° | nízký | vysoký |
| 38° před nulou | +10° | nízký | vysoký |

Obě odlišné polohy vyhovují také všem šesti odhadům z fotografií. Ani přesnější změření průměru řemenice by tuto nejednoznačnost neodstranilo.

## Co zpřesnil odkaz na JMJM

[Přehled vaček JMJM](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-casovani-rozvodu.php) uvádí pro pozdější 781.136M označení AMH. Hodnoty z řádku pro 136M souhlasí s [dílenskou příručkou Škoda, tabulka 00-2](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=8). Výrobce uvádí měřicí vůli 0,43 mm. Je to podmínka ověření časování v tabulce.

| Událost | Jmenovitá poloha |
|---|---:|
| Otevření sání | 22° před HÚ |
| Zavření sání | 52° po DÚ |
| Otevření výfuku | 57° před DÚ |
| Zavření výfuku | 17° po HÚ |

Obě doby otevření jsou 254° kliky. Překrytí je 22° + 17° = 39°. Střed intervalu od −22° do +17° je −2,5°. Při přesně známých okamžicích podle tovární definice by jmenovitá HÚ ležela 2,5° po jejich úhlovém středu. Stejná výška vahadel pozorovaná okem ani stejný zdvih ventilů tuto dvojici okamžiků neurčují. V dodaných údajích není žádná z těchto událostí zaznamenaná společně s G28. K signálu čidla proto nelze přičíst ani odečíst 2,5°.

- [JMJM o Simosu 2P](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-siemens-simos2p.php) potvrzuje přiřazení kontaktů ECU 62, 67, 76 k napájení, signálové zemi a G28. Uvedená období výroby označuje autor jako orientační. Přímo v původním obrazu na `18000`, `1007F` a `18014` jsou `5WP4326`, `7014` a `047906030N`. V obrazu 4329 je `7016`. Rok vozidla sám neurčuje použitý firmware. Soubor 50.TUN má `5WP4352` a `7014`, takže kombinace údajů nesouhlasí s řádkem 4352/7012 na webu.
- [JMJM o setrvačníku](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-spojka-setrvacnik.php) rozlišuje dva výřezy a přídavný zub. Autor spojuje zub s dvojicí 1 a 4. [VW SSP 203, str. 14](https://www.volkspage.net/technik/ssp/ssp/SSP_203.pdf#page=14) u příbuzného litrového motoru spojuje zub s dvojicí 2 a 3. [SEAT SSP 58, str. 14 a 17](https://www.vag-technique.fr/ext_files/ssp/seat/SSP_058_Moteur_1.0L_Simos.pdf#page=17) uvádí signál 48° před HÚ u vlastní litrové aplikace. Proto jsou obě přiřazení ve výpočtu oddělená a údaj o absolutní poloze litrového motoru není použit pro Felicii.
- [Katalog pro Felicii 2000](https://oemwolf.com/skoda/czech_republic/felicia/2000/engine/crankshaft_camshaft_piston.html) uvádí 047 105 269 A také v dalším oddílu bez předchozího časového omezení. Kóta citlivého bodu snímače v tomto katalogu chybí. [Tovární montážní obrázek S13-0067](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=34) určuje orientaci přerušeného segmentu při montáži.
- [Nastavování předstihu na JMJM](https://jmjm.cz/clanky-skoda-felicia-1300-favorit-zapalovani-rozdelovac.php) se týká rozdělovače. Zmíněných 5° není doložený základ pro 136M se Simosem 2P.

**Výsledek.** Pro 136M zůstává nejsilnější jmenovitý model šířky 48°. K pevnému přiřazení zbývá kótovaný vztah G28 a kliky pro tento motor nebo společný záznam mechanické HÚ a G28. Pro ověření skutečné jiskry patří na stejnou časovou osu také výboj příslušné dvojice válců. Bez tohoto podkladu zůstávají absolutní úhel hrany i předstih v JSON prázdné. Inventář 172/184 se nemění.

Reprodukce z kořene projektu příkazem `python -B -X utf8 04_Skripty/verify_4326_marks_and_phase.py`. Volba `--photos` obnoví ověření barevných bodů z původních příloh pomocí OpenCV, NumPy a Pillow. Skript nic nezapisuje do obrázků, BINů ani hardwaru.
