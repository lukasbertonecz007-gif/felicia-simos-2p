# Krátkodobá reakce zážehu na pohyb škrticí klapky

4. 12. 2026. **139 ze 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové funkce.** Přibylo 13 tabulek. Tento průchod sleduje detekci pohybu škrticí klapky, přechodný zážeh, návrat povelu a bezprostřední změnu filtru regulace klepání. [Inventura](../RE_2026-12-03/prehled_inventury.md) · [Osy, buňky a kódové kotvy ve čtyřech obrazech](prechod_klapky_raw.json)

## Co přesně detekuje pohyb klapky

Událost `1A` má na `186CE` ukazatel na `C840`. Rutina posouvá historii před pořízením nového E275 a nastavuje FD22.4. V události `11` tato značka dovolí volat `151B8→CAB8`, potom ji `151DE` smaže. `CAB8` na `CB68` porovnává čerstvý E275 a E279, tedy vzorek klapky před čtyřmi aktualizacemi. Obě jsou ve škále 0,5° na krok. Pro kladný pohyb používá navíc E27E, odvozenou rychlou metriku z posledních čtyř **kladných** rozdílů sousedních vzorků. E27E používá krok 0,5° v tomto váženém signálu.

Na `C950–C9EE` se zvyšující rozdíl `d0=max(E275−E276,0)` ukládá do E27A. Volající posouvá historii do E27B–E27D. Kód vybere jednu ze tří větví:

1. Pokud `L=min(255,d0+d1+d2+d3)` je větší než 1 a současně alespoň `S=min(255,2×(d0+d1))`, E27E dostane L.
2. Jinak při `d0>1` a `d1>1` dostane `min(255,4×d0)`.
3. V ostatních případech se E27E vynuluje.

Například kombinace posledních rozdílů `[4,2,0,0]` dává E27E=16. Hraniční rovnost L=S patří do první větve. Tato podmínka se používá nad vzorky programu. Převod na °/s by potřeboval skutečný čas mezi vzorky.

Při klesající klapce nastaví `CB72` FD32.7 a uloží E27F jako E279−E275. Při rozdílu větším než 4 raw, tedy nad 2° v tomto čtyřvzorkovém porovnání, nastaví i FD32.8. Když E275≥E279, znamená E27F opačný rozdíl. Tato druhá větev drží FD32.7 nastavený, dokud E27F nedosáhne ROM[`100BA`]=255. **FD32.7 se proto může použít také při otevřené nebo téměř stálé klapce.**

**Oprava 16. 12. 2026.** Při FD34.0=1 jde skok z `CAC2` na `CB60`, který zruší stav plné zátěže. Po `CB66` následuje přímo `CB68`. Porovnání polohy se tedy může provést i při zavřené klapce. [Nová kontrola větve a prahů 10FA8](../RE_2026-12-16/prirucky_a_rychlost.md)

## Rychlé a menší otevření mění fázový povel různě

**10D1C** je 4×u8 s diskrétní osou E24E `10647` v uzlech 704, 1216, 2208 a 4224 ot/min. Výsledek 5/7/13/21 se na `CBAA` porovnává s E27E. Při dosažení prahu včetně rovnosti kód nastaví FD32.6. Při nižší hodnotě E27E, ale vyšší než ROM[`101DF`]=3, nastaví na `CBBE` FD32.4. Tato druhá větev zachytí slabší kladný pohyb až do prvního prahu. Vstupy klapky a otáček obou prahových cest jsou doložené přímo ve vlastním obrazu.

### Rychlé otevření

Při dosažení běžné mapové cesty `84A8` a stavu částečného zatížení FD12.3 se `855E–859C` může aktivovat, když FD42.1=0, FD32.6=1, F6F0=0 a E253>117. Teplotní hranice 39,75 °C se testuje přísně. Kód nastaví FD42.1, načte **1194C** do E2D8 a založí F6F0 z ROM[`103B6`]=15. F6F0 je index 9 ve společné bance od F6DE. `17848–17880` čítač sníží jednou za 2500 počtů T8. Při nominálním T8=4 µs je 15 kroků **150 ms**. Na nule vede far pointer `185E8` na `8326` (samotný návrat). `860A–8636` vyhodnotí doběh až v příslušném průchodu zážehem. Pak smaže FD42.1, nastaví FD42.3, neutralizuje E2D9/E2D1 a nahraje F6F0=30. Těchto **300 ms** představuje blokaci dalšího startu rychlé větve po zpracovaném doběhu. Do F6F0 mohou zapisovat také jiné přechody, například `7696`. [Prokázaná základna T8 a plánovač](../RE_2026-11-04/software_timers.md)

Ve výpočtu `85A4–864E` se třikrát volá helper `8328`. Pro byte x a váhu w vrací přesně `K(x,w)=128+floor((x−128)×w/256)`. Pro záporný rozdíl se zaokrouhluje dolů, protože rutina přičte bias k dolnímu slovu součinu a vezme horní byte. Efekt vážení se uplatní až při potvrzeném nenulovém F6F0. Před ořezem zážehu je příspěvek `E2D9−128`. Tato větev zapisuje `R6=R7+E2D9−128`, kde R7 drží společnou složku z `84B2`. [Infineon ISA, instrukce MULU a přístup k registrům](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

| Offset | Rozměr, jednotka a místo v kódu |
|---|---|
| **1191C** | 6×8 interpolovaná u8. Osa `10BDA` používá E002 [768,1408,2144,3488,4448,5216] ot/min, `10924` používá absolutní E258 ×0,5 kPa. `85C0` dává první biasovaný byte fázového příspěvku. Neutrální hodnota je 128. |
| **110F2** | 4×u8, diskrétní E254 s osou `107E8`. Teplota nasávaného vzduchu je 0,75×E254−48 °C. `85D6–85E4` použije váhy [255,255,255,172] jako první násobitel v K a uloží průběžný E2D1. |
| **1113E** | 4×u8, diskrétní E253 s osou `107ED`. Teplota chladicí kapaliny má stejný převod. `85F8–8606` aplikuje na E2D1 druhou váhu [26,77,128,236] stejným K. |
| **1194C** | 4×u8 interpolovaná E258 `1092D`, tj. 20/45/70/100 kPa, váhy [255,128,102,92]. `8590` čte tabulku při aktivaci a drží hodnotu v E2D8. `8640` používá E2D8 jako třetí váhu, takže během jednoho okna se tato váha už nemění s aktuálním tlakem. |

Příklad plně v uzlech a v otevřeném časovém okně: E002=1408 ot/min a E258=90 (45 kPa), E254=91 (20,25 °C) a E253=144 (60 °C). Za předpokladu, že váha byla také zachycena při 45 kPa, jde byte **28 → 28 → 35 → 81**. Aplikovaný příspěvek je **−47 interních kroků** před ořezem. Fyzický úhel a odezva motoru zůstávají otevřené.

### Menší otevření

Pokud se doběh rychlé větve neuplatní a současně FD42.1=0, FD42.3=0 a FD36.2=0, `8674` může zpracovat FD32.4. **11AC8** je 8×u8 diskrétní tabulka podle absolutního E258, osa `1098C` má uzly 40/50/60/70/80/90/100/110 kPa. `868A` dá E2DA=117 v prvních dvou pásmech a 112 v dalších, tj. **−11 nebo −16 kroků** po odečtení 128. `8678` nastaví FD42.7. `86B2` spotřebuje FD32.4, takže další průchod bez nového impulzu může přejít přes `86A0–86AE` na E2DA=128 a nastavit FD42.8. Potom se řídicí návrat může řídit `8B68–8B9A`. Toto je událostní větev. Na dobu v milisekundách by bylo potřeba znát skutečný interval obsluh.

## Přechod fázového povelu po změně klapky

`87DA` uloží E1E4 a volá `8836`. V rozvětvení `8836–8C26` jsou užší cesty s předností, například roztočení nebo stávající odchylkový příspěvek E2D7. Níže uvedené podmínky platí po dosažení konkrétní odbočky. Doložený producent signálu pro 11520 je `7820–7834`. Při předchozím stavu FD12.5=1 a otevření klapky (FD34.0=0) zvolí FD12.3 a nastaví FD14.13 zápisem celého slova 0x2000. Společný konec zachovává omezení kolem E2C4 v `8C26–8C7C` a vydá E1E8. `8C90–8CAC` z jeho horního bytu a korekce E2C3 vytvoří E2C5, kterou další kód kombinuje s příspěvky jednotlivých válců. [Výstupní vazba CC4/CC5](audit_zazeh_od_mapy_k_compare.md)

| Offset | Volba, osa a přímý účinek |
|---|---|
| **11520** | 4×6 diskrétní u8. Osy E24E `108CC` v krocích 32 ot/min a E253 `108D1` v krocích 0,75 °C s offsetem −48 °C. Větev `89DE–8A2A` vyžaduje FD12.4=0, FD14.13=1, FD32.7=1 a FD42.1=0. `8A16` přičte k E1E4 s unsigned saturací podepsaný `(v−128)×256`. Dále nastaví FD42.4 a uloží větev F68D=6. FD32.7 má výše popsané dva zdroje, proto tato podmínka sama neurčuje směr pohybu klapky. |
| **11B0A** | 4×u16 LE diskrétní E24E `10652`, tedy 1216/2496/3200/4896 ot/min. Větev `8A52–8A8C` při FD42.4=1 a FD12.3=1 navrhuje `min(E1E4,sat_u16(E1E8+v))`. Hodnoty [341,683,683,683] jsou **kroky fázového wordu na vykonanou obsluhu**. Přísné překročení cíle na `8A7E` navíc smaže FD42.4. |
| **11B02** | 4×u16 LE interpolovaná osa `1063D`, vstup `s8(E24F)+128`. Uzly E24F jsou −37/−25/−16/−9. Větev `8A8E–8AF6` při FD42.4=1 a FD12.3=0 posouvá E1E8 o v směrem k E1E4, podle znaménka odchylky se saturačním sčítáním nebo odčítáním a ořezem na cíl. Kroky v uzlech jsou 6827/3413/1366/683. Při přísném překročení cíle smaže zejména FD42.4 a FD04.4. |
| **121CC** | 6×u16 LE diskrétní osa `107E1` na `s8(E24F)+128`. Uzly E24F jsou −19/−14/−9/−5/0/5. Po přeskočení cesty FD42.4 ji `8B00–8B42` použije s FD42.3=1, tedy mimo jiné po ukončení rychlé větve. Dává vzestupný krok E1E8 a omezí ho na E1E4. Zásah či rovnost na cíli ruší FD42.3. |

E24F tvoří `16F2A–1700A` ze dvou součtů sousedních intervalů capture. Kód pracuje s rozdílem a průměrem intervalů, potom omezuje výsledek na −128 až 127. Tabulky jej používají jako znaménkový interní signál rychlosti změny otáček, společný pro více přechodových větví. Jeho uzly se zde uvádějí v přesných krocích vstupu řadiče.

## Změna filtru regulace klepání při pohybu klapky

Při E275≥E279 a dosažení `CBD0` vyhodnotí **10D18** (4×u8, diskrétní E24E `10642`) druhou hranici E27E. Prahy [18,19,21,255] mají stejnou úhlovou škálu váženého signálu jako 10D1C. Při E27E≥v nastaví FD32.5 a **10D20** (stejná osa a typ) uloží [36,30,24,12] do E2E3. Jde o počty provedení navazující větve, protože `A69C–A6B2` nastaví při E2E3>0 FD1C.9 a zároveň E2E3 sníží o jednu. Nový výskyt podmínky jej může načíst znovu.

`A656–A69A` má další číselný vstup **10E54**. Jde o 16×u8 na diskrétní ose E2E1 ×32 ot/min `106EB`. E2E1 se na `A390` obnoví, když se aktuální E24E liší o dva nebo více raw kroků. Při `abs(s8(E24F))≥v`, s hodnotami 9 v prvních deseti pásmech a 13 v posledních šesti, nastaví FD1C.8. **FD1C.8 nebo nenulové E2E3** mění váhu filtru z 11/256 na 51/256. Helper `C214` posouvá E1F0 pro příslušný slot směrem k hodnotě F81F<<8. Například při rozdílu 25600 word počtů činí krok 1100, nebo 5100 ve zrychlené větvi.

V cestě `A806–A868` se horní část E1F0 používá v prahu E2F0. FD1C.9 nastavený nenulovým E2E3 navíc přepočte předchozí mezivýsledek x jako `min(255,floor(39×x/32))`. Hodnota 160 například dává 195, hodnota 220 saturuje na 255. `A77A–A78A` srovnává odpovídající dříve uložený práh E2F0 se signálem F81F. Při aktivní rychlé korekci FD42.1=1 odbočka `A78C` přeskočí příslušný záporný příspěvek do E1F8. FD1C.8 také přeskočí samostatnou aktualizaci na `AAF0`. Změna filtru a prahu má doložený vliv na podmínky zásahu. Konečný účinek na zážeh závisí na dalších stavech a odečtu aktuálního slotu.

## Vlastní dump a otevřené podmínky

- Vlastní 4326 obsahuje všechny výše uvedené tabulky, jejich osy, rozhodování podle E27E, oba přepočty fázového povelu, čtení E2E3 i banku F6F0. Tyto porovnané části jsou stejné v OK4326, AC4329 a 5WP4352. Základní takt banky T8 je v dřívějším auditu zčásti doložený z úplných referencí kvůli mezeře vlastního obrazu. Nominální interval se vztahuje k časovači, ne k naměřenému pohybu klapky.
- `10FA8` čte E019 na `7642` a všechny jeho buňky jsou 255. Podmínka požaduje byte E019>255. Už dřívější brána `7634` požaduje E01D>ROM[`1018F`]=255. Oba testy jsou s aktuálními daty nedosažitelné. Přímá cesta tedy nenastaví FD1A.3 a následnou větev `7764→FD42.5→11406` nelze tímto směrem aktivovat. `10FA8` a `11406` zůstaly v tomto průchodu mimo nový počet.
- `10D24` a `10D29` mají přímé lookupy na `169D4` a `1598A` a zápisy do F690 a E2CE. Bez doloženého navazujícího čtenáře zůstávají částečné.
- `11538` ukládá do F871 hodnotu podle E128 a E253 na `8830`. `3662/37B2` hodnotu používají ve výpočtu compare časů. Zůstává otevřené, kdy se v této souvislosti volá producent `87F2` a jak se převádí jeho vstup E128. Tabulka se do tohoto průchodu nezapočítala.
- Tímto průchodem doložené změny fázového povelu jsou v interních krocích. Fyzická reference vůči HÚ, skutečná doba mezi událostmi a průběh otáček nebo AFR během akcelerace zůstávají bez provozního důkazu.

[Reprodukční skript](../../04_Skripty/verify_throttle_transients_2026_12_04.py) ověřil 26 kódových a tabulkových rozsahů, 65 instrukčních a datových kotev a 16 datových objektů. Číselný model prošel všech 65 536 dvojic hodnot pro biasované vážení a hraniční zkoušky historie klapky, saturace a návratu povelu k cíli.
