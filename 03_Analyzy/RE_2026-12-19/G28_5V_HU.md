# Která vzestupná hrana G28 leží u horní úvrati

19. 12. 2026 · Felicia 1.3 MPI, 136M / AMH, 5WP4326

[Kontrola autorovy konfigurace a způsobu ověření HÚ](G28_rusEFI_motor_a_HU.md). Říjnové XML uvádí 136B, vzestupnou hranu a dodatečný posun 30°. Listopadová oprava používá jiný vzor a autor popisuje volbu sestupné hrany. Konečný posun ani fyzické měření HÚ nejsou doložené.

**Pracovní model pro konec souvislého výřezu je přibližně 0° vůči HÚ.** Pro druhý výřez má vzor krátký zub a dvě vzestupné hrany. Zaslechnutí čerpadla mezi nimi nerozlišuje. Přesná poloha přechodu na přibližně 5 V u Lukášova motoru zatím nemá nezávislou mechanickou referenci.

[Výpočet a zkoušky](../../04_Skripty/verify_g28_5v_phase_136m.py) · [Číselné výsledky a otisky](G28_5V_HU.json) · [První hrana a relé J17](G28_J17.md) · [Přiřazení válců v Simosu](../RE_2026-12-17/G28_dvojice.md)

## Nový zdroj se zakreslenou HÚ

[Oprava rusEFI č. 7023](https://github.com/rusefi/rusefi/pull/7023), přijatá 1. 11. 2024, opravuje zrcadlově otočený vzor. Autor uvádí zkoušku na fungujícím autě a použití sestupné hrany vstupu. [Jeho schéma](https://github.com/user-attachments/assets/bef3c286-f449-424f-b8c4-64f370540d77) přímo vyznačuje HÚ u přechodu č. 5. Na oscilogramu chybí nezávislá stopa polohy pístu. V [původním příspěvku z diskuze](https://rusefi.com/forum/viewtopic.php?f=5&t=1937) je poloha HÚ výslovně nejistá. [Pozdější diskuze](https://rusefi.com/forum/viewtopic.php?f=17&t=2827) spojuje opravu se sériovým 5V Hallovým snímačem, výpadky synchronizace a nesprávnou orientací zubu. Přístup k neveřejným přílohám nebyl použit.

Pozor na dvě záměny. [Starší návrh č. 6995](https://github.com/rusefi/rusefi/pull/6995#issuecomment-2433501222) uvádí intervaly v součtu 360°, ale také nekonzistentní absolutní souřadnice. Například 314° + 44° je 358°, nikoli uvedených 348°. Tento návrh nebyl přijat. [Veřejný profil souvisejícího auta](https://www.rusefi.com/online/?user_id=2465&vehicleName=Felicia+1.3+MPI) z 18. 10. uvádí v názvu Felicii 1.3 MPI, v poli motoru 136B a objem 1,40 l. Jde o starší záznam. Nelze potvrdit, že test listopadové opravy proběhl na sériovém 136M nebo s nulovou uživatelskou korekcí.

### Rekonstrukce nulového bodu opraveného dekodéru

1. [Definice kola v přijaté verzi](https://github.com/rusefi/rusefi/blob/0251c4f1d526c3b0e563c34a334526a2767a9158/firmware/controllers/trigger/decoders/trigger_vw.cpp#L12-L25) obsahuje interní vzestupy ve 133°, 180°, 313° a sestupy ve 177°, 183°, 360°. Úhly se vztahují k počátku šablony. Při převodu na nízkou úroveň ve výřezu je polarita proti interní šabloně rusEFI obrácená. Tvar odpovídá oběma oscilogramům níže.
2. [Výběr synchronizační hrany](https://github.com/rusefi/rusefi/blob/0251c4f1d526c3b0e563c34a334526a2767a9158/firmware/controllers/trigger/trigger_decoder.cpp#L342-L353) a [test poměrů](https://github.com/rusefi/rusefi/blob/0251c4f1d526c3b0e563c34a334526a2767a9158/firmware/controllers/trigger/trigger_decoder.cpp#L657-L678) vybírají při rovnoměrné rotaci právě 313°. Jedině tam je podíl posledních dvou mezer uvnitř pásma 2 až 4. Vychází 133/47 = 2,83. Ostatní podíly jsou 180/133 a 47/180.
3. [Význam tdcPosition](https://github.com/rusefi/rusefi/blob/0251c4f1d526c3b0e563c34a334526a2767a9158/firmware/controllers/trigger/decoders/trigger_structure.h#L122-L130) je vzdálenost od synchronizace. [Uživatelský posun](https://github.com/rusefi/rusefi/blob/0251c4f1d526c3b0e563c34a334526a2767a9158/firmware/controllers/math/engine_math.h#L43-L47) se přičítá. Při jeho nulové hodnotě vychází `(313 + 227) mod 360 = 180°`. Další dvojice pístů je v HÚ po dalších 180°. Používáme jen osu obou HÚ. Číslování válců vychází ze sledování slotů Simosu.

| Úsek podle 4326 | Úhel v šabloně rusEFI | Změna při předpokládané polaritě G28 | Poloha podle šablony vůči příslušné HÚ |
|---|---:|---|---:|
| Válce 1/4, začátek | 313° | sestup | 47° před |
| Válce 1/4, konec | 360° | **vzestup** | **0°** |
| Válce 2/3, začátek | 133° | sestup | 47° před |
| Válce 2/3, zub | 177° | **vzestup** | **3° před** |
| Válce 2/3, konec zubu | 180° | sestup | 0° |
| Válce 2/3, konec celého výřezu | 183° | **vzestup** | **3° po** |

Tato šablona má šířky 47° a 50°. Je to aproximace pro rozpoznání vzoru. Samotné fungování jiného řídicího systému nedokládá přesnost jeho časování vůči pístu.

## Kontrola na dvou zveřejněných průbězích

[MaxxECU pro Felicii 1.3 MPI](https://www.maxxecu.se/webhelp/trigger_system-skoda_felicia_13_mpi.html) ukazuje [kolo s viditelným označením 047 105 269 A](https://www.maxxecu.se/webhelp/images/clip2193.png) a [oscilogram o rozměru 676 × 239 px](https://www.maxxecu.se/webhelp/images/clip2194.png). Vodorovné souřadnice průchodů středem úrovní jsou ručně odečtené přibližně jako 248,5 / 320,5 / 327,5 / 331,5 / 562 / 643,5 px. [Studie z roku 2008, obr. 1](https://www.combustion-engines.eu/pdf-117280-46474?filename=Computerized-diagnostic-f.pdf#page=3) dává [dříve uložené mediány](../RE_2026-12-17/oscilogram_2008.md) 349 / 427,5 / 435,5 / 440,5 / 694,5 / 784,5 px. Autoři studie popisují rušení signálu. Na žádném z obou průběhů není značka skutečné HÚ.

Označme x0 až x5 v časovém pořadí od sestupu na začátku výřezu se zubem. Při přibližně rovnoměrném otáčení předpokládáme `D = x4 − x0` pro 180°. Dvě vzestupné hrany u zubu dělí `180 × (x3 − x1) / D`. Pro jejich umístění vůči HÚ navíc zvolíme `δ`, polohu vzestupu 1/4 po HÚ. V tomto zápisu je záporná hodnota před HÚ. Pro přechod i u válců 2/3 platí `úhel = δ + 180 × (xi − x5 + D) / D`.

| Podklad | Šířka souvislého úseku | Šířka děleného úseku | Rozestup vzestupů 2/3 | První a druhý vzestup 2/3, pouze pokud δ = 0° |
|---|---:|---:|---:|---:|
| rusEFI | 47° | 50° | 6° | −3° a +3° |
| MaxxECU | 46,8° | 47,7° | 6,3° | −5,5° a +0,9° |
| Studie 2008 | 46,9° | 47,7° | 6,8° | −6,0° a +0,8° |

**Rozestup přibližně 6 až 7° není předstih vůči HÚ.** Poslední sloupec záměrně ukazuje důsledek předpokladu. U MaxxECU při posunutí každé z šesti souřadnic o ±1 pixel ve všech 64 kombinacích vyjde druhý vzestup v pásmu −1,44° až +3,14°. U studie ve stejném testu vyjde −1,31° až +2,85°. Nula leží uvnitř obou pásem. Test nezahrnuje chybu nuly, nerovnoměrnost otáčení ani zpoždění snímače. Nejde o statistický interval spolehlivosti. [List případného BRISK S33](https://www.brisk.cz/content/uploads/2015/07/Brisk-sensors_S33.pdf#page=2) udává maxima zpoždění vůči kovu ve svém pracovním rozsahu. Přiřazení S33 není potvrzené a pevná korekce se neodečítá.

## Co mění čerpadlo a ruční měření

Klíček zůstal zapnutý. Pokud je řízení ve stavu čekání a ostatní podmínky to dovolí, první zachycená změna může vyvolat povel J17 při obou polaritách. Čerpadlo nemá samostatnou informaci o pístu. Při stabilním rychlém sledu hran také nemusí mezi nimi vůbec vypnout.

Při správné nule 1/4, nízké úrovni ve výřezu a platném dynamickém signálu by hlavní vzestup 6° před HÚ znamenal už vysokou úroveň na rysce. To nesedí na první odečet asi 0,7 V. Hrana přímo v nule je mezní případ. Hrana 1° i 5° po HÚ dovolí nízký začátek a vysokou úroveň v [odhadnuté poloze fotek](../RE_2026-12-17/rysky_a_casovani_JMJM.md). Při δ = 0° by v šabloně 2/3 proběhly vzestupy po 177° a 183° od výchozí nuly. Fotografie kolem 210° jsou s vysokou úrovní slučitelné, ale při těchto předpokladech by zachycovaly polohu až za oběma přechody. Pokud by šlo o úplně první nepřehlédnutý vzestup po 210°, normální vzor s tím nesouhlasí. Chyba počáteční značky a chování při ručním otáčení zůstávají neznámé.

## Ověření v sériovém programu

Skript `python -B -X utf8 04_Skripty/verify_g28_5v_phase_136m.py` používá zachované úseky vlastní 4326 a srovnání s OK4326, AC4329 a 5WP4352. Nad známým úsekem přehrává přijetí tří intervalů a následujícího jednoduchého výřezu. Pro zvláštní test šesti počátečních poloh doplňuje chybějící část otáčky předpokladem stejných půlotáček. Kombinace tří vzorů, čtyř obrazů, čtyř časových měřítek, šesti poloh a dvou polarit dávají 576 zkoušek. V modelované polaritě na P2.15 uspělo 288/288, při obrácení 0/288 do 18 hran. To neověřuje analogovou cestu od pinu čidla k procesoru. Stejné intervaly zůstávají při společném pootočení vůči HÚ. Ani [startovací povel na koncové hraně](../RE_2026-12-18/G28_start.md) tuto neznámou neodstraní.

Pro přesné určení by byl rozhodující společný záznam signálu G28 s nezávislou mechanickou HÚ známé dvojice na 136M, případně úplná geometrie a spínací charakteristika konkrétního dílu. Nový výsledek nemění kalibrace. `111BA` zůstává částečně podložená, inventář 172/184.
