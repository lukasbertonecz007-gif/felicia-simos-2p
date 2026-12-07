# Reakce volnoběhu na klimatizaci a změnu zatížení

4. 12. 2026. **126 ze 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové funkce.** Přibylo 16 tabulek. Vlastní 5WP4326 obsahuje níže uvedené větve a jejich kalibrace. Úplné OK4326, AC4329 a archivní 5WP4352 slouží ke srovnání. [Inventura](../RE_2026-12-03/prehled_inventury.md) · [Bajty, kontrolní součty a hodnoty buněk](volnobeh_zatez_raw.json)

## Stav A/C a stav kompresoru jsou dva vstupy

Diagnostika skupiny 019 na `19A06–19A28` kopíruje FD18.4 do pole 3 (stav klimatizace) a FD18.5 do pole 4 (stav kompresoru). `17322–173AC` bere stavové vstupy dvakrát s odstupem deseti počtů T1 a změnu přijímá, až když je v obou vzorcích stejná. `9640–965C` uloží předchozí FD18.4, FD18.6 a FD18.11 do FD18.9, FD18.8 a FD18.10. Nový FD18.4 přebírá z FD66.0. Nový FD18.6 přebírá z FD62.9 jen při FD18.15=1, jinak ho vynuluje. `50F0–50F4` při E2DB=128 uloží předchozí FD18.5 do FD18.14 a čerstvý stav kompresoru přebírá z FD62.8. Fyzický význam FD18.6 v instalaci auta zůstává otevřený. [Škoda Simos 2P, skupina 019](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf#page=29) · [Přesné diagnostické přenosy](../RE_2026-11-04/diagnostic_extended_signals.md)

Při běžné inicializaci mají všechny čtyři obrazy ROM[`1004D`]=0x80 a `5E24→6032` nastaví FD18.15=0. ROM[`1004C`]=7 současně povoluje FD1E.5 a nastaví E272=4. Obě hodnoty jsou přímo doložené v 4326. Standardní varianta tak při aktualizaci `9640` drží FD18.6=0. Přítomnost kódu pro A/C v 4326 potvrzuje softwarovou větev. Stav vstupů a zapojení konkrétního auta vyžadují pozorování.

## Základní požadavek klapky a přechod při změně stavu

Událost `04` vede z `18676` na `8F16`. Tam vybere `E0A2=256×10E64(E002)` v běžné variantě FD18.15=0 nebo `256×10E6A(E002)` při FD18.15=1. `8F5C–8F9A` přičte E0A2 s unsigned saturací ke složce vybrané maskou `FD18 & 0x50`. Maska čte stav klimatizace a FD18.6. Kompresor FD18.5 účinkuje v samostatné časované větvi níže.

| Maska | Složka | FD18.15=0 při obnově z `156FC` | FD18.15=1 při obnově z `156FC` |
|---|---|---|---|
| 0x00 | E08C | **1151A(E253) ×256** | 11514 ×256, samé nuly |
| 0x10 | E090 | **1148E(E253) ×256** | **118F6(E253) ×256** |
| 0x40 | E08E | Kód zapíše 0 | 11488 ×256, samé nuly |
| 0x50 | E092 | Kód zapíše 0 | 118F0 ×256, samé nuly |

Teplotní křivky jsou 6×u8 na ose `10673` (E253 ×0,75−48 °C). Otáčkové křivky E0A2 jsou 6×u8 na `10A44` s uzly 800/1216/1696/2600/4500/5200 ot/min. V běžné variantě má při 800 ot/min a 80,25 °C vstup rampy při vypnutém A/C `(49+0)×256=12544`, při zapnutém `(49+11)×256=15360` v interních počtech. Výsledek E082 přechází do E084, přičítá další složky a pokračuje přes E094 do `11E5C`. Výstup E028/512 dává požadovaný úhel ve stupních před následnými stavovými omezeními E024 a regulátorem. Jeden interní počet E084 má proto stavově závislý účinek na finální cílový úhel. [Přesný převod E028 a výstupní PWM](../RE_2026-11-05/throttle_controller.md)

**118FC a 11902** jsou dvě 6×u8 křivky se stejnou teplotní osou. Volání `157F6/15804` uloží jejich výstup do E0C6 a E0C8. V aktuálních obrazech mají obě tabulky hodnoty 31, 26, 23, 20, 20 a 12. Kód `8F9C–912A` srovná FD18.4/.6 s předchozími FD18.9/.8 a nový cíl se stávajícím E082. V sériové větvi s FD18.6=FD18.8=0 vznikají tyto případy:

| Událost | Pokud nový cíl ≥ E082 | Pokud nový cíl < E082 |
|---|---|---|
| A/C 0→1 (`90B6`) | +61, nebo +(61+E0C8) při dříve kladném E0B6 | −E0C6 |
| A/C 1→0 (`90F0`) | +E0C8 | −61, nebo −(61+E0C6) při dříve záporném E0B6 |
| Stav A/C se nezměnil | E0B6 se drží | E0B6 se drží |

61 se čte z ROM[`100F3`]. Při alternativním zatížení řeší `8F9C–90B4` nejprve souběhy hran. Tabulka používá stejné pořadí porovnání jako kód:

| Změna FD18.6 | Změna A/C | Nový cíl ≥ E082 | Nový cíl < E082 |
|---|---|---|---|
| 1→0 | 0→1 | +61 | −E0C6 |
| 0→1 | 0→1 | +(61+E0C8) | +(61+E0C8) |
| 0→1 | 1→0 | +E0C8 | −61 |
| 1→0 | 1→0 | −(61+E0C6) | −(61+E0C6) |
| 0→1 | Beze změny | +E0C8, nebo +(61+E0C8) při dříve kladném E0B6 | −61 |
| 1→0 | Beze změny | +61 | −E0C6, nebo −(61+E0C6) při dříve záporném E0B6 |

`912A–918E` používá pokusný posun `E0B6 × 2^E271` a při dosažení cíle, přetečení nebo nesprávném směru nastaví přímo cíl. Nulový E0B6 nastaví cíl přímo. E271 má v plánovači hodnotu 6 při E002≤2500 ot/min. Při vyšších otáčkách nastaví větev s E010&3=0 hodnotu 8. Funkce je doložená v interních počtech na obslouženou událost `04`.

## Časovaná větev kompresoru a její vliv na klapku

`7D14→50DC` obslouží větev při nastaveném FD0A.0 a na `50E4` jej zruší. Při nulovém FD0A.0 ho `51A8` nastaví pro další průchod. Na `50F8–5114` musí současně platit FD0A.1=1, FD1E.5=1, FD12.0/.1=0, FD18.4=1 a FD18.13=0. Když je FD18.11=0 a FD18.5=1, `5118–513A` načte **11B42**, nastaví FD18.11, zruší FD18.12, nastaví P8.0 a uloží E2DC=5. `15604–15612` nastavuje FD0A.1 při E253≤211, tj. do 110,25 °C v softwarové škále.

**11B42** je tříbodová u16 LE interpolace na ose `1067A`, E24E=25/39/113, tedy 800/1248/3616 ot/min. Do F6EA uloží 10/10/5 kroků. F6EA je index 6 v odpočítávací bance od F6DE. `17848–17880` ji obsluhuje nominálně jednou za 2500 počtů T8. Při nominálním T8=4 µs jde o **100/100/50 ms** na uzlech. Far pointer `185DC` po doběhu vede na prázdný callback `51D0`. Teprve samostatná kontrola `5166–5174` při F6EA=0 nastaví FD18.12 a zruší P8.0. Při F6EA≠0 drží FD18.12=0 a nastavuje P8.0. Sousední cesta `51AC–51CA` při E251<15 a FD18.5=1 může vynulovat F6EA, přičemž zruší FD18.12. Z fyzického výstupu MCU nebylo ověřeno zapojení ani polarita relé. [Zdroj softwarového taktu a omezení latence](../RE_2026-11-04/software_timers.md)

FD18.11 dovolí přes `91BA` zvláštní příspěvek E086 ke klapce. Když je FD18.11=0, `9344` E086 přímo nuluje. V povolené cestě se použijí tři nově ověřené tabulky:

| Tabulka | Osy a převod | Spotřebitel |
|---|---|---|
| **11598**, 4×4 u8 | `108EF`: E272 [0,2,3,4], v běžné konfiguraci 4. `108F4`: E254 [77,104,131,157] v krocích 0,75 °C s offsetem −48 °C. Všechny čtyři řádky vracejí 22/18/15/12 raw. | `91DE` tvoří cíl `256×v` pro E080. Při FD18.10=0 se nastaví ihned a E0CE se přednastaví na 32768. Jinak se E080 přibližuje o `45<< (E271−4)`, nejvýš do cíle. |
| **11580**, 4×4 u8 | `109FA`: E0D0 při FD12.2=1, jinak E002, v ot/min. `108DF`: E25A v tlakových krocích po 0,5 kPa. Všechny buňky mají hodnotu 16. | `929C–92C4` použije váhu `v/16` s unsigned saturací po součtu E080 a podepsaného E0B0. Pak násobí E0CE/65536 se zaokrouhlením dolů. E0CE roste o `123<<(E271−4)` do saturace. |
| **10D61**, 4×u8 | Stejná otáčková osa `109FA`, [920,1200,2400,3600] ot/min, buňky [154,154,156,160]. | Při FD18.10=0 uloží `92D8–92E4` podepsané `(v−128)×256` do E0BE. V dalších obsluhách se E0BE blíží k nule po `20<<(E271−2)`. `9332–933E` přičte E0BE k E086 se saturací. |

`9438–946A` přidá E086 do E094 za FD4C.4=1. Dál se uplatní společné váhy, omezení a převod `11E5C`. To dokládá účinek na požadavek klapky a možnost odlišného výstupu PWM podle zpětné vazby. Například při teplotním uzlu E254=104 (30 °C), E0B0=0 a otáčkách do prvního uzlu 10D61 vychází při čerstvém vstupu E086=8960 interních počtů. Po ustálení E0CE na 65535 a E0BE na nule by při stejných vstupech zbylo 4607. [Tlaková reference E25A](../RE_2026-12-03/audit_e10c_tlak.md)

## Vliv na zážeh při změně zatížení

Při ukončení popsané větve A/C `5152–5160` zapíše E2DB=102, smaže FD18.11/.12 a zruší P8.0. Podmínka je v povolené větvi FD18.11=FD18.12=1 a FD18.14=FD18.5=0. Odchod přes `5190–51A4` zapisuje 102 také při FD18.12=1, pokud některá z hlavních bran přestane platit. V zapalovacím režimu `(FD16&7)==2` pak `8448–84A2` přičte k R6 člen `min(R9,E2DB)−128`. Při přednastaveném E2DC=5 drží E2DB na 102 prvních pět příslušných obsluh. Potom jej zvedá o dva až na 128. Inicializace `8382` a větev `873E` ho mohou nastavit rovnou na 128. Když se příslušná větev nevykoná a nedojde k resetu, E2DB a E2DC si hodnoty drží. Při R9=128 odpovídá počátečních 102 korekci −26 kroků před následným ořezem.

Režim 2 se zapisuje současně s volnoběžným stavem FD12.2 například při návratu pod E0D4 na `78A8/78AC`. Stejné nastavení existuje při odchodu z roztáčení. Spojení změny A/C s korekcí v režimu 2 dokládá zápis E2DB a jeho spotřebitel. Četnost této kombinace v ustáleném volnoběhu zůstává bez živého záznamu. [Režimy při přechodu na volnoběh](audit_odpojeni_a_navrat_vstriku.md)

| Tabulka | Doložený výběr a výpočet |
|---|---|
| **10C60**, 8×8 u8 | Osy E253 `1060C` a E000 `109BC`. V dispečerové fázi E2CF=1, při FD22.6 nebo FD12.1/.0, ukládá `156D8` do E2C9. E000 počítá po nominálních 0,1 s pouze při povoleném inkrementování. E2C9 je váha pro R9 ze `8434–8440`. |
| **113C2**, 4×u8 | Osa E24E `10875` v ot/min po 32. V režimu `(FD16&7)==2` s FD16.5=1 obnoví FD22.6=1 výsledek lookupu do E1E7. Při FD22.6=0 se použije uložený E1E7. `8328` dává kandidáta `R9=128+floor((E1E7−128)×E2C9/256)`, následně omezeného E2DB. Při FD16.5=0 je R9=128 ještě před mezí. |
| **10D75**, 4×u8 | Osa E253 `1067E`. Dispečer `15584` při E2CF=1 vybírá `15660`, který uloží hodnotu [128,179,255,255] interpolovanou podle chladicí kapaliny do E2C7. Předchozí teplotní test v kódu patří k případu E2CF=0. Váha účinkuje ve výpočtu `11494`. |
| **11494**, 8×8 u8 | Osy `10B46` a `108BA` jsou podepsaný zbytek odchylky otáček E00C a E258 v 0,5 kPa. `9F64–A038` vytvoří E004=E0D0−E002 a odečte od něj `sign(E00E)×floor(abs(E00E)×154/256)`, kde E00E je omezená filtrovaná odchylka. Osa E00C má uzly −96/−64/−15/15/64/96/192/336 ot/min. Při `(FD16&7)==2` a FD2E.1=1 přidá `8404` k R6 `floor((v−128)×E2C7/256)`. Pro výpočet indexu používá bias 32768. |
| **11AD4**, 8×u8 | Osa `10C0C` bere E004 v ot/min s biasem 32768. Větev `8756–8798` vyžaduje FD12.2=1, FD2E.1=0, E002>E0D0, E24F>0 a FD42.10=0. Uloží byte do E2D7, nastaví FD42.9 a přičte `v−128` k R6. Jde o samostatnou reakci na překročení cílových otáček. |

Jeden krok R6 je jeden interní krok fázového povelu před převodem na E1E4. `8742–8756` omezuje společný základ do 0–255. Následují stavově podmíněné úpravy včetně `11AD4` a `10FCE`, potom `87DA` předá E1E4 fázové obsluze. Přepočet na absolutní stupně vůči HÚ zůstává otevřený. [Infineon ISA pro násobení a posuny](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf) · [Další cesta od E1E4 k výstupům](audit_zazeh_od_mapy_k_compare.md)

## Napětí, rozdíly obrazů a meze

- Dříve identifikované napěťové minimum **11E18** vyžaduje na `A15C–A168` unsigned E253<ROM[`1017C`]. Konstanta je ve čtyřech obrazech nulová a podmínka je nedosažitelná. Běžný napěťový gain **10C2B** má ve všech uzlech 128, tedy násobek 1. Tento průchod nedoložil další aktivní tabulkovou kompenzaci volnoběhu navázanou přímo na elektrické zatížení. [Napěťová větev](../RE_2026-12-03/audit_klapka_volnobeh.md)
- Vlastní 4326 obsahuje všechny nové tabulky i porovnané kódové úseky výběru, odpočtu, požadavku klapky a povelu zážehu. Tyto úseky se shodují v OK4326, AC4329 i 5WP4352. Dříve doložená hlavní časová základna T8 používá úplné reference v mezeře vlastního obrazu. Časy odpočtu jsou nominální a nezahrnují zpoždění plánovače ani relé.
- AC4329 mění dvě buňky **10E64** při 1696 a 2600 ot/min, což dává v E0A2 rozdíly −2560 a −1792 interních počtů. Mění tři buňky **1151A** při 0, 20,25 a 39,75 °C o −1, −2 a −3 raw. `1151A` je v maskou zvoleném stavu A/C vypnuto. **1148E**, **11B42** a zbývající nově ověřené tabulky jsou ve všech čtyřech obrazech shodné. Rozdíly v těchto buňkách popisují změnu požadavku softwaru. Mechanický zdvih klapky a okamžik sepnutí kompresoru nebyly měřené.
- Nulové křivky 11514, 11488 a 118F0, další složky 10E70/10E76 a mechanické přiřazení druhého vstupu FD18.6 zůstávají pro další posouzení. Současný průchod je do nového počtu nezahrnul.

[Reprodukční skript](../../04_Skripty/verify_idle_load_2026_12_04.py) ověřil 27 kódových a tabulkových rozsahů, 82 instrukčních a datových kotev, 22 tabulkových objektů a 65 536 případů výpočtu váženého příspěvku v číselném modelu.
