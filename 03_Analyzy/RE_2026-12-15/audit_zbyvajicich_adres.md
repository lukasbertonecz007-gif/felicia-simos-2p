# Felicia 5WP4326 · zbývající adresy a čtení tabulek

15. 12. 2026 · **Kód dokládá funkci 172 ze 184 pevných tabulkových adres (93,5 %).** Nově je doložena `125A6`. Ve třech dostupných vzorcích EEPROM vychází při běžné inicializaci vypnutá. U žádného dalšího pole v EPROM se nepodařilo potvrdit využití při řízení motoru. Mimo inventář pevných kalibrací se podařilo přiřadit 64 uložených buněk adaptace klepání.

[Volba 125A6 a adaptace](volba_125A6_a_adaptace.md) · [Nepřímá čtení a naučené hodnoty klapky a paliva](neprima_cteni_a_korekce.md) · [Všech 184 intervalů a ověřené meze čtení](cteni_184.csv) · [Počty, osy a shody operandů](pokryti_adres.json) · [Kritéria a úplný inventář](../RE_2026-12-03/prehled_inventury.md)

## Co zbývá u 12 adres

[Druhý průchod všemi 12 větvemi](dalsi_overeni_12.md) doplňuje přesné intervaly a podmínky výběru. [Ověření snímku WinOLS a uloženého fóra](overeni_fora_a_winols.md) rozlišuje adresy map, jejich osy a popisy diagnostických hodnot.

U všech známe rozměry, šířku buňky, uzly i hranice dat. Všechny adresy v prvním sloupci jsou hexadecimální offsety v souboru EPROM. Adresy stavových proměnných označují logickou paměť procesoru. Uvedené hranice platí pro čtené obrazy.

| Adresa | Čtení a účinek ve firmwaru | Co ještě chybí |
|---|---|---|
| `10D24` | `169C4–169D8`, 5×u8 diskrétně podle E251. Osa `1064C` má 30, 70, 120, 160, 200 km/h. Každý vstup vrací 18 do F690. | Vstup do `16998` a čtenář F690. Cíle v `18626/186FA` míří až na `169E2`. |
| `10D29` | `1597A–1598E`, 4×u8 diskrétně podle E254. Na ose `10657` odpovídají uzly −9,75, 30, 51, 81 °C. Do E2CE jdou bajty 0, 70, 160, 211. | Následné čtení E2CE s fyzikálním či funkčním významem. Sousední E2CD a E2CF mají vlastní bajtové čtení. |
| `10D31` | `9724–973C`, 4×u8 s interpolací podle `10652` při 1 216, 2 496, 3 200 a 4 896 ot/min. F6E8 dostane 4×v. Při nominálním kroku banky 10 ms vychází 5,12 / 5,12 / 6,40 / 7,20 s. | Spotřebitel výsledku FD30.0 mimo blokování opakovaného založení stejného časovače. AC4329 má 3,52 / 3,84 / 4,80 / 5,40 s. |
| `10D71` | `1567C`, 4×u8 s interpolací, teplota E253 a osa `1067E`. Všechny čtyři buňky mají 63. `8932–893E` potřebuje FD1A.2 a FD16.11, pak R9 = 63×256 před dalšími mezemi. | Dosažitelný zdroj FD1A.2. |
| `125DA` | `48D0/49D2`, 8×u16 LE diskrétně podle E253 na `10713`. Hodnoty 234, 215, 198, 112, 61, 14, 5, 0. Při náběhu E10C = min(32767, E108 + v). U přepočtu následuje sat_s16(sat_s16(E10C + v) − E10E). | Stejný FD1A.2. Oba testy i čtení jsou přítomné přímo ve vlastním obrazu. |
| `10FA8` | `7616–7646`, 6×u8 na `10762` podle E24E ×32 ot/min. Všechny interpolace vrátí 255. Výstup se porovnává s E019. | Přímou větev zastaví již první nepřekročitelná mez E01D. |
| `11406` | `86B6–8722`, 4×u8 s interpolací na u16 ose `10B18` při 1 152, 1 400, 2 800, 4 000 ot/min. Při FD42.5 se k R6 přičte v−128. Na uzlech je to −114, −114, −114, −128 interních kroků. | Dosažitelný zdroj FD42.5 mimo větev přes FD1A.3. |
| `11514` | `15710` → E08C pro výběr `FD18 & 0x50 = 0`. | Aktivní alternativní sada a odlišitelný účinek. |
| `11488` | `15730` → E08E pro `FD18 & 0x50 = 0x40`. | Tatáž alternativa. V běžné větvi se E08E přímo nuluje. |
| `118F0` | `15740` → E092 pro `FD18 & 0x50 = 0x50`. | Tatáž alternativa. V běžné větvi se E092 přímo nuluje. |
| `10E76` | `15750` → E0A0 v záložní cestě k E09E. | Tatáž alternativa. Běžná větev používá `10E70`. |
| `111BA` | `425C/4260`, 16×16 u8 s interpolací. `10AF6` pro E002 v ot/min a `1081D` pro E258 ×0,5 kPa. Při dolních třech bitech FD16 odlišných od 1 a 2 jde výsledek přes E2C4, E2C5, fázové korekce a CC4/CC5. | Absolutní vazba snímané hrany ke skutečné HÚ. Další interní číselný krok ji nedodává. |

[Selektory a časovač](../RE_2026-12-04/audit_zbyvajici_cteni.md) · [Přechod vstřiku](../RE_2026-12-03/audit_e10c_tlak.md) · [Výběr FD1A.3](../RE_2026-12-04/audit_kratkodoba_reakce_klapky.md) · [Požadavek klapky](../RE_2026-12-04/audit_volnobeh_zatez.md) · [Mechanická reference](../RE_2026-12-03/absolutni_predstih.md)

### Zkouška hraničních podmínek

- `151C6–151D8` porovnává znaménkově ROM[`101E8`] s E24F. Aby došlo na `151D4`, muselo by E24F být menší než −128 a současně platit FD34.0. Z 256 možností vyhovuje nula. `7238–723C` provádí AND s 0x0210 a bit 2 tím maže.
- `7622–762E` vyžaduje FD32.8 a E253 > 117. `7634–7638` pak vyžaduje E01D > 255. I při hypotetickém průchodu by `7642–7646` potřebovalo E019 > 255. Oba bajty končí na 255. Zápisy FD1A.3 v `7652/7660` proto těmito větvemi nenastanou. `7712` testuje FD1A.3 před `7764`, kde se nastavuje FD42.5.
- `5E24–5E36` odvozuje FD18.15 z dolního bitu ROM[`1004D`] = 0x80. Navíc `D6DA/D6DC` znovu volá `6032` s nulou, a to i před vyhodnocením chyby trojího čtení. `6040` bit maže, `604A` ho při nenulovém parametru nastavuje. Přímá volání `6032` jsou ve všech čtyřech obrazech jen na `5E2E`, `5E36` a `D6DC`.
- `156FC` při nulovém bitu skáče na `1578E`. Při jedničce by se čtyři výše uvedené alternativy četly ze společné osy `10673` přes `15708`. E253 ×0,75 − 48 °C, uzly v u8 jsou 24, 44, 64, 91, 117, 171. Všechny 4×6 buňky jsou nulové ve všech obrazech. Uloží se v×256. Běžné čtení volí `1151A`, `1148E` a `10E70`. Samotné nulové pole nedokládá účel alternativy v provozu.

[Zkoušky a kontrolované rozsahy](volba_a_adaptace.json) · [Dřívější kontrola vícebitových zápisů](../RE_2026-12-04/audit_kalibraci.md)

## Jaké adresy umějí zkoumané rutiny přečíst

Ve třech úplných obrazech je 196 přímých příprav os a 220 přímých čtení hodnot. Před každým z těch 220 volání je na `PC−4` instrukce `MOV R12,#konstanta`. Přípravy os mají odpovídající operand o 6 až 14 bajtů před voláním. Obraz vlastní 4326 obsahuje 386 ze 416 instrukcí volání. Z toho má 180 příprav os a 204 čtení hodnot neporušený celý úsek od operandu po volání. U zbytku se opíráme o OK4326, AC4329 a 5WP4352. Vlastní obraz a OK4326 mají totožnou horní polovinu s kalibracemi i kódem lookupů.

[Ověřovací skript](../../04_Skripty/verify_lookup_coverage_2026_12_15.py) provede přímo bajtový kód pomocníků `1C264–1C563`. U bajtové osy vyzkouší všech 256 vstupů. U slovní osy vyzkouší oba konce domény, uzly a sousední čísla. Uvnitř takto vymezeného intervalu se nemění výsledky porovnání s uzly. Pro každou mapu zkombinuje dosažené indexy a stavy krajních bodů, pak porovná skutečnou posloupnost čtených adres s pořadím buněk podle rozměrů. Zkouška předpokládá přiřazení os z inventáře. Nesimuluje běh celého motoru.

- 145 kombinací osy a pomocníka, 28 315 zkoušek os a **5 207 kombinací adres** na jeden průchod. Obrazy 4326, 4329 a 5WP4352 dávají stejné meze čtení i tam, kde se obsah liší.
- **5 614 z 5 620 bajtů** vymezených polí může přečíst některá z těchto kombinací. `10E45` má diskrétní osu `106E3` se sedmi nulami. Sestupné hledání pro každý vstup vybere index 6, tedy `10E4B`. Prvních šest bajtů `10E45–10E4A` tato funkce přeskočí. Všech sedm vrací při přímém prohlížení dat nulu. Větve `169F4` a `16A18–16A1C` tím dávají E3F7 = 0. U následných matic `10F14/10F38` se tedy v této cestě připraví druhá osa se vstupem 0. Interpolace může načíst i sousední buňku s nulovou vahou.
- U `106A2` se nejprve provede interpolující příprava `A3FA`. `A406` následně přepíše první index diskrétním výběrem pro `10DC1/10DD1`. Dvě další odkazované osy `10948/10959` patří společné adaptaci v RAM.
- Vedle 141 unikátních odkazovaných os připomíná dalších 14 úseků hlavičku s počtem uzlů. Pouze `1066A` a `1068A` obsahují rostoucí nenulové hodnoty. První má 22, 31, 47, 63, 94, 125, 156, 188 a druhá 31, 47, 63, 78, 94, 125, 156, 188. U obou chybí volání i věrohodný operand počátku. Dvanáct dalších polí má samé nuly po možné hlavičce. Shody `0688/0BFC` s `06D6` zakládají R0, žádné čtení osy se z nich neprokázalo.

## Volná místa mezi hodnotovými poli

| Včetně obou mezí | Bajtů | Výsledek |
|---|---:|---|
| `10C48–10C4F` | 8 | `60B4/6482` čtou `10C43` nejdále po `10C47`. Další doložená tabulka začíná `10C50`. |
| `10D2D–10D30` | 4 | `10D29` končí `10D2C`, další čtení patří `10D31`. |
| `10D79–10D86` | 14 | `10D75` končí `10D78` a následuje `10D87`. |
| `10F5C–10F67` | 12 | `16A48` čte matici `10F38` nanejvýš po `10F5B` i při uvolnění obou vstupů. |
| `11DC8–11DDF` | 24 | `11DA8` končí `11DC7`, nejbližší další tabulka začíná `11DE0`. |

Celkem **62 bajtů** shodných ve všech obrazech. Dalších sedm mezer obsahuje 912 nulových bajtů. Začínají `10D4D`, `10DE9`, `10E94`, `11420`, `119D0`, `11B48` a `11DF8`. Všech 12 mezer leží mimo sledované čtení. Žádný z pěti nenulových úseků se neobjevil ani jako přímo adresovaný operand nebo báze v testovaných formách na hranicích instrukcí. [Starší rozbor blízkých bází](../RE_2026-12-04/audit_neprirazenych_cteni_4326.md)

Shody čísel u nulových úseků mají nižší důkazní hodnotu. `169A2` předává 3600 do násobení a dělení, `16FC0` je část dělence. `1D35C/1E7A0` přičítají 0x0E02 k ukazateli. `0D6A` a `1414/1442` zakládají cíle v programovém segmentu. Shoda `1F830` v opakované posloupnosti nemá doložený vstup jako instrukce. Kompletní seznam včetně dalších kandidátů je v [JSON](pokryti_adres.json).

## Co by posunulo důkaz

Přímá volání se hledala v oblastech `00000–0FFFF`, `15000–17FFF` a `18800–1FFFF`. Kromě 416 známých volání do oblasti pomocníků zbylo v úplných obrazech jen osm jejich vnitřních volání pro interpolaci. Kontrola `CALLA/CALLR` na rozpoznaných hranicích nenašla další cíl přímo v knihovně, v `6032` ani na vstupu `16998`. Instrukce rozpoznáváme podle referenčního výpisu. Zkouška nezachytí libovolné složení adresy přes více funkcí, přepnutí paměťové stránky ani každý vstup přes ukazatel.

[Kontrola stránek paměti, bází F652 a E292 i šesti seznamů kopií](neprima_cteni_a_korekce.md) nepotvrdila dalšího spotřebitele F690 ani E2CE. Doložila ovšem sekvenční čtení přes `16C7A` pro kontrolní součet všech 12 mezer. K přiřazení motorové funkce by byl potřeba důkaz o čtení konkrétní hodnoty pro řízení motoru. U osmi podmíněných adres by rozhodl skutečný další zapisovač potřebného stavu nebo obraz s odlišnou volbou a doložitelnou aktivací. U `111BA` je potřeba synchronní fyzická reference. Všechny zdejší výpočty proběhly offline.
