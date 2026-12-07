# Požadavek klapky, omezení úhlu a náhradní poloha

Navazující průchod uzavřel tři další otevřené adresy `10DE1`, `11A10` a `11E3C`. [Důkazy a stav 171/184](audit_lambda_odvetrani_casovani.md)

5. 12. 2026. **168 ze 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové funkce.** Od stavu 161/184 přibylo sedm aktivních kalibrací. Šest tvoří požadovaný úhel klapky. Sedmá, `115B8`, poskytuje náhradní polohu z jiných vstupů a vstupuje do výběru cíle. [Předchozích šest ověření](audit_dokonceni_klapka_zbyvajici.md) · [Aktuální inventura](../RE_2026-12-03/prehled_inventury.md) · [Raw kontroly, osy, buňky a příklady](rizeni_klapky_raw.json)

## Společné události a stavové brány

- **Požadavek klapky.** Událost `04` přes `18676→8F16` obnoví dílčí členy E084, E09E a E0A4. Událost `06` přes `1867E→937A` připraví E094 a převádí ho na E028. Událost `1B` přes `186D2→D102` porovnává vybraný cíl E024 se zpětnou vazbou E022 a zapisuje PWM. Při ztrátě nebo odkladu události se může další obsluha opřít o starší stav.
- **FD4C.4.** Při události `00→8CB6` se FD4C.4 nastaví na `8CBA`, pokud FD4C.3=0, jinak se smaže na `8CC4`. Událost `0B→17018` ho nastaví na `17024` při FD4E.0=0 a jinak smaže na `1701C`. `937A` používá bit jako bránu výpočtu. Při nule `950C/9510` vynuluje E094/E098 a stále přejde k převodu do E028. Pohon má vlastní výstupní podmínky.
- **FD22.6.** Po roztáčení `7A48–7A80` vyžaduje nulové FD46.4/.5, E254 nad ROM[`10153`] a nenulový výsledný časovač F702. Pak na `7A80` nastaví FD22.6. Doběh F702 používá pointer `1860E→42F8`, který FD22.6 maže. Další přímé zrušení existuje například při zastavení v `72EA` a při diagnostickém přechodu `152CE`. `9192` podle bitu vybírá mezi teplotní rezervou a jejím doběhem. 4326, OK4326 a AC4329 mají v tomto testu mez E254=84 (15 °C). 5WP4352 má 251 (140,25 °C), nad běžným i doloženým náhradním výstupem převodu E254. [Platnost a meze FD22.6](audit_start_a_zahrivani.md) · [Časovač F702](audit_navrat_plneho_zatizeni_a_davka.md)
- **FD16.3.** Přímé nastavení na `7A46` patří k přechodu po roztočení. `151A6` v události `11` do FD16.3 kopíruje FD36.1. Ten se může na `4844` nastavit při spuštění historie E0F6, pokud je FD36.1=0 a platí FD14.2 nebo FD14.0. `4C66` ho maže při nulovém E0F2. Při příštím přenosu se proto může vymazat i brána pro nové načtení kroku `11914`. [Prokázané spuštění historie E0F2](audit_121d8_a_historie.md)
- **FD02.9.** `523A` jej nastavuje během přípravy ovládání klapky. Měřicí větve jej mažou na `5282` a `5714`. `54A4` ho znovu nastaví při přechodu zpět k řízení. `952C` jím brání přepisu E024 a E026 mimo povolenou větev. `D140` jej používá i v obsluze PI.

## Výpočet požadavku E094

Osy po bajtech a slovech jsou uložené v raw protokolu. Interpolace `C3A8/C3C4/C3DE` vybere krajní uzel mimo rozsah. Uvnitř intervalu násobí velikost rozdílu vzdáleností, uřízne zbytek a obnoví znaménko. U 2D tabulek se nejprve interpoluje podél druhé osy. [Infineon ISA pro násobení, dělení a rotaci](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

| Tabulka | Rozměr, osy a hodnoty | Volba a doložený účinek |
|---|---|---|
| **10E70** | 6×u8 interpolovaná. E253 na `10673` raw [24,44,64,91,117,171], převod 0,75×raw−48 °C. Buňky [0,0,0,21,16,0]. | Při E2CF=2 a FD18.15=0 volá `157C6` a ukládá E0A0=256×v. `9192–919A` ji při FD22.6=1 zkopíruje do E09E. Při nule příznaku snižuje E09E k nule o `20<<E271` za událost `04`, pokud je E09E nenulové. E09E vstupuje do E09A. |
| **115A8** | 4×4 u8 interpolovaná. E24E `108F9` s uzly 800/1216/2400/4000 ot/min, E25A `108FE` s uzly 65/70/80/95 kPa v doméně tlakové reference. | `9364–936C` ukládá E0A4=32×v. `93B4–93D2` ji při povoleném výpočtu přičte se saturací ke složkám E084 a E09E před podepsanou korekcí. E25A má stejnou číselnou tlakovou škálu jako E258. [Původ a škála E25A](../RE_2026-12-03/audit_e10c_tlak.md) |
| **10D35** | 3×8 u8 interpolovaná. E002 `109E0` na 208/420/890 ot/min. E253 `10661` na −30/−15/0/20,25/39,75/60/84,75/110,25 °C. | `940C–942A` při FD4C.4=1 a alespoň jednom z FD12.0/.1 nastaví **E09C=min(65535,4×floor(E09A×v/256))**. Při obou nulových se E09A přenese přímo přes `9430`. Zesílení pracuje ve vnitřních počtech požadavku. |
| **10D65** | 6×u8 interpolovaná. IAT E254 na `10683` raw [24,51,77,104,144,184], ve škále 0,75×raw−48 °C. Buňky [115,119,124,128,134,141]. | Při E2CF=4 zavede `15972` výsledek do E26E. Běžný reset na `968A` přednastaví 128. V povoleném výpočtu `946E–949C` se přepočte **min(65535,2×floor(E094×v/256))**, pak se přičte podepsaný F695×256 se saturací. U v=128 zůstává kvantování na sudý počet před přičtením. |
| **11914** | 8×u8 interpolovaná. Chladicí kapalina E253 na `10661`, stejně jako druhá osa 10D35. Buňky [1,1,1,3,5,10,15,15]. | `94CE–94D6` při FD16.3=1 a E096=0 obnoví krok E096=256×v. Krok odčítaný od E098 ovlivní E094 podle přesné posloupnosti uvedené níže. Jednotka je počet na vyhodnocení události `06`. |

`9382–93D2` sestaví E09A se saturací. Nejprve přičte nezáporné E084, E09E a E0A4 a pak přidá saturační s16 součet E0A8 a E0A6. E0A6 bere E0AE jen při FD18.15=FD18.6=1, jinak E0AC. `93D6–93E4` může při FD28.0=1 přičíst ROM[`103CE`]=4588. Po výběru E09C `9440/9466` přičte E086 a při E251>0 také ROM[`1014F`]<<8, nulový ve všech čtyřech obrazech. Následuje teplotní váha E26E. E09A i E094 mají doloženou celou cestu jako vnitřní počty požadavku. Fyzickou jednotkou až dalšího lookupu je programovaný úhel.

Příklad 10D35 při E09A=4096, 208 ot/min a E253=91 (20,25 °C) dává **12288** interních počtů E09C v 4326 a **16320** v 4329. Vzniká z buněk 192 a 255 před následnými korekcemi. Příklad 115A8 při 800 ot/min a E25A=65 kPa dává v=102, tedy E0A4=3264 interních počtů před saturací.

### Přesný krok 11914

`94A0–94B0` při FD12.0 nebo FD12.1 vymaže E096 a zkopíruje aktuální E094 do E098. Hned poté proběhne zkouška FD16.3. Je-li nastavený, může se ještě ve stejném průchodu nově načíst E096=256×v. Protože E098 se v takovém průchodu rovná E094, čerstvý krok může zůstat uložený bez změny cíle. Později se již uložený krok může spotřebovat i s FD16.3=0.

`94DA–9506` při E096=0 nebo E098≤E094 projde bez posunu. Jinak počítá `p=(E098−E096) mod 65536`. Při p>E094 zapíše obě hodnoty E094/E098=p. Při p≤E094 smaže E096 a E094/E098 drží. Tato podmínka obsahuje skutečný 16bitový mezikrok. Například syntetická kombinace E094=16, E098=17 a E096=256 dává p=65297. Dosažitelnost této kombinace za provozu zůstává otevřená.

## Převod na úhlový cíl a účinek ve výstupu

**11E5C** je 8×u16 LE interpolovaná podle **E094** na ose `10A86`, uzly [0,6554,13107,19661,26214,32768,49152,65535]. `9524–9528` naplní E028. Raw výstupy [0,1205,2411,3616,4821,6215,9862,13149] jsou v programované škále **1/512° na krok**. Odpovídá tomu přímé srovnání s E275<<8, kde E275 používá 0,5° na krok. Například E094=6554 dává E028=1205, tedy **2,3535° v programované škále**. [Škála E275 a zpětné vazby](../RE_2026-11-05/throttle_controller.md)

Za lookupem rozhoduje `952C–95D6` o E024/E026. Použije první odpovídající podmínku:

| Podmínka | Operace |
|---|---|
| FD02.9=0 | E024 i E026 drží svou hodnotu. |
| FD02.11=1 nebo FD12.0=1 | E024=ROM[`103A0`]=4096, tedy 8° v programované škále. |
| FD12.1=1 | E024=E028. |
| FD34.0=1 | E024=E028 a E274 se vynuluje. |
| E275<<8>E028 v následující větvi | E024=max(0,E028−1024), E274=max(0,E275−4). Přepíše se také případná vyšší uložená hodnota E274. |
| E275<<8≤E028 v následující větvi | E274=max(předchozí E274,max(0,E275−4)). E024=E274<<8. |

Při každé zapsané volbě E024 filtr `95C6–95D6` upraví E026 o `sign(E024−E026)×floor(abs(E024−E026)×655/65536)`. `D102` čte přímo E024. V následujícím volnoběžném bloku `95DA–963E` se E026 porovnává s E024. Tento blok nastaví FD2E.11 pouze při FD12.2=1, E0E4≥200, `max(0,(E258<<8)−E01A)>1536`, `abs(E024−E026)<219`, `E002>max(0,E0D0−20)` a FD06.3=1. Kód maže FD06.3 po tomto vyhodnocení. Větev `9630/963E` maže FD2E.11 při nesplněných podmínkách. Nastavený FD2E.11 ve výpočtu dávky `41B2–41C8` vybere filtrovaný tlak E01B na stejné ose základní mapy. [Původ filtrované tlakové osy](audit_castecne_zatizeni.md)

Při povoleném řízení `D126–D134` tvoří chybu `(E024>>1)−(E022>>1)` pro dříve doložené křivky PI. `D1D6–D224` podle polohy E024 vůči E05E±512 přidá buď +1638 z ROM[`10400`], nebo −1638 z ROM[`103FE`]. Rovnost uvnitř pásma nechá původní povel. Následuje napěťová větev a ořez E044 na s16. `D26E–D304` vytvoří FD02.11 ze souvisejících stavových a poruchových bran. Když je konečný FD02.11 nastavený, vynuluje E044. `D32A/D34C` odešle šířkový word do PW2, znaménko určuje latch P8.1. Jde o výstupní hodnotu programu. [Infineon PWM](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf) · [Regulátor a převod do PWM](../RE_2026-11-05/throttle_controller.md)

## Náhradní poloha 115B8

`115B8` je **6×8 u8 interpolovaná**. Osa E24E na `10903` má uzly **672 / 896 / 1696 / 2912 / 4000 / 5440 ot/min**. Druhá osa `10B92` používá E120 na uzlech **83 / 240 / 481 / 721 / 957 / 1201 / 1442 / 1678**. Její jednotka je vnitřní součin `E120=floor(E0F0×E24E/256)` z `4752–4762`. `CD18–CD1C` uloží interpolovaný byte do E275 v programované úhlové škále **0,5° na raw krok**. Osa E120 není fyzický úhel.

Událost `1A` přes `186CE→C840` volá `CC1E`. Při **FD4C.4=1 a FD12.1=0** tato větev klasifikuje předzpracovaný údaj snímače R9. Pro FD00.13/.14=0 dává vzorek nad 1004 třídu E261=5 a vzorek pod 20 třídu 6. Při jiné uvedené diagnostické podmínce vzniká třída 8. Běžný vzorek bez jiné příčiny postupuje s E261=0. `CCD2` předá společnému pomocníkovi `7F26` záznam E4A4. `7F2C` z něj načte uložené příznaky do FD2A.

Při čerstvé klasifikaci s prázdným stavem a E431≤42 vloží `81B2–81C2` nízký nibble E261 do FD2A a E4A4. Při trvající stejné nenulové třídě se na `7FB0–7FC2` s FD2C.4=0 přičítá **5** k potvrzovacímu stavu. Mez je **250**. Při jejím dosažení se na `7FF4` nebo `81FE` nastaví bit FD2A.6 a `8224` ho uloží do E4A4. Z nuly to odpovídá 50 kvalifikovaným obsluhám v tomto průchodu. Při změnách třídy se používá také dočasná třída FD2C. `CCD6` zkopíruje potvrzení FD2A.6 do FD48.3. Pak `CCDC–CCE8` požaduje nulové FD46.4/.5, FD48.4 a FD02.11. `CCEC–CCF8` znovu načte E4A4 a tabulku vybírá, když je FD2A.0 nebo FD2A.1 nastavený. Kódy 5 a 6 tedy splňují tento test různými bity. Kód 8 nechává oba bity nulové.

Při návratu ke vzorkům s E261=0 snižuje `7F4C–7F70` hodnotu po jedné. Při FD2C.4=0 a vyprázdnění potvrzeného záznamu smaže bit FD2A.6, pokud platí stav záznamu FD2A.5. Z hodnoty 250 je to v této větvi **250 nepřerušených vyhodnocení** s nulovou třídou. Jde o počty vyhodnocení a podmínky mohou průběh změnit. `8224` uloží zrušení do E4A4 a `CCD6` přenese nulu do FD48.3. `C886` během potvrzené náhrady přeskočí běžný zápis měřeného úhlu na `C8B2`. Po zrušení potvrzení jím opět projde. Tím je doložený vznik, přenos, použití i zrušení této náhrady v sériovém kódu. Zvláštní inicializační volající `CA5E–CA8E` používá vlastní zápis měřené hodnoty.

## Porovnání obrazů a stav zbytku

- Přímé čtenáře všech sedmi tabulek, jejich osy, diagnostickou cestu E4A4, volbu E024 i koncový zápis PW2 obsahuje **vlastní 4326**. Shodné instrukce potvrzují OK4326, AC4329 a 5WP4352. Úplné reference doplňují mezeru **482C–483F** v začátku aktivace historie FD36.1 a **4300–4305** v konci pomocné obsluhy časovače. Samotné nastavení FD36.1 na 4844, přenos na 151A6 a smazání FD22.6 na 42F8 jsou v 4326 přímo.
- U **10D35** mění AC4329 jedenáct buněk. Zbylých šest tabulek i osy všech sedmi se shodují ve všech obrazech. U 5WP4352 zůstává dříve doložená odlišná teplotní mez povolení FD22.6.
- Z aktivních kandidátů mimo tuto skupinu dál chybí u `10DE1` úplná kadence akumulátoru připravenosti lambdy. U `11A10` je doložená stavová měřicí větev, chybí závěrečný účinek jejího výsledku na řízení. U `11E3C` chybí další čtenář po kopii F6FE do E1DA. Ostatní dříve popsané blokery zůstávají v inventáři. [Rozdělení a důkazy před průchodem](audit_zbyvajici_kalibrace.md)

[Reprodukční skript](../../04_Skripty/verify_throttle_calibrations_2026_12_04.py) porovnává 35 kódových a tabulkových rozsahů, 84 kotev, všech sedm datových objektů a 65 536 vstupů monotónního převodu E094 na E028. Živý pohyb klapky a průběh akčního členu zůstávají bez provozního důkazu.
