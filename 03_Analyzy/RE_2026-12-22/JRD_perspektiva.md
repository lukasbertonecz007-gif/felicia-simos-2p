# Perspektiva řemenice · 0° nebo 6° před HÚ?

22. 12. 2026 · [Přepočet v Pythonu](../../04_Skripty/perspektiva_jrd_070.py) · [Číselný protokol](JRD_perspektiva.json) · [81 variant kamery](JRD_citlivost.csv) · [Původní měření 069 až 071](JRD_odecet_070_071.md)

**Poloha stopy na fotografii 070 vychází výrazně blíž variantě 6° než 0°. Okamžik přechodu G28 vůči HÚ na konkrétní Felicii zůstává neznámý.** Odhad předpokládá, že pravý krajní dílek je nula a tmavý zářez je platná značka řemenice. K identifikaci elektrické hrany by bylo navíc nutné spojit polohu kliky se signálem čidla ve stejném okamžiku.

## 1. Srovnání obou poloh v obraze

[Tmavá stopa na 070](http://89.173.96.22/dohc/Mino/img/1/70.jpg) je v originálu 2048 × 1536 blízko (1088, 807). [Referenční fotka stupnice](https://www.skodabook.ru/img/remain/0961.webp) má nulu na pravém konci. [Text příručky](https://www.skodabook.ru/en/remain/Felicia/power/petrol-1-3/privedenie-porshnya-pervogo-cilindra-v-polozhenie-verhney-mertvoy) rozlišuje zářez na vnitřním okraji řemenice a značku na krytu. U některých provedení bez rozdělovače může původní zářez chybět. [Dělení po 5° zprava doleva](https://skoda-virt.cz/cz/forum/motor-1/147263-predstih-motor-felicia-50kw-s-karburatorem/) pochází z příbuzné aplikace. Na 070 číslice spolehlivě čitelná není.

| Hypotéza pro řemenici při expozici 070 | Předpověď x při y = 807 | Rozdíl od x = 1088 |
|---|---:|---:|
| Zářez přesně u nuly | 1154,3 px | 66,3 px vpravo |
| Zářez 6° před nulou | 1092,3 px | 4,3 px vpravo |

Při hledání hodnoty bez vynucení 0° ani 6° má základní model 6,42° před nulou. Výsledek přiměřeně zaokrouhluji na **asi 6°**. Čísla za desetinnou čárkou jsou pro kontrolu výpočtu. Nejde o přesnost fyzického měření.

## 2. Geometrie, která vede k výsledku

Čtyři oblouky na řemenici jsem modeloval jako čtyři stejně velké souosé kružnice s pravidelnou axiální roztečí. Jde o aproximaci viditelných hran drážek. Ve čtyřech ručně vybraných pásmech se vyhledaly lokální přechody jasu. Prostorová osa, sklon kamery, poloha středu, vzdálenost a rozteč se odhadují současně robustním proložením. Do tohoto kroku nevstupuje poloha zářezu ani očekávaný výsledek.

Fotoaparát má podle EXIF ohnisko 5,6 mm a ekvivalent 37 mm. Pro základní model předpokládám čtvercové pixely, střed obrazu jako hlavní bod a přepočet podle úhlopříčky. Tím vychází `f = 37 × hypot(2048,1536) / hypot(36,24) = 2189,2 px`. Jde o odhad, chybí individuální kalibrace objektivu a vzdálenost zaostření.

V soustavě po odstranění rotace obrazu je osa hřídele (0, cos t, sin t). Pro bod v axiální vzdálenosti w na poloměru R používám souřadnice v násobcích poloměru drážek.

```text
X = T + R sin h
Y = B + w cos t + R sin t cos h
D = Z + w sin t − R cos t cos h
u = X / D
v = Y / D
```

Parametry T, B, Z určují posun v soustavě kamery. Každý bod má vlastní úhlovou polohu h. Pro zpětný výpočet nechám w volné, takže zářez nemusí ležet v rovině odlitku. S `k = u/(cos t − v sin t)` a `H = Z cos t − B sin t` pak platí

```text
sin h + k cos h = (k H − T) / R.
```

Používám viditelnou bližší část oblouků. V základním výpočtu má zářez poloměr drážky. Poměr poloměru stupnice k drážce vychází 0,991 po proložení pěti tmavých stran sousedních žeber za předpokladu jejich pravidelného úhlového dělení. Pro vlastní čtení nuly používám střed světlého hřebene x = 1155,27 při y = 750 z předchozího měření. Tento rozdíl mezi hranou stínu a hřebenem je důležitý.

**Kontroly proložení**

- 531 bodů, střední kvadratická odchylka v otočené obrazové soustavě 0,87 px. Při proložení každého druhého vzorku a vyhodnocení mezilehlých bodů 0,90 px. Jde o sousední body stejných oblouků. Tyto chyby nejsou úhlovou přesností.
- Model promítá krajní body přibližně do x = 672 a 1623. Kontury jsou částečně zakryté. Použití jen prostřední části oblouků x = 820–1450 sice sníží chybu na 0,79 px, ale predikuje rozsah −11 až 2320 a poloměr stupnice na dolní hranici povoleného intervalu. Takový výsledek 3,21° nepovažuji za dobrý popis celé fotografie. Širší výřez 780–1500 dává 5,54°. Všechny pokusy jsou uvedeny v JSON.
- Vynechání prvního nebo posledního oblouku při zachování celé šířky dává 6,54° a 6,55°. Při sledování odlišných jasových znaků v okolí drážek vychází 6,31 až 7,14°.
- Při stejných poloměrech stupnice a řemenice vychází 6,41°. Když místo světlého hřebene použiji stín téhož žebra, vychází 5,71°. **Pokud by byla nula o celý dílek vedle**, vyjde v základním modelu 1,64°. Vizuální shoda žeber sama nepotvrzuje značení výrobce.

**Citlivost, nikoli interval spolehlivosti.** V 81 variantách jsem měnil f mezi 1900, 2189 a 2500 px, hlavní bod o ±52 a ±38 px, koeficient radiální korekce normalizovaných souřadnic mezi −0,35, 0 a +0,35. Pro každou variantu jsem znovu proložil oblouky i stupnici. Výsledky 5,44 až 6,74° závisejí na zvoleném modelu. Po rozšíření o poloměr stupnice 0,85/1/1,15 a poloměr zářezu 0,95/1/1,05, krajní x a y obou odečtů, je obálka 4,05 až 8,88°. Jde o zvolené scénáře, nikoli tovární tolerance. Nezahrnují záměnu hřebene, nesprávnou značku, jiný motor ani pohyb mezi fotkami.

## 3. Kontrola na vlastních fotografiích

Na 8622 a 8636 jsem otočil souřadnice o 90° doleva. Kvůli chybějícím EXIF jsem použil šest zkušebních ohnisek v pixelech 800 až 2250. Vybral jsem stejnou posloupnost pěti tmavých stran žeber. Čtyři levá slouží k přenosu stupnice, pravé jsem z proložení přenosu vynechal. U těchto záběrů jsem sledoval místní maxima jasu v drážkách. Slouží pro rozteč, nemají společný absolutní axiální počátek s fotkou 070.

| Zdroj | Body na obloucích | Odhad polohy tmavé strany pravého žebra na 070 | Tmavá strana na 070 |
|---|---:|---:|---:|
| 8622 | 525 | 1148,5 až 1150,5 px | 1148 px |
| 8636 | 352 | 1150,8 až 1153,5 px | 1148 px |

Jednoduchý lineární přenos x podle stejných čtyř žeber dává 1149,2 a 1150,8 px. Tato kontrola podporuje přiřazení stejného krajního žebra, nikoli identitu obou motorů. Nesrovnávám stín s vrcholem, který vychází o několik pixelů vpravo.

- Na **8636** je modrý bod po otočení v (251, 694). Při hypotéze poloměru 0,85/0,91/0,97 vůči drážkám připouští matematický průsečík paprsku s válcem dvě řešení. V kladném směru od pravého stínu vychází přibližně 356° nebo 169–180°. Vyžadují jiné axiální polohy bodu. V JSON jsou uvedena obě řešení i odpovídající vzdálenosti v roztečích drážek. Nejde o dvě pozorované polohy. Záběr neprokazuje, že jde o tovární značku, ani že bod skutečně leží na uvažovaném povrchu. Na 8622 srovnatelnou modrou značku nemáme.
- Na **8633 až 8635** jsem ze stejných [dříve uložených bodů obvodu](../RE_2026-12-17/rysky_a_casovani_JMJM.md) proložil elipsu a otestoval obě kruhové roviny odpovídající perspektivnímu kuželu. Při čistě zkušebním předpokladu obou modrých stop v jedné rovině vycházejí rozsahy 204–208°, 214–218° a 211–219°. Pevná stopa je na jiném dílu. Zejména u 8633 má v modelu zdánlivý poloměr 1,10–1,15, u dalších dvou asi 1,00. Výsledky proto neslučuji do přesné polohy kliky. Tři fotky koncového stavu rovněž nezachycují okamžik prvního přechodu. 8626 bez barevného páru není doložený výchozí stav v HÚ.

## 4. Dvě vysvětlení téže dvojice fotografií

Pokud by při [071](http://89.173.96.22/dohc/Mino/img/1/71.jpg) došlo přesně k přechodu a od 070 se točilo v běžném směru, rozdíl mezi úhly na 070 a 071 je posun kliky. Pro základní odhad 6,42° tedy stačí následující příklady.

| Předpokládaná hrana | Potřebný posun od 070 do 071 |
|---|---:|
| 6° před HÚ | 0,42° |
| v HÚ | 6,42° |

Ani jednu velikost posunu nelze vyloučit z časové mezery 35 sekund. Navíc při 071 není v otvoru G28 a viditelná hrana leží v průmětu zhruba 8 px vlevo od středu ústí. Bez vazby na polohu čidla nelze spočítat, kdy opravdu přepne. Na [děleném výřezu](../RE_2026-12-19/G28_5V_HU.md) jsou dokonce dvě vzestupné hrany vzdálené zhruba 6° od sebe. Jejich rozdíl není poloha vůči HÚ.

**Rozhodující podklad** by byl společný záznam G28, identifikace konkrétní hrany a nezávislá mechanická značka HÚ na téže otáčce. Žádnou konstantu pro předstih 111BA z této analýzy nepřebírám. Bez změny BINu a inventáře.

## Reprodukce

Z kořene projektu `python -B -X utf8 04_Skripty/perspektiva_jrd_070.py --check` s knihovnami NumPy, OpenCV, Pillow a SciPy. Zde použito Python 3.13, NumPy 2.4.4, OpenCV 4.13.0, Pillow 12.2.0 a SciPy 1.17.1. SciPy je v dočasné složce `jrd070_scimath` pod systémovým adresářem dočasných souborů, kterou lze připojit přes PYTHONPATH. Úplná kontrola očekává lokální originály a původní přílohy ve stejném uspořádání. Porovnává číselné výstupy po zaokrouhlení na šest desetinných míst, u jiných verzí výpočtových knihoven se mohou poslední místa lišit. Lokální přehled `02_Stazene_podklady/JRD_Rapid_136_MPI_2008/perspektiva_070.html` načítá původní fotografie a je mimo Git.
