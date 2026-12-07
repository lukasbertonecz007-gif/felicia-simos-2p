# Audit kandidátů zapalování a regulace klepání

Novější [audit cesty předstihu k výstupům CC4/CC5](../RE_2026-12-04/audit_zazeh_od_mapy_k_compare.md) doplňuje přesný výběr, ořez povelu, dvě rodiny relativního časování a šest uzavřených kalibračních funkcí. Počty níže patří původnímu průchodu.

3. 12. 2026. Cílená inventura 20 kandidátních lookup pohledů na základní zážeh/klepání. Deset je v katalogu 67 a deset dalších přímých C532/C54A views používá sdílené nebo dříve nevyjmenované oblasti. Prověřen byl vlastní 5WP4326, úplný OK4326 a A/C 5WP4329. Část code consumers má ve vlastním obrazu FF mezery.

## Stav inventáře podle jednotek

| Kritérium | Počet | Význam |
|---|---:|---|
| Kandidátní lookup pohledy na zážeh a klepání | 20 | Deset katalogových tabulek, osm dalších sdíleně indexovaných C54A matic a dva přímo indexované C532 vektory. Jde o scope současného auditu, nikoli úplný seznam všech kalibrací. |
| Katalogové raw tvary, hodnoty a osy ověřeny ve třech obrazech | 10/10 | Počet buněk, encoding a osy jsou přímo doložené bajty a zpětným čtením. Deset dodatečných lookup views má callsite, indexer a délku podle osy v samostatném auditu. |
| Vnitřní matematika uzavřena do známé jednotky/efektu | 4/20 | 11D88, 11D98, 11E8C jsou T1 counts. 113BA je přesně nulová signed korekce. |
| Absolutní převod na stupně před horní úvratí | 0/20 | Kód určuje relativní compare časy od zachycené reference. Neudává mechanický nulový bod vůči HÚ. |

Čtyři výstupy s uzavřenou interní matematikou neznamenají čtyři fyzicky ověřené spark maps. Pro tři T1 tabulky zůstává neprokázané, která polarita výstupního pulzu zapíná primární proud a která událost vytváří jiskru. U 113BA je ověřen neutrální účinek, nikoli jeho mechanický význam. Ostatních šestnáct pohledů mají doložený vnitřní caller/účinek a neuzavřenou fyzikální škálu.

## Seznam tabulek

| Offset, rozměr a encoding | Osa | Volající a vnitřní použití | Stav jednotek a korekcí |
|---|---|---|---|
| 111BA, 16×16 u8 | E002 RPM, uzly 448–5856. E258 tlak, 14–104 kPa. Osové deskriptory 10AF6 a 1081D. | V úplných OK4326/AC4329 volá větev 004110 C264, C354 a bilineární C3DE. Výsledek se omezí do bajtu E2C4. Podmíněný event 11 vede přes callback 15160 do lookupu, event 12 vede do 8390 a E2C4→E1E4→E1E8. | Rozměr, osy, interpolace, podmíněný dispatch a další operace s E2C4 jsou doložené. Vlastní obraz má FF na 04110. Fyzickou jednotku E2C4/E1E8 ani návaznost na hranu cívky nelze určit. Kandidát nelze nazvat mapou stupňů BTDC. |
| 113BA, 8×u8 | E24E RPM/32 raw uzly 0,3,6,16,27,94,125,250. Lower-bin helper C4BA a přímý C532. | Volání začíná na 008C80. Všech osm buněk je 128. Následující přičtení 128 vytvoří byte nula, sign extension vrátí nulu a BF26 propustí kterýkoli base byte beze změny. | Neutrální lokální transformace je přesná identita, 65 536 párů base×RPM ověřených. Jednotka okolního base a fyzický účel nejsou určeny. |
| 11D88, 8×u16 LE | E252 napětí, uzly raw 49,63,77,92,107,122,138,153, tedy 4.9–15.3 V. Osa 105EC. | C3C4 vrací T1 počty do F758. Při E24E<41 a E253<77 se použije alternativní 11D98, jinak 11D88. F758 = sat_u16(interpolovaný výsledek + 16×s8(F696)). | Jednotka výstupu je T1 count. F696 default 0. Pozdější korekce, F76A/F770, R8/R9, clipping, zotavení po zmeškaném termínu a opakování mění realizované compare pulzy. Při 13.8 V raw 750. |
| 11D98, 8×u16 LE | Stejná napěťová osa. | Stejný helper a výstup F758, vybraný při E24E<41 a E253<77, tedy 1312 RPM a 9.75 °C na známých diagnostických škálách. | T1 count. Při 13.8 V raw 825. Fyzický význam pulzu a zapalovací hrany chybí. |
| 11E8C, 8×u16 LE | Stejná napěťová osa. Data [944,944,496,384,304,192,144,128]. | U podmínek E24E<41 a E253<91 se nastaví FD4E.1. F764 se bez škálování přičte k CC5 na 362C a CC4 na 377C. F762=35 se přičítá ve stavových větvích 3696/37E6. Další state guards platí. | Jednotka T1 count. Při 13.8 V F764=144. Fyzická podoba opakovaného pulzu není potvrzena. |
| 10DC1, 16×u8 | E2E1, diskrétní index na 16 binů E24E uložených v ose 106A2. | Ve větvi 00A40A–00A412 C532 načte E2DF. Další větev převede raw na záporný posun 256×raw a přes BF46 omezí součet s E1F8. Výběr je podmíněn stavovými bity a předchozí E2E2 threshold. | Vnitřní signed word efekt je známý. TUN mění pět buněk 10→4. E1F8 nemá doloženou úhlovou jednotku. |
| 10DD1, 16×u8 | Stejná osa E2E1. | 00A416–00A41E vybere E2E0. V jiné větvi se E2E0 obdobně převádí na záporný word posun 256×raw do E1F8. | Vnitřní účinek je doložen. TUN mění poslední čtyři hodnoty 11/12/12/13 na 8/8/8/8. Nejde o potvrzené stupně klepání. |
| 11950, 16×4 u8 | Řádky E2E1 RPM, 16 bodů. Sloupce E2E2/E258 raw 112,136,160,184 = 56–92 kPa. | Podle F680=0/2 volá A454/A46C C54A. Výstup R9 násobí vnitřní correction state; později výsledek posune, omezuje a uloží do E2F0. Row-major index = F670×F66F+F66E. | Axiální a variantní výběr jsou známé. TUN mění dva nejvyšší řádky. Factor je dílčí interní korekce, ne přímo úhel. Další gates a saturace jsou aktivní. |
| 11990, 16×4 u8 | Stejné osy. | F680=1/3 volá A460/A478, pak C54A a tutéž aritmetickou větev. | Stejné meze jednotky. TUN mění poslední dva řádky. |
| 11DA8, 16×u16 LE | E2E1/E24E, 16 diskrétních RPM binů přes osu 106EB. | Větev A73C–A75C připraví E2E1/E2E2 indexy a načte C53E word do lokálního kandidáta. V AA64–AA94 se E1F8 candidate porovnává s limity a aktualizuje. Na A8B2–A918 rozdíl mezi kandidátem a E1F8 rozhoduje, zda se upraví po omezeném kroku. | Word je mezní velikost kroku v interním stavu. TUN mění indexy 10–15 z [60,60,60,60,60,50] na [56,70,78,105,137,137]. Podmínky zahrnují CAPREL, SP, variantní adresní výběr a per-cylinder guards. Stupně nejsou odvozené. |

## Deset lookup views mimo deset výše uvedených

Osm C54A matic (každá 16×4 u8) používá sdílené osy E2E1/E2E2: 106EB pro RPM biny a 1090A pro čtyři absolutní tlakové uzly. C54A indexuje jako F670×F66F+F66E. První čtyři maticové páry ukládají související stavové meze F803–F80A podle selectoru F67E; další čtyři ukládají obdobné meze F817–F81E. Cesty později porovnávají, zvyšují a normalizují hodnoty, ale přesné fyzikální jednotky těchto limitů se z buněk odvodit nedají. Cílené callsite a shared-axis evidence jsou v [audit_osy_sdilene.md](audit_osy_sdilene.md).

| Offset | Rozměr/encoding a přímé použití | Vstup, stav a neuzavřená škála |
|---|---|---|
| 10E54 | 16×u8 lookup view, čteno C532 na A684. Obsah je 9 v indexech 0–9 a 13 v indexech 10–15. | F66F podle E2E1/E24E. Byte se porovná s absolutní hodnotou E24F a nastaví/smaže ADDRSEL3.8. Je to RPM-indexovaný práh interního stavu. K fyzikálnímu vstupu E24F nebo výsledné funkci bitu chybí vazba. |
| 12590 | 16×u8 lookup view, čteno C532 na A82A. | F66F podle stejné osy E2E1. MOVBS převede výsledek na signed byte, BF26 ho přičte k R8. Pak následuje R8×R9 škálování, další omezení a E2F0. Engineering jednotka E2F0 není známá. |

Mapování 10E54 čte přes hlavičky count-prefixed oblastí na 10E54/10E5E. Přesto C532 přímo indexuje bázi 10E54 + F66F. Jde o doložený výklad konkrétního volání; stejné fyzické bajty mají i sousední deskriptory jiné lookup views.

### Poznámky k table-level počtům

- 111BA a 113BA jsou dvě tabulky s kandidátním vlivem na fázi. Ani jedna nemá uzavřenou fyzikální jednotku.
- 11D88, 11D98 a 11E8C jsou tři osové mapy s T1 výstupem. Jejich compare path je doložená v úplné referenci. Kompletní compare větev některých stavů je ve vlastním obrazu přerušena FF oblastmi.
- 10DC1, 10DD1, 11950, 11990 a 11DA8 jsou pět knock-adaptation lookupů z katalogu. Dalších osm C54A matic a dva C532 vektory jsou zapsané výše a v shared-axis auditu. Jejich vnitřní effects jsou doloženy; engineering scale E1F8/E2F0 a přímý fyzický vliv na jiskru doložen není.

## Klepací korekce není základní předstih

Manuál skupin 015/016 označuje čtyři pole jako snížení předstihu při klepání ve stupních klikové hřídele. Firmware přenáší E2E9–E2EC přímo přes F6A2–F6A5 do diagnostických slotů. To potvrzuje, že RAM proměnné patří ke stavovým korekcím klepání. Manuálová stránka neuvádí transformaci těchto raw bytů na zobrazené desetiny stupně a počáteční neutrální hodnota je 0x80. Nelze proto odvodit offset či byte-to-degree slope jen z popisku.

V pomocné update větvi A98A–AA94 se E2E9[j] ukládá z horního bajtu R7. Kandidát E1F8[j] pak přidá signed byte correction (0x80−E2DE)×256 a saturuje nahoře na 0x8000. V dalších mezích zůstává 16bitový stav E1F8. Per-slot E2E9–EC jsou tedy vystředěné na 0x80 a používají se v korekcích; slovo E1F8 obsahuje více mezikroků a jeho spodní osmibitová část se může ztratit při byte store. Diagnostické pole není přímý raw záznam celé E1F8.

Jiná cesta E2C5 dělá sat_u8(high(E1E8) + s8(E2C3−0x80)). Teprve ACF6–AD9A kombinuje tento globálnější základ s každým s8(E2E9[j]−0x80) a dalším stack correction bytem, saturuje a ukládá complement do F872–F875/F6A6–F6A9. Proto E2C5, per-slot retard byte a E1F8 nejsou zaměnitelné jednotky.

## Absolutní nula HÚ ze statického kódu

CC15 zachytává obě hrany proti T1. Capture state machine aktualizuje F7F4/F7F8 a přes tyto značky počítá D. Dvě porovnávané intervalové konfigurace přeskočí rozdílný počet capture stavů. CC25 nastavuje F77E z časové značky F7C4; CC5/CC4 počítají compare z F77E + F76C/F76E nebo F772/F774. Program porovnává relativní timer časy.

Metamorfní argument. Přičtení stejného časového počátku K ke všem capture timestamps a současnému T1 nezmění jejich rozdíly D ani compareTarget−T1. Tím jsou interní vstupy pozorované tímto kódem totožné. Mechanická HÚ ovšem ke capture originu nemá v obrazu uložený číselný offset. Posunutí snímací hrany vůči klice by změnilo BTDC při stejných intervalech. Proto statický firmware samotný nemůže identifikovat tuto nulu.

Tovární dílenský manuál pro 135M/136M říká, jak otočit asymetrický výřez setrvačníku k olejové vaně při mechanickém nastavení 1. válce do HÚ. Obrázek nezakótuje úhel mezi snímačem a konkrétní hranou. Nezjišťuje počet sensed edges ani přesnou polaritu použitou pro spark event. Údaj o 60°/6° u Mono-Motronicu se týká jiné verze.

| Otázka absolutního časování | Status |
|---|---|
| Která capture značka je časová reference pro compare | CC25 kopíruje F7C4 do F77E. Doloženo v úplné raw instrukční větvi. |
| Kam zapalovací páry vedou z ECU | T28/71→T4t/2→válce 1/4; T28/78→T4t/3→2/3 podle továrního schématu. |
| P2.4/P2.5 a konkrétní T28 vodiče | Přímé schéma mezi těmito body ani PCB continuity v souborech doložena není. |
| Hrana Hall CKP vůči mechanické HÚ v přesných stupních | Nedoloženo. |
| 111BA/retard bytes → absolutní stupně BTDC | Nedoloženo. |
| Hlavní compare output event → spark discharge edge | Vyžaduje rozlišení primárního proudu a Hall reference v záznamu. |

## Evidence a soubory

- [Katalog 67 tabulek](../RE_2026-11-04/combined_lookup_objects.json) potvrzuje rozměry, hodnoty, osy a hashe v obrazech. Shared-axis evidence přidává 10 C532/C54A views mimo katalogové starts.
- [Mapa 111BA, volající eventy a mez v interpretaci](../RE_2026-10-23/offline_next/map_111ba_consumers.md).
- [Neutrální 113BA](../RE_2026-11-04/discrete_phase_trim.md) a [reprodukční výpočet](../../04_Skripty/verify_discrete_phase_trim_2026_11_04.py).
- [T1 pulse mapy a compare podmínky](../RE_2026-11-05/phase_pulse_domain.md).
- [Knock maps v 50.TUN](../RE_2026-11-05/50TUN_rozbor.md), [osy a consumers](../RE_2026-11-05/tun_knock_paths.json).
- [Retard diagnostics](../RE_2026-11-04/diagnostic_retard_chain.md) a [fázový aritmetický audit](../RE_2026-11-04/phase_slope_audit.md).
- [Kvalitativní flywheel orientace 135M/136M](../RE_2026-11-04/primary_flywheel_geometry_135M_136M.md).
- [Raw checksum a rom identity probe](spark_reference_rom_check.json), reproduced by [verify_spark_reference_2026_12_03.py](../../04_Skripty/verify_spark_reference_2026_12_03.py).

## Kritéria a meze inventáře

Tabulku jsem započetl jako plně ověřenou v tomto subsystému, jen když jsou potvrzeny všechny buňky, rozměry, vstupní osy a jejich engineering scale, volající a variantní větev, encoding/interpolation a konkrétní operace až na výstupní jednotku nebo přesný neutral effect. Tento přísný počet dává **4 plně uzavřené vnitřní lookup funkce z 10 kandidátů**. To zahrnuje tři timerové mapy a 113BA neutrální identity. Přesná funkce T1 termu v elektrické fázi je internal-fully-decoded; fyzické přiřazení k dwell/spark je samostatný nedoložený krok.

Při užším kritériu „plně ověřená absolutní mapa předstihu pro motor“ je výsledek **0 z 10**. I tři tabulky v T1 doméně časují compare eventy, ale nepřevádějí samy o sobě hodnotu na °BTDC. Dalších šest mapových funkcí má kódově přesné vnitřní účinky a raw osy, ale neznámou fyzikální škálu. Hodnota 10 kandidátů vychází z časování/capture a retard call-sites a není tvrzením o úplnosti celého firmware.
