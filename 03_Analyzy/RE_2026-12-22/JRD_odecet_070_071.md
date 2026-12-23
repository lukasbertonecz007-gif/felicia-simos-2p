# G28 · která ryska na snímku 070 odpovídá nule?

[Navazující prostorový výpočet a porovnání s vlastními snímky](JRD_perspektiva.md) zpřesňuje polohu řemenice na 070. Skutečná hrana G28 zůstává otevřená.

22. 12. 2026 · [Snímky 69 až 71 v kontextu alba](JRD_album_136.md) · [Přepočet v Pythonu](../../04_Skripty/overit_070_071.py) · [Výsledky včetně citlivosti](JRD_odecet_070_071.json)

**Nule na pevné stupnici nejlépe odpovídá krajní pravý výrazný dílek před hladkou plochou odlitku.** Tmavá stopa na pohyblivém vnitřním okraji řemenice se s ním v projekci nekryje. Na snímku 071 je v otvoru rozhraní kovových ploch, ale současnou HÚ ani okamžik přepnutí G28 z dvojice doložit nelze.

## Jak odlišit obě značky

1. Na [dobovém snímku stupnice Felicie 1.3](https://www.skodabook.ru/img/remain/0961.webp) je na pravém konci delší dílek s číslicí 0. Směrem doleva následují krátké a dlouhé dílky. [Doprovodný text, odstavec 6](https://www.skodabook.ru/en/remain/Felicia/power/petrol-1-3/privedenie-porshnya-pervogo-cilindra-v-polozhenie-verhney-mertvoy) rozlišuje stupnici na krytu řetězu a zářez na vnitřním okraji řemenice. U provedení bez rozdělovače může původní zářez chybět.
2. U příbuzné karburátorové verze je [výslovný popis dělení 0, 5 a 10° zprava doleva](https://skoda-virt.cz/cz/forum/motor-1/147263-predstih-motor-felicia-50kw-s-karburatorem/). Slouží jako kontrola směru. Nepřebírám z něj údaj o požadovaném zapalování. Na samotné 070 nejsou čísla bezpečně čitelná a není doloženo katalogové číslo krytu.
3. [Tovární dílenská příručka Škoda, Motor 1,3 l](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=59), v místním PDF str. 23–24, 33 a 58–59, popisuje při HÚ prvního válce u 135M/136M krytí rysky s nulou a střih ventilů čtvrtého válce. Detail rozdělení S13-0001 patří jiné verzi s rozdělovačem. S13-0067 ukazuje orientaci segmentu při montáži, bez číselné polohy spínání. [Místní PDF, str. 59](../../02_Stazene_podklady/Skoda_Felicia_1_3L_Workshop_Manual_500.5202.pdf#page=59)

## Měření na [070](http://89.173.96.22/dohc/Mino/img/1/70.jpg)

Souřadnice x rostou doprava, y dolů. Počátek je vlevo nahoře v originálu 2048 × 1536. Jde o nezrcadlené souřadnice uloženého snímku, EXIF orientace 1. Není zaručeno, že s fotkami nikdo nemanipuloval před zveřejněním.

| Prvek | Souřadnice v pixelech | Význam |
|---|---|---|
| Pravý krajní dílek | x ≈ 1 155 při y = 750 | nejlepší kandidát na 0° |
| První soused vlevo | x ≈ 1 106 | podmíněně 5° |
| Druhý soused vlevo | x ≈ 1 057 | podmíněně 10° |
| Tmavý trojúhelník na řemenici | x ≈ 1 088, y ≈ 807 | možný zářez, nedoloženo jako tovární značka HÚ |

Ve třech ručně zvolených pásmech jsem sledoval světlé hřebeny žeber. Přímky se odhadují mediánem párových sklonů. Pro 27 kombinací vyhlazení, výšky průměrování a počátečního řádku vychází pravý hřeben na řádku 750 v x = 1 155 až 1 157. Na řemenici jsem v pásmu x = 990 až 1 199 sledoval tmavou stopu proti oběma stranám. V 72 variantách vychází x = 1 086 až 1 090. Číselné rozsahy popisují změny metody odečtu, ne celkovou chybu měření.

Přímé porovnání souřadnic vychází asi 67 px nalevo od krajního žebra, tedy 1,37 místního rozestupu. Při prodloužení přímek z hřebenů až na řádek 807 se stále dostáváme mezi první a druhý sousední dílek vlevo. Při obou metodách a variantách odečtu vychází 1,31 až 1,65 dílku od pravého kraje. **Tento rozdíl není úhel kliky.** Prodloužení přímky není geometrická oprava paralaxy. Chybí kalibrace kamery, prostorový odstup a potvrzení značky. Ani případná podobnost s dřívější hypotézou 6° není nezávislým potvrzením.

## Měření na [071](http://89.173.96.22/dohc/Mino/img/1/71.jpg)

V okolí ústí otvoru jsem ve 120 směrech hledal přechod do světlejší plochy a po vyřazení odlehlých bodů proložil elipsu. Z jejího středu neodvozuji skutečné místo aktivní části snímače. Polohu viditelné hrany měřím nezávisle z jasového přechodu v řádcích 814 až 883.

- Základní elipsa má střed x = 1 068,1 a y = 813,9 a vodorovnou tětivu středem 177,7 px. V této výšce je viditelná hrana u x = 1 059,9. To znamená asi 8,2 px vlevo, zhruba 4,6 % šířky.
- 108 variant odhadu elipsy krát 18 proložení hrany dává 1 944 kombinací. V obraze zůstává hrana asi 8–12 px nalevo od odhadnutého středu. Všechny varianty pracují s jedním snímkem. Nejsou to opakovaná fyzická měření.
- Pro kontrolu na [069](http://89.173.96.22/dohc/Mino/img/1/69.jpg) vychází jiné rozhraní v projekci asi 17 px vpravo. Orientace fotoaparátu vůči skříni je jiná a nemusí jít o totožnou hranu. Odečty nesčítám ani neprůměruji.

## Proč nelze uzavřít absolutní předstih

Snímky 070 a 071 vznikly podle EXIF v 15:31:43 a 15:32:18 dne 29. 3. 2008. Nevíme, zda se v těch 35 sekundách klikový hřídel pohnul. Chybí označení konkrétního motoru na obou záběrech a nezávislé potvrzení HÚ. Přední okraj otvoru a kovová hrana jsou v různých hloubkách. Čidlo je při fotografování otvoru venku. Směr přechodu, napětí a skutečný okamžik sepnutí se z fotografie nepoznají. K rozhodnutí by byl potřeba stejný úhlový záznam přechodu G28 a mechanicky ověřené HÚ. [Co již dokládá software](../RE_2026-12-17/G28_dvojice.md)

Ověření pomocí `python -B -X utf8 04_Skripty/overit_070_071.py --check` s lokálními originály. Prohlížeč detailů s přepínatelnými značkami je ve složce `02_Stazene_podklady/JRD_Rapid_136_MPI_2008/G28_070_071.html` mimo Git. Beze změn fotek a jednotky. Inventář 172/184 zůstává beze změny.
