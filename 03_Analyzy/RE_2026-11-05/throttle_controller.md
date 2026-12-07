# Požadavek klapky, PI křivky a PWM výstup

5. 11. 2026. Offline statický rozbor vlastního4326 a úplných OK4326/AC4329 referencí. [48 raw kotev, data a místní modely](throttle_controller.json), [cílený Ghidra výpis](throttle_probe/targeted_listing.tsv), [kontrola hashů před/po](throttle_probe/verification.json). Nebyl spuštěn hardware ani změněn BIN.

## Řetězec od10D35 k požadavku otevření

E09A zahrnuje základní členy i podepsaný příspěvek zE0A8/E0A6. E0A8 je diagnosticky svázaný s regulátorem volnoběhu. PřiFD4C.4 a alespoň jednom zFD12.0/.1 se použije matice10D35; v popsané bypass větvi se E09A přenese rovnou doE09C. Normalizace matice je již ověřená:

```text
E09C = min(65535,4*floor(E09A*v/256))
```

Další korekce a omezení vytvoří E094. Ten je vstupem osy10A86 a tabulky11E5C, jejíž word výsledek jde doE028 a v příslušných režimech do úhlového cíleE024. Fyzikální význam samotného interního vstupuE094 ještě není přiřazený jako hmotnost vzduchu nebo procento; jeho role v tvorbě požadavku klapky je doložená datovým tokem.

[Nezávislá sonda celé větve10D35/E09A](idle_gain_10D35_e09a_chain_2026-11-05.md) obsahuje přesné bitové podmínky i opravu ROM slova103CE=4588. E028 může také nepřímo ovlivnit E0A8 přes nulový test, E0BC a samostatný výpočet; nejde o přímý číselný přenos mezi tabulkou a E0A8.

## 11E5C má programovanou úhlovou škálu

E275 je z normálního výstupu kalibračního helperu5BA6 vytvořené posunem o8bitů. Servisní diagnostika pro E275 uvádí0,5° na byte krok. Word výstup této společné kalibrační domény tedy používá **1/512° na raw krok**. E030/E060 a E05E používají stejný kalibrační základ; helper5B18 vytváří interpolovaný zpětnovazební úhelE022. S cílemE024 se dále porovnává přímo.

Lookup11E5C vrací E028; program jej porovnává sE275<<8 a podmíněně kopíruje doE024. Proto je jeho výstup v tomto programovaném úhlovém měřítku. [Knoty11E5C včetně stupňů](11E5C_programmed_target_knots.csv) mají rozsah0..25,681640625°. Je to konvence programu a diagnostiky, nikoli mechanické měření polohy.

## Dvě křivky regulátoru

NaD126–D134 se vytvoří podepsaná chyba:

```text
e = floor(u16(E024)/2) - floor(u16(E022)/2)
```

Při porovnání pracují obě hodnoty po samostatném dělení dvěma. Jednotka uložené chybyE04C je tedy programovaně **1/256°**; zůstává také kvantování původních wordů.

| Tabulka | Osa | Výsledek po odečtení32768 | Použití |
|---|---|---|---|
|12488,8×u16LE|10B34, biasedE04C|podepsaný řídicí příspěvek|přímý P členE04A|
|12478,8×u16LE|10B22, biasedE04C|podepsaný přírůstek stavu|přičítá se do integrátoruE048|

Obě osy mají shodné uzly, ale samostatné deskriptory. Hodnoty tabulek jsou uložené s biasem32768. E048 se po přičtení omezuje na ROM105E4/105E6=±22938, přibližně±70,0012% normalizovaného povelu. E046 je podepsaný saturovaný součet P a I.

V obou křivkách vychází při nulové chybě interpolovaný příspěvek nula. U I větve je přírůstek vztažený k jednomu povolenému výpočetnímu kroku; uložený integrální stav se přitom zachovává, dokud nezasáhnou limity nebo resetovací větev. [CSV úhlových uzlů a řídicích hodnot](throttle_PI_knots.csv).

## Napěťový koeficient10C2B

Nový interpolující objekt8×u8 používá již doloženou napěťovou osu105EC a vstupE252. Jeho výsledekv se přesC042 použije jako podepsaný násobitel řídicího povelu:

```text
E044 = clip_s16(sign(x)*floor(abs(x)*v/128))
```

Všech osm buněk je ve vlastním/OK/AC obrazu **128**. Tento obsah je přesná jednota; model ověřil identitu pro všech65536podepsaných word vstupů. Dalších10036hraničních/náhodných případů ověřilo podepsanou saturaci a useknutí zbytku. Výstup této napěťové tabulky tedy nemění povel v rámci standardního lookupu s platnými indexy.

Před napěťovým násobením program podle rozdílu cíle a zpětné vazby může přidat±1638řídicích počtů, přibližně±4,99878% normalizovaného povelu. Příslušné úhlové pásmo je zROM1019C=2, tedy1° v popsané word škále. Fyzikální příčina této korekce není samostatně měřená.

## E044 pokračuje do PWM2

Program oddělí znaménko E044 a vytvoří:

```text
q = min(65535,floor(abs(s16(E044))*65535/32768))
PW2 = floor(q*32000/65536)
```

Pro záporný povel nastaví latchP8.1, pro nezáporný jej vymaže. Výsledek zapisuje do PW2 naFE34. Pro všechny65536word vstupy byl porovnán model dílčích součinů a výsledná pulse-width hodnota; dosahuje0..31999. Je nutné počítat s kvantováním, takže normalizované procento řídicího povelu není bitově totožné s procentem registru PW2/32000.

Normální inicializace nastavuje PWM perioduPP2=31999, standardní režim a běh kanálu. P7.2 se nastaví jako výstup s latchem1, který invertuje vnitřní PWM signál. Za této konfigurace je aktivní podíl naP7.2 PW2/32000; při přímém CPU clocku je perioda32000CPU počtů, nominálně500Hz při16MHz. Přesný takt ani signál na desce se neměřily. [Důležitá oprava popisku EXTR#2/PT2/PP2](extr2_pwm_register_note.md).

Diagnostická skupina003/pole4 označuje E044 jako řídicí signál nastavovače klapky. Její hostitelský převod byte formátu se neposuzuje jako přímá náhrada uvedené hardwarové formule. Stavy regulátoru mohou výpočet přeskočit nebo E044 vynulovat před zápisem; elektrický spoj k výkonovému obvodu a konkrétnímu konektoru nebyl tímto průchodem proměřen.

## Reprodukce a meze

[Verifikační skript](../../04_Skripty/verify_throttle_controller_2026_11_05.py) čte pouze originální obrazy. Nové tři objekty mají shodné hodnoty i osy ve vlastním/OK/AC. Zdrojový kód sledovaných částí nad5000 je v těchto obrazech zachovaný a shodný. Nejde o živé zkoušky regulace, simulaci motoru nebo doporučení měnit parametry.

Primární PWM podklad: [C167CR/SR User's Manual](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf), kapitola16 a tabulka16-2. Pole instrukcí a rozsahEXTR: [C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf), strany39/77.
