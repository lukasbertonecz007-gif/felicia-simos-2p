# Audit palivových a vstřikovacích lookupů Simos 2P

3. 12. 2026. Cíl je vlastní sériový obraz 5WP4326. Struktura tabulek se čte z jeho dumpu, úplnější instrukční cesty se podle potřeby potvrzují na OK4326. Výraz „plně doloženo“ níže znamená úplný softwarový výpočet v uvedené větvi. Nepopisuje žádný nezměřený stav motoru ani konečný poměr směsi.


Navazující společný audit uzavírá jednotku tlakové osy u 11448 a její otáčkové váhy 112BA. V palivové větvi také popisuje přesný náběh, doběh a výběr čtyř křivek 125AA–125DA. U 125DA je otevřený původ aktivačního bitu v sériové konfiguraci. [Nové důkazy E10C a E25A](audit_e10c_tlak.md)

## Kritéria

Pro plně doloženou tabulku musí mít ověřené raw bajty správný obraz a hranice; známé rozměry, uložení buněk, osy i měřítka jejich vstupů; přímého volajícího a helper pro výběr/interpolaci; přesnou celočíselnou transformaci výstupu a známé jednotky navazující veličiny; a přesně popsanou podmínku výběru plus další korekce a saturace až k nejbližšímu výstupu vstřiku nebo časovače. Výsledek smí být podmíněn konkrétní softwarovou referencí, pokud je tato podmínka výslovná.

Rozlišuji **plně doložený výpočet v určené větvi**, **částečně doloženou palivovou korekci** a **plně doloženou režimovou bránu**. V poslední skupině tabulka neudává dávku paliva, jen určuje, kdy firmware může zapnout větev. Mapa je pouze „kandidát“ na palivovou/lambda funkci, pokud její výsledek nelze propojit s E0E6/E0E8 ani s doloženým palivovým faktorem.

## Počty při přísném softwarovém kritériu

Tento dílčí přehled popisuje hlavní palivovou mapu, její korekce, režimovou bránu a čtyři další lookupy v cestě E10C. Společný součet a úplnější seznam kandidátů vede [konsolidovaný inventář](prehled_inventury.md).

| Offset | Rozměr a forma | Vstupy | Doložený výstup a kódová cesta | Výběr, korekce a stav |
|---|---|---|---|---|
| `11EAC` | 16×16, u16LE bilineárně | E002 `[448…5856] RPM`; E258 `[14…104 kPa abs]` | 4110 volá C42C. Výsledek jde do E0EE, následuje E291/128 do E0F0, poté E144/4096, offsety, efektivní E0EC/2048, F69C/128, korekce a mez 288. Výstup E0E8 přímo vstupuje do T1 compare cesty. | **Plně doloženo pro neutrální referenci** z `fuel_factor_paths.md`. Přesná rovnost buňky s E0E8 platí při vyjmenovaných neutrálních koeficientech pro všech 256 buněk. V běhu se uplatňují ostatní členy. |
| `11052` | 8×u8 interpolovaně | E252 napětí, osa `105EC` raw `[49…153]` = 4,9–15,3 V | C264/C3A8 na 43DE–43F6 a 7C54–7C6F. Výsledek `v<<3` = F746. F742 = sat(E0E8+F746), potom T1+F742 do CC0/CC3. | **Plně doloženo jako napěťový přídavek T1** v obou zachovaných volajících větvích. Při 13,8 V je 18×8=144 counts, nominálně 0,576 ms při 4 µs/count. Nominální čas není měření. |
| `10C50` | 16×u8 interpolovaně | E002 RPM `[448…5856]` | Lookup `v` vstupuje do rampového cíle E0FE=16×v. Po ustálení a při FD2E.1=0 přispěje `v/256` do násobitele G/2048. | **Plně doloženo jako ustálený podmíněný příspěvek** při větvi FD12.1=0, FD2E.1=0, FD16.10 nastavuje rampu. Stock v=23 dává 8,984375 procentního bodu. V 50.TUN je maximum31 =12,109375 bodu. Před ustálením výsledek rampy za cílem zaostává. |
| `11E9C` | 8×u16LE interpolovaně | E253 coolant raw `[24…211]`, diagnosticky −30 až 110,25 °C | Caller 43BE–43DA načte interpolovaný word, vynásobí E285×F69C a přes C0DE uloží do E0E6. E0E6 pokračuje do společné korekční cesty a T1 compare. | **Plně doložena jen tato softwarová alternativa**, včetně větve FD36.5, výběru E285 a dalších koeficientů. Buňka není přímo konečná doba. |
| `11E9C` | 8×u16LE interpolovaně | E253 coolant raw `[24…211]`, diagnosticky −30 až 110,25 °C | Caller 43BE–43DA čte tabulku do C3C4, násobí výsledek zvoleným E285 a F69C a přes C0DE ukládá E0E6. E0E6 pokračuje do společné injektorové/časovačové korekční cesty. | **Plně doložena jen tato softwarová alternativa**, včetně větve FD36.5, výběru E285 a dalších koeficientů. Buňka není přímo konečná doba. |
| `10CE0` | 16×u8 diskrétně | E002 RPM a E275 úhel klapky | CAB8/C50A vybírá práh `raw×0,5°`. Pod 5216 RPM je 74,5°, od 5216 RPM 72°. | **Plně doložená režimová brána**, nikoli mapa dávky. Vstup do palivové korekce vyžaduje navíc nejméně 30 °C, příslušné stavové bity a softwarový timer. Podrobnosti jsou v `software_timers.md`. |
| `112BA` | 8×u8 interpolovaně | E24E RPM/32 | Společně s `11448`: `q=floor(v×r/256)`; do G/2048 vstupuje korekce q/256. | **Plně doložená otáčková váha.** Větev FD12.1=0, Q8 výpočet a vazba na 11448. Nově je doložena i společná tlaková škála obou os 11448. |
| `11448` | 8×8 u8 bilineárně | E25A a E258, absolutní tlak raw×0,5 kPa | 4508–4524 načte E25A/E258, vrátí v do q a spojuje se s r z 112BA. | **Plně doloženo ve zde uvedené softwarové větvi.** E25A je vypočtená tlaková reference ve stejné škále jako E258. Nulové buňky nulují tento člen. |
| `1104A` | 8×u8 interpolovaně | E254 teplota nasávaného vzduchu raw `[37…171]`, škála 0,75×raw−48 °C | 4132–4148: výsledek se zvýší o 128 a vstupuje do C106 pro přípravu E122/E291. | **Částečná korekce.** Uzel a aritmetika jsou známy; E122 vzniká spojením více vstupů. Je to pomocný koeficient, ne samostatné procento dávky. |
| `114D4` | 8×8 u8 bilineárně | E1EE raw; E28D = abs(E253−E254) | 414C–418A. Výstup násobený výsledkem 1104A tvoří část E122. Ten vstupuje do `E291=min(255,floor(256×455/(2×(E122+364)))`; dále `E0F0=floor(E0EE×E291/128)`. | **Částečná korekce.** Výpočet a role v palivovém faktoru jsou dohledané. E1EE nemá přiřazenou vnější jednotku a rozdíl E253−E254 je v zakódovaných bitech, ne garantovaný rozdíl °C. Volání leží ve větvi FD36.0=0 a FD12.1=0. |
| `10C33` | 16×u8 interpolovaně | F7AE ADC: `(F7AE & 0x3FF)>>2`; osa `105F5` raw `[4…232]` | 15360–15372 převádí vzorek do E254. Poté E254 řídí validity/fallback větve. E254 se používá v korekci přes 1104A a 114D4. | **Částečný senzorový vstup.** Převodní lookup je identifikován. Elektrická identita ADC vstupu i úplná oblast platných hodnot proti fallback větvím nejsou nezávisle potvrzeny na desce/měřením. |
| `10E7C` | 16×u8 interpolovaně | F7B0 ADC: `F7B0 & 0x3FF`; osa `10A52` raw `[26…972]` | 15442–15454 převádí vzorek do E253, následně proběhnou kontrolní a náhradní větve. E253 je coolant signál použitý v palivových a teplotních korekcích. | **Částečný senzorový vstup.** Výpočet přes pole je doložen. Elektrický pin a vztah ADC čísla k fyzickému napětí snímače nejsou z této tabulky určeny. |
| `12498` | 10×10 u16LE bilineárně | E0F4 čítač `[0,1,2,3,4,5,7,9,11,13]`; E253 coolant raw `[21…211]` | 444E–4472 vybírá buňku C42C jako `12498+2×(index_E0F4×10+index_E253)` do E0F8. E0F8 se násobí E286×E285, škáluje F69C, přičte 2048 a násobí E0F0 do E0E6. | **Částečná korekce.** Matice, pořadí os a navazující vzorec jsou potvrzené. Fyzický význam kroku E0F4 a aktivní runtime stavy nejsou měřené. Čtyři buňky při řádku E0F4=20 se liší v AC4329. |

### Palivová historie, zpoždění a režimové řízení

`10D31` je čtyřbodový RPM timer. Raw se násobí čtyřmi, software odpočítává po 2500 počtech T8 a callback nastaví FD30.0. Jeho fyzický účel není přiřazený, takže není započítán jako prokázaná změna dávky. `10C28` je RPM limit pro polohu klapky. `10D55` coolant-indexed threshold F68B vede k porovnání RPM a timeru. Obě tabulky jsou motorové režimové meze, nikoli výpočet palivového množství.

## Čtyři lookupy u konce CRC oblasti

V úplném výpisu OK4326 se vyskytují přímá volání C53E s ukazateli `25AA`, `25BA`, `25CA` a `25DA` na `4930`, `4A24`, `49EC` a `48CC/49CE`. Při normálním DPP0=4 odpovídají 16bytovým polím `125AA–125B9`, `125BA–125C9`, `125CA–125D9` a `125DA–125E9`. C53E vybírá u16 položku podle diskrétního indexu F66F. Osa u `10713` obsahuje count 8 a coolant uzly `24,44,64,91,117,144,177,211`. Všechna čtyři datová pole a osa jsou v own/OK/AC shodné. Rozsah končí těsně před CRC wordem `125EA–125EB`.

Kód používá vrácené hodnoty k aktualizaci E10C a E10E podle stavů FD36.4, FD1A.2, FD32.2 a FD12.3. Na 48D0/4902/4934 přičítá výsledek k E10C pomocí BEEC a odečítá E10E. V aktivační větvi 49D2/49F0/4A0E/4A28 se použije BF16(E108, lookup). Nejprve se testuje FD1A.2 pro 125DA, pak FD32.2 pro 125CA a FD12.3 pro 125AA. Výchozí aktivační větev 125BA zapíše i E10E a nastaví FD36.4. Na 45F0–4606 provede firmware saturovaný podepsaný součet E100 a E10C přes BEEC a výsledek přičte k E0E6 pomocí BF46. Tím je doložena vazba všech čtyř křivek na výpočet vstřiku. Fyzický význam všech stavových bitů zůstává otevřený.

| Offset | u16LE hodnoty podle E253 raw `24/44/64/91/117/144/177/211` |
|---|---|
| `125AA` | 496, 496, 256, 40, 0, 0, 0, 0 |
| `125BA` | 978, 645, 312, 40, 0, 0, 0, 0 |
| `125CA` | 496, 496, 256, 40, 0, 0, 0, 0 |
| `125DA` | 234, 215, 198, 112, 61, 14, 5, 0 |

Instrukční spotřebitelé jsou z úplného OK4326/AC4329, protože vlastní 4326 obsahuje mezery FF v kódu. Zdrojová data tabulek jsou na těchto pozicích ověřena ve vlastním obrazu.

## Lambda

Navazující průchod propojil vzorek sondy F7AA přes událost `0E` s živým regulátorem E130 a nepřímými zápisy naučených členů E13A/E142. Čtyři matice jeho přírůstků používají otáčky a absolutní MAP. Ze skupiny 011 lze číst diagnostické snímky naučených složek. Samostatnou palivovou váhu E291 tvoří E254/E28D/E1EE a ROM. [Nový audit lambda regulace a plného zatížení](../RE_2026-12-04/audit_plne_zatizeni_lambda.md)

## Meze závěru

Absolutní dávka v mg, skutečný finální čas vstřiku za běhu a lambda změna nejsou z těchto dumpů měřitelné. 11EAC lze v neutrálním referenčním stavu přesně mapovat na T1 counts. Při 4 µs/count jsou časy nominální. Jednotky E25A, E1EE, E28D, E0F4 a E0F8 zůstávají částečně v interní raw doméně. U 10D31 není znám fyzický význam FD30.0. Řídicí jednotka vlastního 4326 má navíc dolní FF mezery, proto se některé cesty dokazují z úplného OK4326. Výčet 67 původních objektů je v [katalogu](../RE_2026-11-04/combined_lookup_objects.json); čtyři nové kandidáty `125AA–125E9` jsme v tomto auditu vyčíslili samostatně.

## Evidence a reprodukce

- [Hlavní výpočet E0EE–E0E8](../RE_2026-11-04/fuel_unit_chain.md) a [neutrální referenční stav](../RE_2026-11-04/fuel_factor_paths.md)
- [Napěťový přídavek 11052](../RE_2026-11-04/injection_timer_domain.md)
- [Pomocné fuel vstupy a E291](../RE_2026-11-03/aux_corrections.md)
- [Tlak, RPM váha a 10C50](../RE_2026-11-04/fuel_factor_paths.md)
- [Druhá matice 12498 a varianty](../RE_2026-11-05/ac_lookup_paths.md)
- [Raw RAM/ROM kontroly 4326, 4329 a 5WP4352](../RE_2026-11-05/50TUN_three_way_diff.csv)
- [Read-only spotřebitelský výpis](../RE_2026-11-04/fuel_factor_probe/targeted_listing.tsv)
