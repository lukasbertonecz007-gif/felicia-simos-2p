# Další ověření dvanácti otevřených adres 5WP4326

16. 12. 2026. [Navazující důkaz z českého souboru 409.1](../RE_2026-12-16/VAG_4091_Simos.md) ukazuje přepočet 018.4, vstup 005.4, příznaky v 019 a hranice jejich výkladu.

15. 12. 2026 · [Srovnání s obrázkem a diskuzí](overeni_fora_a_winols.md) · [Výsledky pro čtyři EPROM](dvanact_vetvi.json) · [Časovač po všech 256 vstupech](10D31_casovac.csv) · [Předchozí přehled](audit_zbyvajicich_adres.md)

**Zůstává 172 ze 184 pevných adres doložených podle společných kritérií.** U dvanácti zbývajících přibyly konkrétní důkazy. Žádný zdroj neposkytl chybějící provozní cestu nebo mechanickou referenci. Počty zahrnují jednotlivé adresy, tedy i dvě různé tabulky se stejnými hodnotami, pokud je kód čte samostatně.

| Adresa | Nové nebo zpřesněné zjištění | Přesná mez ověření |
|---|---|---|
| `10D24` | Pět stavů indexu, jediná hodnota 18 pro všech 65 536 vstupů F674. | Není doložen volající `16998` ani spotřebitel F690. |
| `10D29` | První změna E2CE je při 30 °C sání. Potvrzeny čtyři výstupní intervaly. | Chybí čtení E2CE v dalším výpočtu. |
| `10D31` | V celé doméně je časovač 4326 delší než 4329 o 128–180 obsluh. | Není doložen vliv FD30.0 mimo vlastní blokování načtení. |
| `10D71` | Při výběru je výsledek po omezení `max(63, E2C4−128)`. Nad 191 tedy roste. | Chybí dosažitelný zdroj FD1A.2. |
| `125DA` | Rozlišeny obě větve, hodnoty i podmínky FD36.2–4 před načtením. | Stejný blokující příznak FD1A.2. |
| `10FA8` | Předpokladem je rychlý pokles polohy klapky. Žádná dvojice bajtů E01D a E019 neprojde. | Chybí dosažitelný průchod do této větve. |
| `11406` | První rozdíl proti konstantě 14 je až při 2 886 ot/min. Doloženo omezení R6 a předání do E1E4. | Chybí jiný zdroj FD42.5 nezávislý na blokované větvi. |
| `11514` | Nulový člen E08C, maska 0x00. Při vstupu do alternativy zůstává otáčkový člen E0A2. | Chybí aktivace alternativní sady FD18.15. |
| `11488` | Nulový člen E08E, maska 0x40. Bit 6 závisí na kopii vzorkovaného vstupu. | Stejná aktivace a následný stav vstupu. |
| `118F0` | Nulový člen E092, maska 0x50. Pro výběr jsou nutné bity 4 i 6. | Stejná aktivace a obě vstupní podmínky. |
| `10E76` | Záložní složka E0A0. Zjištěna další vazba na stav po roztočení přes `11AF2`. | Aktivace alternativní sady. |
| `111BA` | Nově přiřazena diagnostická hlavička 018 na `1842E` a typ 8F pro pole 4 na `1843A`. | Výstup je kvantovaný. Dva dekodéry se neshodují na nule. Chybí fyzická vazba zachycené hrany na HÚ. |

## Rychlost, sání a časovač

**`10D24`.** `16996` bezprostředně před výpočtem je RETS. V prohledaných skocích nebyl nalezen ani vstup doprostřed `16998–169DC`. `18626/186FA` míří až na `169E2`. `8DE0` nuluje F674. V testu případného vstupu do `16998` je E251 nula pro F674 < 3, jinak `min(255, floor(F674×3600/3900))`. Index C4BA/C532 se postupně mění pro F674 rovné 0, 76, 130, 174 a 217. Uzly E251 jsou 30, 70, 120, 160, 200 km/h. Pod prvním uzlem se vybírá stejná buňka jako při 30 km/h. Všech pět hodnot je 18. Stále chybí důkaz, že tato cesta skutečně přepíše počáteční F690 = 1 a že jej někdo dále čte.

**`10D29`.** Pět inicializačních volání `8D6C–8D7C` prochází cyklem E2CF = 0 až 4. Při 4 vybírá `1822A` funkci `1593A`. `11A88` z obrázku jde do E2CA, `10D65` do E26E a až poté `10D29` do E2CE. Sdílený volající nedokládá společný účinek. Nalezené teplotní hranice po vyzkoušení všech u8 jsou tyto.

| E254 raw | Teplota sání v interní škále | Výsledek E2CE |
|---|---|---:|
| 0–103 | méně než 30 °C | 0 |
| 104–131 | od 30 do méně než 51 °C | 70 |
| 132–171 | od 51 do méně než 81 °C | 160 |
| 172–255 | od 81 °C | 211 |

Uzlu 51 raw odpovídá −9,75 °C. Při jeho překročení se výstup nemění, protože dolní okraj je přichycen k první buňce.

**`10D31`.** `9712/9716` při FD12.0=1 nebo FD34.0=0 resetují F6E8 a FD30.0. Při povolení, nulovém čítači a nulovém FD30.0 se **jednou** uloží čtyřnásobek výstupu křivky. Změna otáček během běžícího odpočtu nezakládá nový čas. `1784C` čte index 5 od F6DE. Při dosažení nuly vybírá `185C4 + 4×5 = 185D8` cíl `00:96F4`. Ten nastaví FD30.0 a vrátí se. `971A` pak přeskočí další načtení až do resetu.

| Otáčky při založení | 4326 a 5WP4352 | AC4329 | Rozdíl |
|---:|---:|---:|---:|
| 1 216 | 5,12 s | 3,52 s | 1,60 s |
| 2 496 | 5,12 s | 3,84 s | 1,28 s |
| 3 200 | 6,40 s | 4,80 s | 1,60 s |
| 4 896 | 7,20 s | 5,40 s | 1,80 s |

Platí při nominálním kroku 10 ms a bez předčasného resetu. Zkouška všech 256 hodnot E24E dává nejmenší rozdíl 32 jednotek křivky při E24E = 78–80 a největší 45 při 148–149 a od 151. Každá jednotka odpovídá čtyřem obsluhám. Rozdíl mezi obrazy sám o sobě nedokazuje funkci klimatizace. [Časová základna](../RE_2026-11-04/software_timers.md)

## Dvě větve společného FD1A.2

Na `151B4` se při FD22.4=0 celá aktualizace přeskočí. Přeskočení ponechá předchozí stav. Při FD22.4=1 běží `CAB8`. `151C4` pro E24E ≥ 47 přejde na smazání bitu. Pro nižší otáčky by bylo potřeba `s8(E24F) < s8(ROM[101E8])` a FD34.0=1. Hodnota na pravé straně je −128 ve všech čtyřech souborech. Žádné znaménkové osmibitové číslo není menší. `7238–723C` navíc maže bit maskou 0x0210. `76D0/7872/79FC` používají BCMP, následující BMOV ukládá do FD16.11. Tyto tři sekvence nezapisují do FD1A.2.

Při prohledání krátkých slov vypadají `185DC` a `1860A` jako možné vstupy na `151D0` a `151D2` za znaménkovou podmínkou. Obě tabulky časovačů načítají také druhé slovo s číslem segmentu přes `17864/17868` a `178B8/178BC`. V obou případech je segment **0**. Skutečné cíle jsou `00:51D0` a `00:51D2`, mimo tuto větev.

**`10D71`.** Už při E2CF=1 vybere `18224` rutinu `15660`. `15670` nejprve čte `10D75` do E2C7. Při zachované přípravě osy načte `1567C` druhou křivku do E2CD. Ta vrací 63 pro všech 256 vstupů. Čtení křivky je tedy doložené i bez pozdější aktivace. Užití až na `893A` vyžaduje oba příznaky FD1A.2 a FD16.11. Při hypotetickém výběru je R9 = 16 128. `8C26–8C7C` omezí požadavek podle E2C4 a `113BA` má ve všech buňkách neutrální 128. Pro E2C4 = 191, 192, 239 vyjde postupně E2C5 = 63, 64, 111. To je výpočet v interní škále před korekcemi slotů.

**`125DA`.** Při FD36.3=0 a FD36.2=1 jde větev na `49AE` a test FD1A.2 na `49CA`. Při povolení je E10C omezený součet E108 + v. Při FD36.3=1 a FD36.4=1 vede `48B8` k testu `48C8` a přepočtu `sat_s16(sat_s16(E10C+v)−E10E)`. Dřívější vytvoření E10E přes `125BA` na `4A24–4A3E` je doložené jen v referencích. Obě čtení samotné `125DA` jsou v 4326 zachována.

| E253 včetně mezí | 0–43 | 44–63 | 64–90 | 91–116 | 117–143 | 144–176 | 177–210 | 211–255 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v, u16 LE | 234 | 215 | 198 | 112 | 61 | 14 | 5 | 0 |

## Rychlé zavření klapky, `10FA8` a `11406`

`CB68–CB86` může nastavit FD32.8 při poklesu E279−E275 > 4, tedy přes 2° v měřítku klapky. `7622–762E` navíc vyžaduje E253 > 117. Poté by E01D muselo být větší než 255 a E019 větší než výstup `10FA8`, který je pro všechny vstupy 255. Z 65 536 párů E01D/E019 neprojde žádný. `7652` a `7660` touto cestou nenastaví FD1A.3. Rozpoznaný přímý skok na `7764`, kde se nastavuje FD42.5, vede z `7712` právě při FD1A.3.

`84FE–8502` pro FD12.3=0 vede na `86B6`. Při FD42.5=1 má `11406` přednost před `11568/1156C/11570`. Její hodnota při 2 885 ot/min je ještě 14, při 2 886 už 13, při 3 400 je 7 a od 4 000 je 0. Změna proti konstantě 14 nastává o 86 ot/min nad uzlem 2 800 vlivem celočíselné interpolace. `871E–8722` přičte k R6 hodnotu v−128. Následuje ořez na 0–255 a v příslušné větvi horní mez `10FCE` z obrázku. `87D6–87DE` připraví E1E4. Pokud FD42.5 zůstává nastavený, `8858` propustí přímou větev R9 = E1E4 k omezení od `8C26`. Konečný povel tedy obecně neklesne přesně o v−128.

## Alternativní sada volnoběhu

`5E24–5E36` čte bit 0 z ROM[`1004D`] = 0x80 a `D6DC` znovu volá `6032` s nulou. `156FC` při normální inicializaci přejde na `1578E`. Uvedené alternativy potřebují FD18.15=1. Přímý skok k nastavení bitu `604A` vede uvnitř `6032` přes nenulový argument. Ve čtyřech obrazech nebyla doložena cesta, která by při této hodnotě ROM dodala nenulový argument.

`17322–17374` a `17396–173A8` spojují dvě vzorkování vstupních slov FFC0 a FFA2 se starým stavem. U bitů FD62.9 a FD66.0 projdou po shodě obou vzorků jejich nové hodnoty. Při neshodě zůstane stará. `964C` kopíruje FD66.0 do FD18.4. `9650–965A` dovolí kopii FD62.9 do FD18.6 jen při alternativě a jinak bit 6 vymaže. Z dat nelze pojmenovat fyzický přívod druhého vstupu. [Diagnostická vazba stavu klimatizace](../RE_2026-11-04/diagnostic_extended_signals.md)

| FD18 & 0x50 | E2CF=2 při alternativě | Stav | Běžná příprava |
|---|---|---|---|
| 00 | `11514` | E08C | `1151A` |
| 10 | `118F6` již ověřená | E090 | `1148E` |
| 40 | `11488` | E08E | přímo nula |
| 50 | `118F0` | E092 | přímo nula |

Pro všech 256 možných teplot a čtyři volby se ověřilo, že v alternativě je nenulová pouze složka pro masku 0x10. Příklad při 800 ot/min a E253 = 91 dává pro tři nulové křivky po součtu s `10E6A` vždy 3 072 a pro `118F6` celkem 14 592. Při běžné volbě 4326 je `10E64` z diskuze rovna 49, takže už otáčkový člen E0A2 je 12 544. Jsou to mezivýsledky před přiblížením E082, dalšími složkami a PWM.

**`10E76`** má jinou cestu. Její výsledek E0A0 jde do E09E teprve přes `9192–919A` při FD22.6. Jediný nalezený přímý BSET tohoto bitu je `7A80`. Na této cestě od `7A06` jsou mimo jiné potřeba FD12.1, E24E ≥ F68B, nulové FD46.4 a FD46.5 a nenulový výstup `11AF2`. Ten nastává právě pro E284 = 88–110, tedy pro zachycenou hodnotu vody od 18 do 34,5 °C. `7A54` současně vyžaduje E254 > 84 v obou 4326 i AC4329, ale > 251 v 5WP4352. V alternativě jde při kopii do E09E nula, zatímco běžná `10E70` může vrátit nenulovou složku. Při vypnutém FD22.6 se E09E snižuje zvlášť. Samotné naplnění E0A0 tedy nemá okamžitý účinek na požadavek klapky.

## `111BA` a hranice průkazu

[Diagnostická hlavička, dva neslučitelné převody a výpočet pro volnoběh](overeni_fora_a_winols.md) ukazují, proč nelze údaj −37,5° použít jako konstantu. Pro vybranou větev `2CB8`, interval D = 7 500 a výsledné sloty 118 a 124 vyjdou druhé časové posuny 2 021 a 1 934 počtů T1. Rozdíl je 87 počtů před dalšími omezeními. Převod na absolutní předstih musí určit společnou fyzickou referenci.

## Rozsah kontroly

[Skript](../../04_Skripty/verify_open_paths_4326_2026_12_15.py) ověřuje 59 rozsahů. `4228–423F` a `4A24–4A3F` jsou v 4326 vyplněny FF a vyžadují ostatní tři obrazy. Dále jsou v každém obrazu zkontrolovány přímé skoky a volání do 17 vybraných úseků, zarovnané 32bitové ukazatele v souboru a okamžité báze registrů CP. Pro 18 nalezených různých bází ve vlastním obrazu se žádné okno 16 registrů nekryje s F690, E2CE ani sledovanými stavovými slovy. Kontrola používá hranice instrukcí z referenčního výpisu a při neshodě bajtů místo vynechá.

Zkoušky nedokazují neexistenci libovolně sestavených ukazatelů, nezachytí každý nepřímý skok a nepotvrzují fyzický provoz. Výsledky navazují na [kontrolu stránek, přenosů a seznamů kopií](neprima_cteni_a_korekce.md). K přehodnocení by pomohla nová vazba na spotřebitele nebo firmware s doloženou odlišnou volbou stavů. Do počtu pevných kalibrací se nepřidávají tabulky diagnostických převodů.
