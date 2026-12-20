# G28 při roztáčení motoru a při jízdě · 136M / 5WP4326

18. 12. 2026 · [Skript](../../04_Skripty/verify_g28_cranking_136m.py) · [Výsledky, otisky a pokrytí](G28_start.json) · [Pomalá větev](G28_start.csv) · [Přechod na mapu](G28_prechod.csv)

**Rozhodující nová informace je, ke které hraně G28 se v jedné startovací větvi váže konec pulzu.** Při pomalém otáčení oba výstupy v testovaném stavu čekají na konec příslušného výřezu. Při této události program nastaví nulové zpoždění od právě zachycené hrany a při včasné obsluze přepne pin do vysoké úrovně v obsluze přerušení. Nulové zpoždění od hrany nevypovídá o mechanické poloze pístu.

## 1. Kde se v programu bere nula

D je interval mezi hlavními hranami a P je interval od hlavní hrany po konec výřezu. Při přiřazení D k 180° a rovnoměrné rotaci odpovídá P/D = 4/15 šířce 48°. Použit je [dříve prověřený sled CC15 a CC25](../RE_2026-12-17/hrany_a_horni_uvrat_136M.md) a [přiřazení dvojic podle 015/016](../RE_2026-12-17/G28_dvojice.md). Interval P se zde zadává pro test, nerozhoduje o skutečné poloze HÚ.

V ustálené větvi s 16 500 ≤ D < 62 500 pracují oba kanály obdobně. V nominálním přepočtu 7 500 000/D je to nad 120 až zhruba 455 ot/min. Jde o výběr podle zachycené periody. Nesmí se zaměnit se samostatnou volbou režimu 1 podle FD16.

| Fáze | CC4, souvislý výřez, válce 1/4 | CC5, výřez se zubem, válce 2/3 |
|---|---|---|
| Hlavní hrana | 06D6 → 3272 → 3286 | 0874 → 2B20 → 2B34 |
| Konec výřezu | 07E2 → 32BE | 0A78 → 2B6C |
| Začátek pulzu, první obsluha | 36D0 | 3580 |
| Kontrola druhého termínu a případné softwarové přepnutí | 3714 → 3748 | 35C4 → 35F8 |

1. Na `7CDE–7CE2` čte kód z `103A2` slovo `E8 FD`, tedy 65 000, a ukládá je do F75E. Shoduje se ve všech čtyřech obrazech. Příprava `7C54–7CDA` zároveň vytvoří obě časové meze z napěťové křivky.
2. Na začátku výřezu se nastaví nulový první posun a prozatímní druhý posun i minimum 65 000 T1. V prvním průchodu je čas začátku již dosažen, takže kód stáhne pin a vyžádá další obsluhu. Po ní je naplánovaný vzdálený druhý termín. Hodnota 65 000 zde není výsledná délka pulzu.
3. Na konci výřezu `2628–262C` znovu převezme čas F7C4 do F77E. Pokud ještě není hotovo (FD4E.7 nebo FD4E.4 je nulový), sníží se minimum na F75A, posun konce na F774 nebo F76E se přepíše nulou a vyžádá se obsluha se selektorem 2.
4. Pro délku P větší než minimum je novým cílem právě čas koncové hrany. V okamžiku kontroly T1 byl tento cíl již dosažen. V testu se provedlo `BSET P2.4` nebo `BSET P2.5`. Čas přepnutí má navíc latenci zpracování. Přesná latence a skutečný okamžik jiskry zkoušené nebyly. [Infineon C167, režimy compare](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=313) a [registry přerušení](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=320).

**Příklad s přetečením časovače.** D = 30 000 T1, P = 8 000 T1, zachycení na 60 000. Počáteční druhý termín je (60 000 + 65 000) modulo 65 536 = 59 464. Na další hraně je čas 2 464 a novým cílem je přesně 2 464. Už se nečeká na 59 464.

## 2. Kontroly a hranice startovací větve

Pro obě napěťové větve při nízkých otáčkách a všech 256 vstupních bajtech napětí vyšlo F75A v rozmezí 75–756 T1 při výchozím F696 = 0. Zkoušeným šířkám 48° a 54° odpovídá v uvedené oblasti P nejméně 4 400 T1. Minimum zde neoddálí ukončení. Vzájemný vztah mezí se přepočítal pro všech 46 000 celých D v tomto intervalu.

Ve vybraných případech byly provedeny dohromady **1 088 průchodů** přes pomalou větev. Zahrnují oba kanály, různé fáze 16bitového čítače i všech 256 možných doplňků povelu při D = 30 000, P = 8 000. V této větvi změny doplňku cíl nezměnily. CSV obsahuje 72 reprezentativních kombinací. Čtyři zvláštní kontroly ověřují přeskočení při již hotovém pulzu a posunutí termínu při uměle příliš krátkém P na každém kanálu.

## 3. Co se změní po přechodu na výpočet podle mapy

Vybraný model CC5 používá stav `737C`, FD12.1 = 1, FD16 & 7 = 1, FD2E.1 = 0, E253 = 177, napětí 13,8 V a nulové dodatečné korekce. Přes `41FC–421C` vstupuje `10FBE` do E2C4. `83A8` míří na `8742`, `8842` na `885C`. Dále se použije `8C26` a druhý slot `AD20–AD4A`. Zkouška předpokládá ustálenou periodu, povolený výpočet slotů a včasnou obsluhu před další hlavní hranou.

Příklad 500 ot/min má D = 15 000, P = 4 000 a vnitřní povel 115. Výpočet z D dá cíl 4 131, začátek 3 381 a po počátečním minimu 1 494 prozatímní cíl 4 875. Koncová hrana výřezu tedy přijde dříve. Druhý výpočet `2D50` vrátí 65 512, což v tomto případě představuje −24 T1 od koncové hrany po 16bitovém odečtení. Protože pin už je dole, `3580 → 35B6` vyžádá obsluhu `35C4`. Ta rozpozná uplynulý termín a výstup nastaví přímo přes `35F8`.

Při 520 ot/min vychází místo −24 posun **+7 T1**. Při modelovém přečtení čítače po 5 T1 zůstává cíl v budoucnosti, po 20 T1 už se aktivuje softwarová větev. Zkoušeno 112 kombinací včetně přetečení. Zadané prodlevy slouží ke kontrole podmínek větví, nejsou měřením procesoru.

## 4. Srovnání s jízdou a přesná hranice závěru

Při 4 000 ot/min, 92 kPa, klapce 80°, neutrální korekci slotu a běžném výpočtu vychází povel 173. Model má D = 1 875 a P = 500 T1. Pro CC5 se v předchozí půlotáčce naplánuje začátek −446 T1 vůči hlavní hraně. Dočasný druhý termín +1 048 T1 se při hlavní hraně změní na **+304 T1**. Simulované přepnutí proběhne před koncem výřezu, a proto ho pozdější přepočet již nepřepíše. Ověřeno na 20 kombinacích fáze čítače a prodlevy obsluhy.

Mezi tímto přepnutím a koncem výřezu zbývá 500 − 304 = **196 T1**. Při zadaném poměru a rovnoměrné rotaci to odpovídá `196 × 180 / 1875 = 18,816°`. To je vzdálenost k další elektrické hraně. Označíme-li podepsanou polohu koncové hrany před HÚ jako δ, vychází poloha přepnutí procesoru v tomto modelu **δ + 18,816° před HÚ**. Znaménko δ je kladné pro hranu před HÚ a záporné pro hranu po HÚ. Případná odchylka skutečné jiskry od přepnutí procesoru je další samostatný člen.

**Proč δ nelze určit z opakujících se hodnot.** U 344 buněk `10FB6`, `10FBE`, `10FCE` a `111BA` se kontrolovala hypotéza zaokrouhlení na celé nebo pětistupňové hodnoty. Posun libovolného počátku o celý krok takové stupnice zachová odchylky všech buněk od nejbližšího násobku. Ani dokonale pravidelná řada tedy neurčí, který násobek představuje mechanickou nulu. Test používá ideální sklon větve D před dalšími korekcemi.

V dostupných podkladech není doloženo, že tento konkrétní startovací režim znamená přesně 0° vůči HÚ. Stejné chování programu vyjde i po společném pootočení celého vzoru vůči pístu. Ke stanovení δ stále chybí nezávislý mechanický údaj pro tento motor. Dřívější [odečty napětí](../RE_2026-12-17/rysky_a_casovani_JMJM.md) ani [ověřené zdroje s oscilogramy](G28_tlak_136M.md) ho neurčují. Inventář zůstává 172/184.

## Původ dat

Přímo ve vlastní 4326 jsou slovo 103A2, jeho načtení, pomalá větev CC5, příprava prvního cíle CC4, data map a oba hlavní výpočty CC5. Ve vlastním čtení jsou mezery FF mimo jiné na 32C0–32FF, 35C0–35FF, 36C0–36FF a 4200–423F. Ucelený průchod proto běží nad OK4326 se shodou příslušných kontrolovaných úseků v AC4329 a 5WP4352. Skript kontroluje každou odlišnost v uvedených rozsazích proti FF, zdroje neslepuje.

Interpret provádí vybrané bloky, přepíná kontexty obsluhy podle známých vstupů a modeluje okamžiky vyvolání přerušení. Nezahrnuje plánování všech periferií, analogový vstup, dobu hoření ani další opakování pulzu. Reprodukce z kořene projektu příkazem `python -B -X utf8 04_Skripty/verify_g28_cranking_136m.py`. Skript zapisuje jen výsledky analýzy.
