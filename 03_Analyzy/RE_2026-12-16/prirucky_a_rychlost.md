# Felicia 1.3 MPI · rychlost vozidla, diagnostika a zbývající kalibrace

16. 12. 2026 · 5WP4326 / 047 906 030 N · [17 příruček a jejich otisky](prirucky_17.csv) · [Index stran](index_prirucek.json) · [Ověření kódu a tří záznamů EEPROM](rychlost_a_volnobeh.json)

**U sériové Felicie 1.3 MPI podle prověřených schémat pravděpodobně do motorové jednotky nepřichází signál rychlosti jízdy.** Mechanický rychloměr, otáčky motoru a otáčky kol ABS mají odlišné cesty. Firmware má větev pro rychlost, ale pro zdejší 4326 chybí mezi skutečnými vstupy a výpočtem rychlosti doložené propojení. Konkrétní vůz ani jeho případné dodělávky se neměřily.

Zůstává **172 doložených funkcí ze 184 pevných tabulkových adres**. U všech 12 otevřených je známá struktura. Důkazy o původním záměru některých větví jsou teď silnější. Pro jejich zařazení do aktivní sériové kalibrace chybí rozhodující vazby.

## 1. Co se ve Felicii skutečně propojuje

| Zjištění | Přímý podklad |
|---|---|
| Rychloměr pohání hřídelka s pastorkem a pružný náhon. Na obou koncích je mechanické spojení. | [Převodovka, 34-33, str. 69 PDF](https://epowering.cz/data//vozidla/skoda-felicia/Podvozek_a_p%C5%99evodovky/P%C5%99evodovka.pdf#page=69), [elektrická zařízení, 90-6, str. 44](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata/Elektrick%C3%A1_za%C5%99%C3%ADzen%C3%AD.pdf#page=44), [demontáž 1.3, str. 10](https://epowering.cz/data//vozidla/skoda-felicia/Motorizace/Motor_1,3_Benzin.pdf#page=10) |
| Signál G28 na kontaktu 76 patří otáčkám motoru. Starší schéma 31/4 používá označení G40. | [31/4, str. 184](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata/Sch%C3%A9mata.pdf#page=184), [43/4, str. 350](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata/Sch%C3%A9mata.pdf#page=350), [kontrola G28, str. 87](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata_vst%C5%99ikov%C3%A1n%C3%AD/MPI_Simos_2P.pdf#page=87) |
| Spoj T52/6 s T10c/7 na přístrojovce slouží otáčkoměru G5. | [Hledání závad, 10/4, str. 60](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Hled%C3%A1n%C3%AD_z%C3%A1vad.pdf#page=60) a [nezávislý český popis J361](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-siemens-simos2p.php) |
| G44 až G47 jsou na jednotce ABS J104. Na listu 54/3 je J361 u napájení. K patří diagnostice. Na kontrolovaných listech není výstup rychlosti kol k J361. | [ABS 54/3, str. 391](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata/Sch%C3%A9mata.pdf#page=391) a [54/4, str. 392](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata/Sch%C3%A9mata.pdf#page=392), porovnány i strany 393–394 |
| Výbava s klimatizací přidává napojení J361 na J229 a J301 přes T52/10 a T52/18. Z těchto vodičů nelze odvodit silniční rychlost ani přímo ztotožnit jednotlivé bity procesoru. | [43/3, str. 349](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata/Sch%C3%A9mata.pdf#page=349) a [66/3–4, str. 437–438](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata/Sch%C3%A9mata.pdf#page=437) |

Pro LX i GLX rozlišuje [rejstřík, str. 15–17](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Rejst%C5%99%C3%ADk_elektrick%C3%A9_%C4%8D%C3%A1sti.pdf#page=15) varianty 135/136 MPI od června 1996 do prosince 1997 a od ledna 1998. Zkontrolovány obě sady motorových listů [31/2–5](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata/Sch%C3%A9mata.pdf#page=182) a [43/2–5](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata/Sch%C3%A9mata.pdf#page=348). V [přehledu kontaktů J361, 4/9, str. 21](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Mont%C3%A1%C5%BEn%C3%AD_m%C3%ADsta_a_pinout_konektor%C5%AF.pdf#page=21) není vypsán kontakt 20. Kontakty 6 a 76 vypsané jsou. Ani mechanický náhon sám o sobě by ovšem nevyloučil doplňkový elektrický snímač.

**Proč lze na internetu najít i opačnou odpověď.** U jiného použití Simosu 2P ve VW Lupo 1.0 AHT popisuje [dílenská příručka, oddíly 5.3 a 5.4, str. 99–101](https://www.scribd.com/document/709261667/vw-lupo-simos-injection-system-eng) signál jízdy z panelu na kontaktu 20, sledování skupiny 002.3 a samostatný výstup otáčkoměru na 6. To ukazuje, že software této rodiny dokáže s rychlostí pracovat. Schéma Lupa nelze přenést na Felicii. [Montáž palubního počítače na FeliciaKlubu](https://www.feliciaklub.cz/navody/palubni-pocitac-2.html) a [slovenský projekt Svetelektro](https://svetelektro.com/clanky/palubny-pocitac-skoda-felicia-393/) používají doplněné snímání u rychloměru. Ani to nedokazuje vstup do J361.

## 2. Kontrola hypotézy v programu 4326

**`10D24` má doložené čtení uvnitř funkce a neprokázané spuštění.** Přímá inicializace na `8DE0` nuluje F674. Druhý přímý přístup k tomuto slovu je až jeho čtení na `16998`. Před funkcí je návrat. Nebyl nalezen další přímý vstup ani výskyt malého endianového slova 0x6998. Vzdálené ukazatele `18626` a `186FA` míří až do `169E2`.

Pokud by se funkce přesto zavolala, pro F674 < 3 uloží do E251 nulu. Jinak počítá `min(255, floor(F674 × 3600 / 3900))`. Všechny buňky `10D24` mají hodnotu 18. Do F690 se při inicializaci ukládá 1 a na `169D8` by se zapsalo 18. Dalšího funkčního čtenáře F690 se nepodařilo doložit. Výpočetní jednotku F674 nelze zpětně určit pouze z dělitele.

| Přístup k E251 | Co se včetně výjimek prokázalo |
|---|---|
| `19CF8` a `19B18` | Pole 002.3 a 013.3 kopírují tentýž bajt E251. Dva stejné diagnostické údaje nejsou dvě nezávislá měření. |
| `CAE6 → 51AC` | Pod prahem 15 mohou následovat operace s F6EA, F700 a stavem klimatizace. Nula též leží pod prahem. |
| `9438–946A` | Nenulová větev přičítá navíc `ROM[1014F] × 256`. Konstanta je ve všech čtyřech obrazech nulová, takže samotná změna E251 v tomto místě součet nezmění. |
| `9D80–9DE0` | Při nule se maže FD2E.5. Při nenulové hodnotě a splnění dalších podmínek se nastaví FD2E.5 rovnou nebo se založí F6E2 = 300. Index 2 banky F6DE má v `185CC` cíl `A1E4`, který zruší FD2E.6 a nastaví FD2E.5. Při 10 ms na krok jde nominálně o 3 s. Volí se meze E0BC. |
| `A176–A19C` | Pokud E251 > 0, E24E > 0, E0D0 < 800 a FD18.15=0, program v tomto kroku zvedne E0D0 na 800 a E0DE na 3 200. Jde o mezivýsledek. |
| `169E2–16A4C` | Výpočet poměru vyžaduje mimo jiné FD18.15=1. Křivka `10E45` je nulová a řádky `10F14/10F38` mají přes všech šest sloupců stejnou hodnotu. |
| Seznam `10404` | V AC4329 a 5WP4352 obsahuje `10446` E251 jako zdroj pro kopii bajtu na logickou adresu 2251. Obě 4326 mají délku seznamu nula. Kopie nevyrábí nový vzorek rychlosti. |

Tři sekundy F6E2 se nesmí zaměnit s **`10D31`**. Ta nastavuje jiný čítač F6E8, index 5 a návratovou funkci `96F4`. Žádné prověřené zapojení ani příručka nedoložily, že FD30.0 po jeho doběhu něco ovládá mimo blokaci opakovaného založení. [Původní časový rozbor](../RE_2026-11-04/software_timers.md)

## 3. Starší příručka doplňuje české vydání

[České vydání, str. 26–30](https://epowering.cz/data//vozidla/skoda-felicia/Elektrick%C3%A1_%C4%8D%C3%A1st/Sch%C3%A9mata_vst%C5%99ikov%C3%A1n%C3%AD/MPI_Simos_2P.pdf#page=26) vynechává skupiny 013, 014 a 018 pro účely oprav. U 002.3 uvádí km/h a zároveň radí údaj nevyhodnocovat. Totéž platí pro 019.2. [Anglické vydání Felicia Simos 2P, 10/1996, 01-16 až 01-18](https://www.scribd.com/doc/311709149/Simos-2P) má starší popisy. Dostupná je kopie se strojovým přepisem. Přiřazení níže se opírají také o skutečné instrukce. [Druhá kopie stejného vydání](https://www.scribd.com/document/359152210/skoda-felicia-Simos-2P-fuel-system-pdf) nemá váhu dalšího nezávislého pramene.

| Skupina | Starší význam | Kontrola kódu a hranice závěru |
|---|---|---|
| 007.2 a 007.3 | Adaptace volnoběhu bez zařazeného režimu jízdy a s ním | `19C28–19C42` berou E0AC a E0AE. Podporuje význam bitu FD18.6. |
| 013.3 a 013.4 | Rychlost a spotřeba za přibližně 30 s | E251 a E28C. Všechny obrazy mají pro výpočet E28C nulový koeficient. |
| 014 | Korekce při klepání ve čtyřech polích | `19AE4` čte F6A2, F6A5, F6A3, F6A4. Tyto zdroje přesně odpovídají 015.3, 015.4, 016.3 a 016.4. Novější příručka rozlišuje jen dvojice válců, proto nepojmenovávám jednotlivé válce. |
| 018 | Snížení momentu, údaj časování zážehu | `19A3C` přebírá F6A2 stejně jako 015.3. Pole 018.3 proto není samostatným důkazem požadavku převodovky. Pole 018.4 používá ztrátový převod E2C5. Název pole neřeší mechanickou referenci. |
| 019.2 | Poloha voliče, neutrální a jízdní režim | `199F6` přímo testuje FD18.6. Stejnou logiku popisuje [příručka příbuzné Octavie se Simosem 2](https://workshop-manuals.com/skoda/octavia-mk1/drive_unit/1.6_ltr./74_kw_engine_simos_2_injection_and_ignition_system/self_diagnosis_v.a.g_inspection_service/self-diagnosis_ii/read_measured_value_block_display_groups_011_to_099/). Fyzický vstup voliče v této Felicii nebyl prokázán. |

### Nově ověřený výpočet spotřeby 013.4

`466E–4680` přičítá při FD12.5=0 a FD16.15=0 interní délku vstřiku E0E6 do 32bitové dvojice E118/E11A. `8DD4` zakládá F72A na 30. V bance od F718 je to index 9. `1790C–17914` vybere ukazatel `1863C + 4×9 = 18660` na `00:4A5C`. Perioda jedné obsluhy je podle dřívějšího časového modelu nominálně 1 s. Při běžné kadenci tedy souhlasí 30 sekund uvedených v manuálu.

`4A5C–4A8E` provede `x = min(65535, součet >> 11)` a následně `E28C = min(65535, floor(x × ROM16[1026C] / 4096)) >> 8`. Vlastní 4326, OK4326, AC4329 i 5WP4352 mají na `1026C` slovo 0. Pro všech 65 536 vstupů x proto vychází **0**, nezávisle na rychlosti. Druhý nalezený přímý zápis `4AB6` rovněž ukládá nulu. Převod typu 90 ve [zkoumané české diagnostice](VAG_4091_Simos.md) by pro tento stav zobrazil 0,0 l/h. Z něj nelze usuzovat na skutečnou spotřebu.

## 4. Alternativní volnoběh a nově ověřené hodnoty EEPROM

Na `9382–93A6` se E0AE použije jen při současném FD18.15=1 a FD18.6=1, jinak E0AC. `964C–965A` v běžné konfiguraci FD18.6 nuluje. V alternativě ho přebírá z FD62.9. Dva nezávislé výběry podle `FD18 & 0x50` jsou v `8F5C` pro požadavek klapky a `A064` pro otáčkový cíl. Následující tabulka je početní rozbor **pouze alternativy FD18.15=1**.

| 019.2 / 019.3 | Maska | Teplotní složka klapky | Křivka cíle | Poslední uzel cíle při E253=171 |
|---|---|---|---|---:|
| 0 / 0 | 00 | `11514` → E08C | `11E24` | 800 ot/min |
| 0 / 1 | 10 | `118F6` → E090 | `11E30` | 717 ot/min |
| 1 / 0 | 40 | `11488` → E08E | `11B36` | 855 ot/min |
| 1 / 1 | 50 | `118F0` → E092 | `11B2A` | 800 ot/min |

Všechny zdejší obrazy na `1004D` mají 0x80 a inicializují FD18.15 na nulu. `10E76` leží ve stejné alternativě, ale vstupuje odděleně přes E0A0 a FD22.6. Větve odpovídají společnému programu pro více konfigurací. Přiřazení celé alternativní sady konkrétnímu typu převodovky je nadále hypotéza. **Ani nastavená klimatizace sama neaktivuje FD18.15.** [Podmínky jednotlivých křivek](../RE_2026-12-15/dalsi_overeni_12.md)

`8E6C → DBEC` ověřuje osm bajtů od E644 proti slovu E64C. Podle již ověřené základny E584 jde v místních souborech o bajty `C0–C9`. Tři znaménková slova z `C2/C4/C6` se čtou do E0AC, E0AE, E0B0. `DE68` je kopíruje zpět. Kontrola součtu prošla u všech tří výpisů, `10149` = 0. Pro nízkoúrovňový příjem slova na `39F0` platí i zde [omezení vlastního čtení](../RE_2026-12-15/volba_125A6_a_adaptace.md).

| Vzorek | E0AC | E0AE | E0B0 | Součet hex | Model 007.2 / 007.3 |
|---|---:|---:|---:|---|---|
| M93C56 bez popisu | 5 243 | 0 | 0 | 0090 | 1,08 / 1,00 |
| Označený 4329 | 5 243 | 0 | 2 621 | 00D7 | 1,08 / 1,00 |
| Označený „po startu“ | 5 243 | 0 | 0 | 0090 | 1,08 / 1,00 |

Na větvi `9ED8–9F28` se podle FD18.11 a FD18.6 volí jedna ze tří adaptací. `98BC–996C` při průchodu učicími podmínkami omezuje E0AC a E0AE na horní mez `103FC` = 5 243, u E0B0 na `103FA` = 2 621. E0B0 vstupuje přes `92AA` do kompenzace zátěže. Zjištěná shoda s horními mezemi neprokazuje závadu, příčinu rozdílu, aktuální RAM ani původ neoznačeného vzorku.

## 5. Oprava chování zavřené klapky a zbývající větve

**`10FA8` a `11406`.** Opravuji [starší záznam](../RE_2026-12-04/audit_kratkodoba_reakce_klapky.md). Skok na `CAC2` při FD34.0=1 jde na `CB60`. Ruší stav plné zátěže a po `CB66` bez dalšího skoku následuje `CB68`. Pokles E279−E275 nad 4 může tedy spustit `CB86` i při už zavřené klapce. Pro rozdíl 4 se příznak touto instrukcí nenastaví, pro 5 ano. U přímé cesty k `7604` musejí být navíc FD12.3 a FD34.0 nastavené a E002 ≥ E0D4.

Nově je doloženo, co obě zakázané meze porovnávají. `C782–C7B2` při E258 ≥ minulému E25C kopíruje `E258 × 256` do E018. Při poklesu jej přes `1C214` přiblíží k cíli o osminu rozdílu s ořezem k nule. Horní bajt E019 tedy představuje tlakovou hodnotu s pomalejší reakcí při poklesu. `7604–7612` tvoří `E01D = max(E019 − E258, 0)`. Například při změně 180 → 100 s výchozím ustáleným stavem dostaneme 170 a rozdíl 70. Při opakování 100 se E019 přepíše na 100 a rozdíl klesne na nulu.

`7634` by potřebovalo E01D > 255. I při hypotetickém dalším čtení by `7642` požadovalo E019 > 255, protože `10FA8` má samé hodnoty 255. Oba testy tedy zůstávají neprůchodné. Jiná větev `152AA–152BE` skutečně používá E019 jako osu `11E6C`. Přítomnost vypočteného tlaku není důkazem aktivace `10FA8` ani závislé `11406`.

**`10D71` a `125DA`.** Potřebují FD1A.2. Ani znalost stavu klapky neumožní splnit požadavek na E24F pod −128. `16FFE–1700A` navíc přímo omezuje zdroj na −128 až +127. Nový aktivní zapisovač se nenašel. **`10D29`** má přesný vstup 005.4, ale výstup E2CE zůstává bez doloženého navazujícího čtenáře.

### `111BA` a mechanická reference

Příručka [motoru 1.3, str. 33–34](https://epowering.cz/data//vozidla/skoda-felicia/Motorizace/Motor_1,3_Benzin.pdf#page=34) dokládá orientaci přerušeného segmentu při HÚ. [Servisní hodnoty, str. 40 a 43](https://epowering.cz/data//vozidla/skoda-felicia/Ostatn%C3%AD/Servisn%C3%AD_prohlidky.pdf#page=43) přenechávají předstih jednotce. [Polská měřicí práce, str. 27, obr. 1](https://yadda.icm.edu.pl/baztech/element/bwmeta1.element.baztech-article-LOD5-0013-0003/c/httpwww_bg_utp_edu_plartsilniki20spalinowe2008ptnss-2008-ss1-103.pdf#page=3) zobrazuje problémový signál snímače otáček motoru. Chybí společná stopa HÚ a jiskry.

[Volkswagen SSP 201, str. 25](https://www.volkspage.net/technik/ssp/ssp/SSP_201.pdf#page=25) popisuje příbuznost motoru AHT a Felicie 1.3. [SSP 203, str. 14](https://www.volkspage.net/technik/ssp/ssp/SSP_203.pdf#page=14) uvádí pro **AHT 1.0** rozteč 48° a polohu značky 24,5° vůči okraji souvislého segmentu. V programu 4326 na `061C` a `0672` jsou při akvizici násobky 45 a 33 stejného základu. Pokud by 45 jednotek znamenalo 180°, jejich rozdíl by byl 48°. Je to konzistentní s příbuzným řešením. Číslo 24,5° však není doložený posun snímané hrany konkrétní Felicie vůči HÚ. **Žádný z těchto úhlů jsem nedosadil do převodu `111BA`.**

## 6. Kontrola zdrojů a reprodukce

Z [katalogu EPOWERING](https://epowering.cz/dilenske-prirucky/skoda-felicia) bylo získáno všech 17 dokumentů. Textová vrstva byla prohledána na všech 2 056 stranách. U 93 stran s méně než 50 znaky proběhla i kontrola náhledů podle podílu kresby. Ručně byly prohlédnuty vybrané skeny včetně obrazových listů ABS. Nejde o ruční přečtení každého řádku. OCR zaměňuje znaky. [Index](index_prirucek.json) slouží k hledání, absence výrazu sama nic nevylučuje. Příručky 1.3 a MPI z katalogu se po bajtech shodují s dřívějšími projektovými kopiemi.

Rešerše českých, slovenských, anglických, německých, polských a ruských zdrojů zahrnula adresy s označením Simos 2P, čísla 5WP, identifikaci 047906030N, přehledy měřených bloků, signál rychlosti, úhel kliky a tabulky pro WinOLS/XDF. U části fór brání přístupu omezení indexace nebo nedostupná příloha. Nenašel jsem veřejné přiřazení všech dvanácti adres ověřitelné na této revizi.

[Veřejný soubor KAT-Dumps pro 4326](https://github.com/KaraZajac/KAT-Dumps/blob/ebed2970f58753216d0f520904b390892c2fd820/ecu-files/Skoda/FELICIA/Skoda%20Felicia%201.3%20MPI%2068.0%20Siemens%20Simos%202P%205WP4326%20Hw%20SK2P0S9001047906030N%20Sw%200011101800330000.ORI.bin) jsem porovnal se zdejším OK4326. Shoduje se všech 131 072 bajtů, identifikátor objektu Git je `6a2df349150e6f62c75ca7a7089e69ce8de81fe9`. Jde o shodnou referenci. Původ dat nemusí být nezávislý a rozdíl 2 037 bajtů proti vlastnímu čtení zůstává. Další nalezená [diskuze o 4327](https://www.checksum.cz/forum/viewtopic.php?p=21056) se týká 40kW 047906030M, proto odtud nebyly přeneseny adresy.

**Praktická kontrola popisků.** Ve veřejném [zdrojovém souboru diagnostiky Felicie](https://github.com/lukasbertonecz007-gif/Diagnostika-Felicia-1.3MPI-arduino-/blob/77783b7e7a4066c4b408a469ce9657bc96559828/pc/FeliciaKLineDiagApp/FeliciaKLineDiagApp.cs#L973-L1018) jsou dva označené neověřené popisky pro rychlost a předstih. V [seznamu polí téhož programu](https://github.com/lukasbertonecz007-gif/Diagnostika-Felicia-1.3MPI-arduino-/blob/77783b7e7a4066c4b408a469ce9657bc96559828/pc/FeliciaKLineDiagApp/FeliciaKLineDiagApp.cs#L1463-L1466) jsou popisky odlišné. V této ECU **005.1 jsou otáčky, 003.4 střída nastavení klapky**. Rychlost je formálně 002.3/013.3 a diagnostické časování 018.4. Není prokázané, že nesprávné popisky používá reálně aktivní čtečka. Cizí ani navazující repozitáře jsem neměnil.

[Kontrola instrukcí](../../04_Skripty/verify_felicia_speed_2026_12_16.py) znovu porovná 40 rozsahů čtyř ROM, cestu diagnostiky a tři místní desetibajtové záznamy. [Indexátor příruček](../../04_Skripty/index_felicia_manuals_2026_12_16.py) při spuštění bez parametrů stáhne PDF do dočasné složky a porovná hashe. Ve skutečné ECU se žádné hodnoty nečetly ani nezapisovaly.
