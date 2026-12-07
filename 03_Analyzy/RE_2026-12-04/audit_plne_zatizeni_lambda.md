# Plné zatížení, lambda regulace a výsledná dávka Simos 2P

4. 12. 2026. **57 z 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové větve.** Přibylo osm tabulek lambda regulace. Analýza používá vlastní 5WP4326, úplný OK4326, klimatizační 5WP4329 a archivní 5WP4352 z 50.TUN. Adresy jsou hexadecimální offsety v souboru při běžném mapování DPP. Bitový operand `0B.A`, který lineární výpis tiskne jako `STKUN.10`, adresuje `FD16.10`. [Inventura](../RE_2026-12-03/prehled_inventury.md) · [Raw bajty, hashe, rozdíly a testy](plne_zatizeni_lambda_raw.json) · [Infineon ISA](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

## Jak ECU rozpozná plné zatížení

Podmínky návratu, zachované čítače a kompletní cesta k omezením vstřiku jsou v [navazujícím auditu](audit_navrat_plneho_zatizeni_a_davka.md).

**`FD16.10` je diagnostický stav plného zatížení.** Dispečer `198DE–198E0` vybere skupinu 007. Její čtvrté pole plní `19C44–19C48` výsledkem z `1A796`. Při nastaveném `FD16.10` má tato rutina přednostní návrat `1`, tedy `0001`. Tovární příručka přiřazuje skupině 007, poli 4 a zobrazení `0001` plné zatížení. [Škoda, Simos 2P, str. 01-22 a 24-24 až 24-25](../../02_Stazene_podklady/MPI_Simos_2P.pdf)

| Brána v CAB8 | Podmínka při běžném průchodu |
|---|---|
| Úhel klapky `E275`, `CADC–CAF4` | Nejnižší vyhovující hodnota je **74,5° do 5 215 ot/min** a **72° od 5 216 ot/min**, v interní diagnostické škále po 0,5°. `10CE0` je diskrétní 16bodová křivka, rovnost s prahem prochází. |
| Otáčky `E24E`, `CAF6–CAFE` | `E24E >= 31`, první vyhovující pásmo od **992 ot/min**. `E24E=min(255,E002>>5)`. |
| Chladicí kapalina `E253`, `CB00–CB08` | `E253 >= 104`, tedy **30 °C včetně**. |
| Další podmínky, `CAC2`, `CB0A` | `FD34.0=0` a `FD36.15=0`. MAP se v tomto kvalifikačním bloku nečte. |

Při vyhovujících vstupech se na `CB2A` nebo `CB3C` podle stavu `FD08.11/.12` může spustit čítač `F726`. Zvláštní okno používá `81<E24E<109` a `10692<E000<11793`, tedy otáčky **2624–3487 ot/min** a interní hodnoty **10693–11792**. `E000` je podmíněně inkrementovaný časový čítač. V tomto okně má reload hodnotu 110, běžná větev používá 1. Banka odpočítává jednou za 250 000 kroků T8, nominálně jednou za sekundu. Hodnoty 1 a 110 vyjadřují počet kroků banky. Latence od otevření klapky závisí na fázi banky, předchozích stavech a obsluze. Pointer `18658 → CBFC` vede na zápis `FD16.10=1` na `CC08`, který už znovu neměří klapku. Při nevyhovující bráně `CB50` maže `FD16.10`, `F720`, `F726` a oba stavové bity. Zvláštní `CB60` maže `FD16.10`, `F720` a `FD32.1`, ale v tomto bloku `F726` ani bity `FD08.11/.12` nepřepisuje. [Audit banky a čítače E000](../RE_2026-11-04/software_timers.md)

## Kdy se pozastaví lambda regulace

### Z měření do regulační smyčky

`17584–17598` pořídí `F682=(F7AA & 0x03FF)>>2` a zařadí událost `0E`. `17A48–17A5A` ji přes `1869E` vyvolá na `B09C`. Při povolené konfiguraci `FD28.15` volá `BA26` a zapisuje `E154=max(0,128−F682)`. Konfigurační zápis `5DEE–5E50` tento bit nastaví, protože `ROM[1004E]=0x80` ve všech čtyřech obrazech a maska `0x1C` vyjde nulová. `BB78` porovnává E154 s dvěma mezemi a aktualizuje `FD0E.10`. V regulačním kroku `B0CA` zvolí základ `E12A` a `B4B6` rozhoduje, zda `B13A–B1C0` smí aktualizovat živý člen `E130` a dlouhodobé složky. `FD0E.0` se zálohuje v `E12C.0` a v `1A80E–1A816` jde do bitu 2 diagnostického stavu lambda regulace. Sériový manuál potvrzuje regulační funkci i samostatnou připravenost sondy. Firmware zde pracuje s počty ADC. Převod E154 na volty, AFR nebo skutečnou λ zůstává otevřený. [Škoda, str. 01-20, 01-24 a 24-19 až 24-20](../../02_Stazene_podklady/MPI_Simos_2P.pdf)

### Plné zatížení a návrat k regulaci

- `B5FE` čte přímo `FD16.10`. Je-li nastaven, odbočí na `B60A`, stejně jako větev s `FD68.0`, `FD12.5` nebo `FD26.6`. V této větvi `B4B6` vrátí nulu, takže `B138` přeskočí `BBBA/BC4C` i `C12A`. Sonda může dál dodávat vzorky. Při prvním nastavení `CBFC` současně přepíše `F720` na 255. Jeho callback `1864C → CC0C` nastaví `E12E.11` a uloží pomocný byte E15E. Tento stav souvisí s úpravou jedné meze signálu sondy v `B42E–B474`, kterou `B432` při stále aktivním plném zatížení vynechá.
- Na obvyklé cestě přes `B676 → B7AC` firmware smaže bit „regulace probíhá“ a nastaví značku pro návrat. `BFD6` posune živý člen `E130` o aktuální `E134` směrem k `0x8000` s omezením na neutrálu. Je-li aktivní také `FD12.5`, větev `B682–B692` nastaví `E130` i `E1B2` rovnou na `0x8000`. Související větve kolem stavů odvětrání nádobky `FD38/FD3A` mohou na `B642/B672` vrátit nulu dřív, takže předchozí E130 i diagnostický bit mohou daný průchod zůstat. Nulový návrat je jistý signál o vynechání živého kroku. Okamžité chování diagnostického bitu závisí na větvi.
- Pokud proběhla běžná větev `B676`, po uvolnění pozastavujících podmínek `B6A4–B6B2` nastaví `F6E4=40` a `FD3C.4`. `F6E4` je index 3 v bance `F6DE`; `185D0 → B9EA` maže `FD3C.4`. Brána `B6C2` brání obnovení regulace po dobu 40 kroků banky po 2500 počtech T8, nominálně **0,40 s**. Platí také zbývající podmínky, včetně `E24E>16` (první pásmo **544 ot/min**), připravenosti `FD0E.5` a při úvodním povolení `FD10.0=0` ostrého `E253>E2A8` nebo `E253>E2A9` podle `FD12.2`. Dřívější brány `B4C8–B538` mohou regulaci zablokovat samostatně, např. `FD12.0/1`, `FD16.3` nebo kombinace stavů kontroly sondy. [Základ časovačů](../RE_2026-11-04/software_timers.md)

### Tlak a otáčky v regulaci a v adaptaci

`BC4C` indexuje **rychlost živé korekce** podle `E002` a absolutního MAP `E258`. `BF26` pak měří změnu od posledního uloženého vzorku. Příznak `FD10.10` nastaví, jen když `abs(ΔE258)<40` raw (**<20 kPa**) a `abs(ΔE002)<250 ot/min`. Rovnost v obou případech tuto podmínku nesplní. `BF54–BF6A` při nesplnění obnoví uloženou referenci. To je jiná podmínka než kvalifikace plného zatížení.

`C12A` řeší **dlouhodobou adaptaci** po povoleném živém kroku. Vedle příznaků z `C132–C202` musí být MAP **<120 kPa**, `E002<6000`, voda `E253>157` (na kroku po 0,75 °C poprvé **70,5 °C**) a nasávaný vzduch `E254<184` (hranice **90 °C**). Při splnění a vyhodnocení interního čítače vybere následující oblast. [Škály otáček, teplot a tlaku](../RE_2026-11-03/diagnostic_value_chain.md)

| Stav | Následek na `C27E–C316` |
|---|---|
| MAP **>70 kPa** nebo otáčky **>1600** | `B8A0` může upravit násobnou adaptaci `E142` a omezí ji do ROM mezí `0x6666–0xA666`. |
| MAP **<55 kPa** současně s otáčkami **<1400** | `B854` může přes `B7BC` upravit aditivní adaptaci `E13A`. |
| Zbývající kombinace mezi uvedenými oblastmi | `C2FA` ukončí tento adaptivní krok. Samotné překročení hranice oblasti nepozastavuje živou regulaci. |
| Selže vnější číselná brána při `C186–C1B2` nebo další vybrané stavy | `C300` vynuluje čítač a stavové příznaky. Na odlišných resetovacích větvích `B568` a `C318` se obě naučené složky mohou vrátit k `0x8000`. |

`B870` a `B91A` jsou nepřímé zápisy do `E12A+0x10` a `E12A+0x18`, tedy do E13A a E142. Tím se doplňuje dřívější evidence z načtení uložené adaptace. Diagnostické hodnoty `E1BC/E1C2` jsou jejich snímky z `C3CC–C3F0`. [Původní audit uloženého stavu a výstupu](../RE_2026-11-04/fuel_base_scale_source_probe.md) · [Diagnostická skupina 011](../RE_2026-11-04/diagnostic_extended_signals.md)

## Co se promítá do dávky

1. **Základ v běžné větvi** je `11EAC`, matice RPM × absolutní MAP. Tlak tedy ovlivňuje dávku i při plném zatížení. Ve 50.TUN je 36 buněk v bloku **3168–5856 ot/min × 74–104 kPa** vyšších o 26 až 239 počtů T1 při neutrálním referenčním výpočtu. [Rozbor 50.TUN](../RE_2026-11-05/50TUN_rozbor.md)
2. **Přídavek plného zatížení** dává interpolující `10C50`. Na `4266–4284` je cíl `E0FE=16×v` s příznakem a nula bez něj. Rampa `4286–42D2` postupuje **o 82 raw v obou směrech na průchod** k cíli. Ze stavu nula trvá dosažení neměnného cíle 368 sériově pět provedení rampy, cíle 496 při maximu 50.TUN sedm. Při `FD16&7 = 1` nebo `2` se tento blok obchází a samotný průchod E0FE neaktualizuje. Pro spotřebitele při `FD12.1=0`, `FD2E.1=0` jde `E0FE>>1` na `45A2–45B0` do čitatele `E0EC/2048`. Po ustálení to je `v/256`, sériově **+8,984375 procentního bodu** do násobitele (`v=23`). 50.TUN má první zvýšený uzel na **2240 ot/min** a maximum `v=31`, tedy **+12,109375 bodu**. Rozdíl **3,125 bodu** je rozdílem tohoto členu. Při `FD2E.1=1` spotřebitel místo něho vybírá podepsaný člen `10D6B`. [Složení E0EC a přepočet](../RE_2026-11-04/fuel_factor_paths.md)
3. **Lambda korekce a adaptace** zůstávají součástí výpočtu. `B92C` kombinuje `E130` s `E1B2` na `E146=sat_u16(E1B2+E130−0x8000)`. Při teplotě `E253>=157` je `E144=(E142>>4)+(E146>>4)`. Za studena se před posunem utlumí odchylka E142 podle `10DA0`. `45B4–45D2` použije `sat_u16(floor(E0F0×E144/4096))` a pak sčítá podepsané `E13E` se saturací. `BDF4` pro nenulové otáčky tvoří E13E ze znaménkové odchylky E13A přes faktor `1400/E002`, s ořezem a pod `E253=157` s koeficientem `10D87`. **Při ustáleném plném zatížení se živý krok vynechá. Dříve naučené E13A a E142 mohou dávku dál ovlivňovat.** [Řetězec dávky a spotřebitel](../RE_2026-11-04/fuel_unit_chain.md)
4. **Rychlé přidání plynu** má samostatný přechodový výpočet. `121D8` porovnává nový a předchozí lookup přes `E106 → E102 → E100`. `45F0–4606` jej sčítá s `E10C` až za násobením. Stejná ustálená klapka a RPM dávají stejný lookup, takže nově spočítané E102 je nula. Zbývající historie a ostatní korekce doběhnou podle svých větví. [Přechodový audit](audit_121d8_a_historie.md)

V běžné větvi `FD12.1=0` se ještě před výběrem zdroje podle `FD2E.1` přidá palivová historie `E0F2` a tlaková korekce `floor(v11448×v112BA/256)/256` do výsledného poměru `E0EC/2048`, pokud výpočet nesaturuje. `11448` používá `E25A` a MAP `E258`. `112BA` váží její příspěvek podle otáček. Tato tlaková korekce se vyhodnotí také při aktivním `FD16.10` v uvedené větvi. [Přesné složení násobitele](../RE_2026-11-04/fuel_factor_paths.md) · [Doložení tlakových os](../RE_2026-12-03/audit_e10c_tlak.md)

## Osm uzavřených tabulek

| Offset | Doložený výstup a výběr |
|---|---|
| `117F0`, `11830` | Dvě 8×8 interpolované u8 matice, osy `10BA4,10914` v ot/min a kPa. Při změně stavu sondy `.10/.11` odečtou (`117F0` při `1/0`) nebo přičtou (`11830` při `0/1`) **8×v** k E130. Znaménko je vzhledem ke stavu v kódu. |
| `11870`, `118B0` | Stejné osy. Při ustáleném dvojbitu `1/1` pro `11870` nebo `0/0` pro `118B0` dávají **2×v** do E134 a zároveň odečtou či přičtou tento krok do E130. `FD36.8` může vynechat větev `11870`; při zvoleném volnoběžném režimu přechází výpočet po doběhnutí čítače `E159` na konstanty `BBBA`. `BEC8` omezuje E130 dolní mezí E136 při odečtu a horní mezí E138 při přičtení. Přes E146, E144 je tento stav násobným vstupem dávky. Hrubý krok `16` word počtů E146 znamená jeden krok Q12 čitatele, pokud nedojde k saturaci. |
| `10D87`, `10DA0` | Interpolované matice 5×5 u8, teplota vody `10693` a znaménkově posunutý stav E13A (`10A12`) nebo E142 (`10A1E`). Při `E253<157` vytvoří E160 a E15F na `1591C/15934`. Obě mají všech 25 buněk `255`, takže odchylku od `0x8000` násobí `255/256` s uříznutím směrem k nule před aditivní (`BDF4`) nebo násobnou (`B1FE`) větví dávky. |
| `11908`, `1190E` | Šestibodové diskrétní u8 křivky `1091D` podle E284, snímku E253 z `73FC`. Na `7442/745A` nastaví E2A8/E2A9. Při úvodním povolení `B6CA–B6E4` se porovnává **aktuální** teplota s vybraným prahem a rovnost neprojde. Obě křivky dávají stejný práh 91 při `88<=E284<184`, jinak 104. První vyhovující aktuální teploty jsou **21 °C** nebo **30,75 °C**. `BA54` používá E2A8 i v samostatné kontrole sondy. |

## Obrazy a meze důkazu

- `CAB8–CC0C`, obsluha sondy a regulace `B006–C39E`, diagnostický výběr i osm nově uzavřených tabulek jsou v prověřených rozsazích shodné ve všech čtyřech obrazech. Ze zde porovnaných hlavních tabulek se v 50.TUN mění `10C50` a `11EAC`. Klimatizační obraz mění `1020E` z 20 na 40 ot/min. `9AF0–9AFA` ho v jedné větvi přidá ke sledovanému minimu E0D6 před nastavením `FD2E.1`. Tím může změnit volbu spotřebitele přídavku. Práh klapky i samotná brána lambda na `B5FE` se mezi obrazy shodují. [Rozpis skalárů klimatizačního obrazu](../RE_2026-11-05/ac_scalar_differences.md)
- Vlastní `4326` přímo obsahuje cíl a rampu `4244–42D2`, odběr a samotné lambda členy `456C–45FE`. Volba jiných větví okolo `4200–423F`, začátek tlakové korekce `4508–453F`, zápis E102 s operandem v `4E00–4E01` a konečný součet `4600–4607` používají úplné referenční obrazy. Součty rozdílných bajtů a jejich adresy jsou v raw auditu.
- `10DE1` má doložené napěťové uzly a odpočet akumulátoru podmínek připravenosti sondy v `B246`, včetně alternativy s `F740>>8`. V inventáři zůstává částečně podložená pro převod akumulace na dobu zahřívání v provozu. Dump nedodává provozní čas do sepnutí plného zatížení, skutečnou λ/AFR, průtok vstřikovačů ani odezvu motoru na silnici.

[Reprodukční skript a hraniční případy](../../04_Skripty/verify_full_load_lambda_2026_12_04.py). Model kontroluje hranice `CAB8`, číselné větve `C12A`, obě zahřívací křivky, rampu `E0FE` a znaménkový přepočet studených korekcí. Jde o výpočty a porovnání ROM, bez provozního měření.
