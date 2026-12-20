# Felicia 136M · průjezd otáčkami a reference zážehu

17. 12. 2026 · [Přehrát průjezd](../../docs/prujezd-4326.html) · [Všechna data CSV](prujezd.csv) · [Vstupy a otisky obrazů](prujezd_kontrola.json)

## Co je v grafu

Při 92 kPa činí největší relativní rozdíl V3 proti sérii **+6,67 % při 5 216 ot/min**. Nejdelší samotný povel V3 vychází dřív, při **4 448 ot/min**. Jde o výpočet délky vstřikovacího povelu s napěťovou korekcí v jednotkách časovače T1. Z těchto procent nelze odvodit výkon, hmotnost dodaného paliva ani složení směsi.

| MAP | V3 vůči sérii při 4 000 ot/min | Největší rozdíl V3 v průjezdu | První výskyt maxima rozdílu | Nejdelší povel V3 |
|---:|---:|---:|---:|---:|
| 86 kPa | +1,97 % | +2,68 % | 5 316 ot/min | 2 006 T1 |
| 92 kPa | +4,92 % | +6,67 % | 5 216 ot/min | 2 265 T1 |
| 98 kPa | +4,94 % | +7,50 % | 5 248 ot/min | 2 416 T1 |

Každý průjezd zahrnuje 1 126 vzorků včetně mezí 1 500 a 6 000 ot/min. Maximum se vztahuje pouze ke vzorkům v daném scénáři. Výchozí graf porovnává OK4326 se třemi již existujícími verzemi pro 4326. V souboru CSV je `serie_pulse` výsledek série, `V3_pulse` výsledek V3 a obdobně pro ostatní obrazy. Graf ukazuje `100 × (povel verze − povel série) / povel série` nebo přímo povel v T1.

- **86 kPa** leží na sousedním nezměněném uzlu základní mapy. Při daných otáčkách se celé průběhy V2 a V3 překrývají.
- **92 kPa** ukazuje vliv `10C50` i `11EAC`. Krátké skoky při 3 052 až 3 704 ot/min souvisejí s celočíselnou teplotní korekcí E291. Například při 3 488 ot/min přejde V3 na 116, zatímco série zůstane na 115 až do přechodu na 116 při 3 552 ot/min. Vyšší základ V3 posouvá předchozí E0F0, ze kterého se přes E1EE vybírá `114D4`. [Podrobný test závislosti na předchozím stavu](srovnani_4326.md)
- **98 kPa** je další uzel tabulky. Tlak v sání se při tomto testu zadává přímo. Pro všechny tři průjezdy je E25A nastavené zvlášť na 184. Průjezdy neříkají, jaký tlak při těchto otáčkách auto opravdu dosahuje.
- **Volitelné reference** jsou 50.TUN označený jako 5WP4352 a 5WP4329. U 4329 při vypnutém požadavku klimatizace vychází stejný povel jako u série ve všech 3 378 bodech. Shoda těchto výstupů nedokládá shodu všech kalibrací. U 50.TUN zůstávají odlišnosti dalších větví včetně případné reakce na klepání mimo rozsah zkoušky.

## Jak vznikl průjezd

Použitý [model](../RE_2026-12-16/virtualni_ecu/rozbor.md) provádí vybrané části programu C167 a zbytek popsané cesty dopočítává. Horní polovina včetně kalibrací z vlastního čtení 4326 je shodná s OK4326. Pro chybějící úseky FF ve spodním kódu používáme v souvislém průchodu úplný OK4326. Zkušební V1 až V3 se načetly samostatně z uložených obrazů. Ověřené rozdíly proti OK4326 jsou omezené na `10C50`, `11EAC` a kontrolní součet.

1. Pro každou z 18 kombinací obrazu a tlaku vznikne samostatný stav. Před grafem proběhne deset výpočtů při 1 500 ot/min. Při prvním kroku po kvalifikaci plné zátěže je obsloužen časovač. Dále je příznak aktivní. Klapka je 80°, voda 80,25 °C, sání 30 °C a napětí 13,8 V. Zvolený režim je 3, E144 = 4 096 a E13E = E0F2 = E10C = 0.
2. Následuje jeden výpočet na bod od 1 500 ot/min s přírůstkem 4 ot/min. Předchozí stav dávky a náběhu přídavku se zachová. Proto se výsledky mohou lišit od [samostatně inicializovaných bodů](srovnani_4326.md). Posuvník přehrává už spočítaný průběh směrem nahoru. Posun doleva nepočítá brzdění motorem.
3. V každém kroku se ověřuje výběr plné zátěže, nulový přechodový člen E100, tabulkový základ, zpětná vazba přes `114D4`, přídavek, přepočet dávky a výstup. Celkem jde o 20 268 zobrazených vzorků a 180 úvodních výpočtů. Maximum grafu nepředstavuje doporučenou hodnotu. Pevná klapka a tlak, bez živé regulace lambda, bez měření klepání a bez modelování zásahů omezovače, průtoku filtru, rychlosti nebo času zrychlení. Přehrání trvá 15 sekund pouze pro zobrazení.

## Předstih a poloha horní úvrati

[Navazující test CC15 a CC25 po synchronizaci](hrany_a_horni_uvrat_136M.md) přidává porovnání prahů a 256 povelů. Výsledek podporuje 48° pro šířku úseku. Absolutní reference HÚ potřebuje samostatný důkaz.

**Zážeh se v modelovaném průjezdu mezi sérií, V1, V2 a V3 neliší.** Ve všech 3 378 čtveřicích vzorků jsou shodné E2C4, E2C5 a povel prvního slotu při zadaném E2E9 = 128. Toto srovnání neodhaduje, zda bude ve skutečnosti aktivní korekce klepání. Pomocné intervaly časovače v simulátoru se k výpočtu absolutních stupňů nepoužívají.

Nová stopa k mechanické nule je článek [Regulace předstihu na Škoda Techweb](https://www.skoda-techweb.cz/clanek.php?id=391), který výslovně u Felicie MPI popisuje dvojici hran přibližně jako 60° a 6° před HÚ. Znaky jednotek se v dostupném textu zobrazují poškozeně. Rozdíl 54° je proto zkoušená hypotéza. Chybí výkres s kótou, konkrétní kód motoru a vazba elektrické polarity na obsluhu v programu. [Popis systému Simos 2P](https://www.skoda-techweb.cz/clanek.php?id=335) potvrzuje odlišné provedení proti BMM. [Dílenská příručka motoru 1,3 l, str. 13-18](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=34) dokládá orientaci segmentu pro 135M a 136M u olejové vany. Úhel konkrétní zachycené hrany v obrázku S13-0067 chybí.

### Co dovolí kód

Přímo ve vlastním obrazu 4326 jsou zachované rozsahy `051A–0687`, `06D6–0C01` a `2CC0–2D19`. Ve všech třech srovnávacích obrazech mají totožné bajty. [Nový test](../../04_Skripty/verify_reference_4326_2026_12_17.py) přehrává první úsek po předchozích vstupních podmínkách s nulovým FD6E. Nezahrnuje reset, předchozí kontrolu vstupního pinu ani následné udržení synchronizace. [Výsledky z ROM](reference_136M.json) · [Výpis instrukcí](../RE_2026-11-04/capture_state_probe/targeted_listing.tsv)

Označme tři intervaly od nejstaršího po poslední jako a, b a c v párech registrů R14/15, R12/13 a R10/11. Kontrola `051C–05D2` porovná poslední interval s celočíselnými podíly dvou předchozích. Z 2 910 syntetických trojic jich 505 prošlo. Výsledky rozhodnutí se ve všech případech shodují se samostatným výpočtem mezí. Jde o test větví na zvolené množině vstupů.

Po přijetí se v `05F0–0618` pro F7E8 i F7C8 uloží P = a + b + c. Pro počáteční odhady násobí `061C–0636` dolní slovo b + c číslem 45 a `0672–0684` totéž slovo číslem 33. Dostaneme D a odhad mezery F7CC/F7DC. Pokud se předpokládá D = půl otáčky a mezera je přesným doplňkem k D, vyjde šířka `180 × (45 − 33) / 45 = 48°`. To je důsledek inicializace při dvou uvedených předpokladech. P se přímo počítá z naměřených intervalů a program při tomto testu rovnost součtu s D nevynucuje.

| Syntetické a, b, c v T1 | D | Odhad mezery | P | 180 × P / D | FD6E.2 a FD6E.5 |
|---|---:|---:|---:|---:|---|
| 440, 24, 16 | 1 800 | 1 320 | 480 | 48° | oba nastaveny |
| 500, 24, 16 | 1 800 | 1 320 | 540 | 54° | oba nastaveny |

Ve druhém příkladu se P a odhad mezery nesečtou přesně na D. Firmware přesto tento lokální test přijme. **Šířka mezi hranami a poloha hrany před HÚ jsou dvě odlišné veličiny.** I kdybychom šířku znali přesně, pootočení celého vzoru vůči HÚ zachová všechny tři rozdíly. Číslo 48° odvozené výše nepřebírá údaj motoru AHT a nepřiděluje polohu HÚ Felicii.

Při 4 000 ot/min, 92 kPa a povelu 173 vrací samostatný test větve D s D = 1 875 hodnotu 304 T1. Za předpokladu rovnoměrného otáčení a D odpovídajícího 180° je to **29,184° po časové referenci dané větve** před dalšími omezeními. K absolutnímu předstihu chybí úhel této konkrétní hrany vůči mechanické HÚ, potvrzení volby větve a skutečná hrana jiskry pro stejnou dvojici válců. To by rozlišil synchronní záznam G28, fyzické značky HÚ a jiskry na 136M. [Podklady a formát pro vyhodnocení záznamu](../RE_2026-12-03/absolutni_predstih.md)

`111BA` zůstává částečně doložená. [Inventář](../RE_2026-12-03/prehled_inventury.md) se nemění, doložená je softwarová funkce 172 ze 184 identifikovaných adres.

## Reprodukce z kořene projektu

```powershell
python -B -X utf8 04_Skripty/sweep_4326.py
python -B -X utf8 04_Skripty/build_sweep_4326.py
python -B -X utf8 04_Skripty/verify_reference_4326_2026_12_17.py
```
