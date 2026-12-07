# Opravená sonda zdrojů E142/E146 a měřítka tabulky 11EAC

Datum: 4. 11. 2026. Offline statická kontrola úplné reference OK4326 a odpovídajících raw oblastí v own 5WP4326 a AC4329. BIN nebyl změněn, hardware nebyl použit a Ghidra databáze nebyla otevřena ani upravena.

## Závěr

Předchozí čtení `0x0222..0x0224` jako tří bezprostředních čísel bylo chybné. Instrukce na `0xDAC2` a `0xDACC` používají **přímé paměťové operandy**, které při běžném `DPP0=4` ukazují do ROM. Obsah těchto slov je `0x6666` a `0xA666`; validní dynamický zdroj E142 proto leží včetně mezí v rozsahu `0x6666..0xA666`, nikoli `0x0222..0x0224`.

To opravuje rozsah zdroje E142, ale neprokazuje fyzickou jednotku buňky 11EAC. Teplotní koeficienty, dynamická normalizace, offsety a clampy dokazují, že tabulková buňka není ve všech stavech totožná s výslednou diagnostickou hodnotou. Bezrozměrné násobitele **neprokazují**, že základní doména buňky nemůže být už sama časová, například s nominálním krokem 4 µs. Takové základní měřítko zatím nemá nezávislou fyzickou kotvu.

**Doplnění4.–5.11.:** nové sledování odlišuje počáteční E0EC od efektivního násobitele. V cestěFD12.1=0 se počáteční4096 na4552 půlí; bez přídavků tak vznikne efektivní2048 a jednotkový převod, nikoli dvojnásobek. Při neutrálních E291/E144/F69C, nulových offsetech a neaktivním clampu je přírůstek výsledku E0EE o1 přesně jeden početT1 (nominálně4µs při takovém kroku). Osm mikrosekund by při stejném nominálním taktu odpovídalo efektivnímuG=4096 **u spotřebitele45E0**, nikoli samotnému setupu4096. Jednotlivá buňka má navíc interpolační váhu. [Nový úplný referenční řetězec](fuel_factor_paths.md).

## Přímé křížové kontroly operandů DA80

V souboru `08_Nastroje/RE_2026-10-22/c166-dis-binary/c166_is.txt` dekodér ISA rozlišuje pro `CMP Rw,operand16` opcode `0x46` jako `cdata16` (immediate) a opcode `0x42` jako `cmem` (přímá paměť). Kód DA80 používá `0x42`; operand tedy není immediate. Raw porovnání s `CMP R4,#0x8000` má naopak opcode `0x46`, což potvrzuje rozdíl i v témže obrazu.

| Adresa | Raw bajty | Dekódování podle formátu ISA | ROM word při DPP0=4 |
|---:|---|---|---:|
| `0xDA9C` | `42 F4 20 02` | `CMP R4,mem[0x0220]` | `ROM[0x10220]=0x7FA2` |
| `0xDAA6` | `42 F4 1E 02` | `CMP R4,mem[0x021E]` | `ROM[0x1021E]=0x805E` |
| `0xDAC2` | `42 F4 24 02` | `CMP R4,mem[0x0224]` | `ROM[0x10224]=0x6666` |
| `0xDACC` | `42 F4 22 02` | `CMP R4,mem[0x0222]` | `ROM[0x10222]=0xA666` |
| Immediate contrast | `46 F4 00 80` | `CMP R4,#0x8000` | immediate, no ROM read |

Při běžném `DPP0=4` platí mapování souborový offset `0x10000 + logická adresa`. Startupové nastavení `DPP0=4` je doloženo v [dpp_context_audit.md](dpp_context_audit.md); přenos do každé alternativní větve ani fyzické mapování sběrnice tím nejsou prohlášeny za invariant.

### Přesná rozhodovací větev

`DA80` zavolá `DF6A(E604,4)`. Helper čte čtyři již existující bajty `E604..E607`, sečte je a přičte 1; výsledek porovná s wordem `E608`. Neshoda, případně byte `0x0149==1`, vede na `DAE6`, kde se E13A i E142 nastaví na `0x8000`. Volající `DDBA` skládá tuto RAM kontrolní oblast z `E13A` a `E142` do `E604`/`E606` a ukládá checksum do `E608`; zde se netvrdí, že oblast sama je fyzická NVRAM.

Při průchodu těmito kontrolami kód ověřuje E604 proti ROM slovům na `0x0220` a `0x021E`: carry při `E604 < 0x7FA2` a `CC_UGT` při `E604 > 0x805E` přesměrují E13A na `0x8000`. Přijatý interval je tedy včetně mezí `0x7FA2..0x805E`.

Samostatně se E606 porovná s `ROM[0x0224]=0x6666` a `ROM[0x0222]=0xA666`. Carry při `E606 < 0x6666` nebo `CC_UGT` při `E606 > 0xA666` vede na `DADC`, kde se E142 nastaví na `0x8000`. Jinak se na `DAD6` zapíše `E142=E606`. Přijatý interval je včetně mezí `0x6666..0xA666`. E604 a E606 nejsou zde pojmenovány jako fyzické signály.

### Oprava bitové brány

Raw bajty na `0x8E38` jsou `9A 03 31 80`; starý Perl výpis tiskne `JNB DPP3.8`. Operand má nízký bitový offset `Q=0x03`. Podle lokální erraty pro adresování C166 bitů se offsety `0x00..0x7F` mapují do RAM jako `FD00 + 2×Q`; zde tedy jde o bit `FD06.8`, nikoli `DPP3.8`. Při jeho nastavení větev pokračuje přes `0x8E64` do `DA80`; při nulovém bitu skáče na `0x8E9E`.

## Inicializace a zápisy E142/E146

- `B006` inicializuje `E1B2=0x8000`, `E146=0x8000` a `E130=0x8000`. `E142=0x8000` zapisuje jen v případě, že nízký bitový operand `0x14.15` je clear; podle pravidla pro nízké bitoffy jde o RAM bit `FD28.15`, ne o SFR pojmenovaný `0x14`. `B006` má volání na `0x7300`, `0x7466` a `0x8DAE`.
- Při validním průchodu `DA80` se E142 může změnit z `0x8000` na raw E606 v opraveném intervalu; při selhání validace nebo rozsahu se vrací na `0x8000`.
- V cestě, kde `B0CA` nastaví `R9=E12A`, instrukce `B1C4–B1D0` vypočte výsledek `B92C(E130,E1B2)` a uloží jej do `E12A+0x1C`, tedy E146. E130 a E1B2 mají runtime zapisující cesty; jejich inicializace na `0x8000` proto nedokazuje trvalou hodnotu E146. Cesta s nastaveným `FD3C.A` přeskočí přiřazení `R9=E12A`, takže tato interpretace offsetů platí jen pro větev s tímto ukazatelem.
- Teplá větev `B1EA–B1F8` vytvoří `E144=(u16(E142)>>4)+(u16(E146)>>4)`. Pokud oba vstupy zůstanou `0x8000`, vyjde přesně `E144=0x1000` (jednotkový Q12 faktor). Zápisy výše znamenají, že tato hodnota není obecně zaručená. Studená větev upravuje první člen podle `E15F` a používá stejný druhý člen.

## E13A→E13E: pevný bod převodu a jeho mez

Kód skupiny 000 na `0x194E2–0x1950A` vytvoří `E67F=floor(abs(E13A−0x8000)/2)`, omezené na byte. Při přijatém E13A rozsahu `0x7FA2..0x805E` je odchylka nejvýše 94, takže tato větev zobrazí nejvýše 47. Manuál na straně 01-20, pole 6 skupiny 000, uvádí zobrazenou hodnotu `0–63` odpovídající `+0,5 ms`; hodnota 47 sama neurčuje, kolik milisekund přesně zobrazuje.

V teplé větvi `BDF4` se podepsaná odchylka `E13A−0x8000` převede přes `C160` do `E13E`. Dřívější čtení operandů `0x0210` jako immediate `528` bylo chybné: instrukce `F2 FD 10 02` je `MOV R13,mem[0x0210]`; v lokálním ISA dekodéru se opcode `F2` mapuje na `cmem`, zatímco immediate MOV používá opcode `E6` a `cdata16`. Při běžném `DPP0=4` je `ROM[0x10210]=0x0578=1400`. V teplé větvi tedy před ořezem platí `E13E=sign(dev)*floor(abs(dev)*1400/E002)`. Cold větev nejprve upraví `dev` podle bajtu `[R8+0x36]` a následně použije stejnou ROM-derived škálu.

| Adresa | Raw bajty | Operand / obsah při DPP0=4 |
|---:|---|---|
| `0xBE06` | `43 F8 16 01` | `CMPB RL4,mem[0x0116]`; ROM byte `0x9D=157` |
| `0xBE32` / `0xBE66` | `F2 FD 10 02` | `MOV R13,mem[0x0210]`; ROM word `0x0578=1400` |
| `0xBE9E` | `42 F7 10 02` | `CMP R7,mem[0x0210]`; stejný word `1400` |
| `0xBE40` / `0xBE50` / `0xBE74` / `0xBE84` | `F2 F4 FE 01` | `MOV R4,mem[0x01FE]`; ROM word `0xC000`, pak `ADD R4,#0x8000` |
| `0xBEA8` | `F2 FD 20 02` | `MOV R13,mem[0x0220]`; ROM word `0x7FA2`, pak `ADD R13,#0x8000` |
| `0xBEB0` | `F2 FE 1E 02` | `MOV R14,mem[0x021E]`; ROM word `0x805E`, pak `ADD R14,#0x8000` |

Každé další ROM číslo v této větvi je také paměťový operand, ne immediate: `CMPB E253,mem[0x0116]` používá byte `ROM[0x10116]=0x9D=157`; `MOV R4,mem[0x01FE]` používá word `ROM[0x101FE]=0xC000`, po následném `+0x8000` vytváří ořezovou mez `0x4000` v modulo-16bit aritmetice. Pokud je RAM bit `FD28.15` set a `E002 < ROM[0x0210]=1400`, větev volá `C1D0` a ořízne E13E na meze `ROM[0x0220]+0x8000=0xFFA2` (signed −94) a `ROM[0x021E]+0x8000=0x005E` (signed +94). Při `E002=760..820` a maximální odchylce 94 je před tímto volitelným ořezem `|E13E|=160..173`; při aktivním C1D0 je `|E13E|≤94`.

Doplnění po dohledání SHR na4552: při neutrálním setupu4096 vzniká efektivníG=2048, takže E13E v této fázi přispívá přímo160–173počty, případně nejvýše94počty po C1D0. Při nominálních4µs/count jde o0,640–0,692ms, případně0,376ms. Dřívější dvojnásobný příklad platil jen pro efektivníG=4096 až u spotřebitele, nikoli pro samotný počáteční setup4096.

Při warm větvi a E002=1400 vrací přepočet přesně původní odchylkuE13A−0x8000; ROM10210=1400 je tedy softwarová otáčková reference této aditivní korekce. Diagnostický byte je polovinou absolutní odchylky. To je konzistentní s nominální časovou doménou a dříve uvedenými servisními rozsahy, ale není to elektrické měření hodin. Přesný neutrální převod hlavní tabulky nově dokládá [samostatný referenční audit](fuel_factor_paths.md).

## Hranice fyzikální interpretace

Další nezávislý průchod už spojil E0E8 přímo s počty časovače T1 přes F742 a CC3/CC0. [Přesný časovačový důkaz](injection_timer_domain.md) je silnější než samotný diagnostický popisek; níže popsanou nejednoznačnost samostatné základní jednotky11EAC ale neodstraňuje.

E0E8 je diagnostický výstup odvozený z pozdějšího výpočtu. Manuálové body pro diagnostickou dobu odpovídají přibližně 4 µs na raw krok E0E8, ale tato kotva sama neurčuje rozlišení základní tabulky. Změna bezrozměrného gainu může změnit poměr buňka→E0E8 a přitom tabulka stále může být vyjádřena v základním časovém ticku. Proto není doloženo ani přímé `11EAC = E0E8`, ani to, že raw buňka nemůže představovat základní pulse-width tick.

Pro potvrzení pojmenované fyzické jednotky buňky je potřeba nezávisle ukotvit základní hodnotu nebo časovací tick, případně doložit pevné runtime faktory pro konkrétní stav. Tato sonda takové měření ani runtime stav nepředkládá.

## Kontrolní zdroje a hashe

Root kontrola znovu porovnala všechny uvedené ROM hodnoty a sedm klíčových instrukčních kotev ve třech obrazech: [42 raw kontrol a lokální neutrální aritmetika](fuel_source_record_checks.json). Hashe analytických poznámek v tabulce níže zachycují okamžik této sondy; tyto poznámky se mohou dále doplňovat. BINy se při kontrole nezměnily.

Vstupní kódové bajty DA80/8E38/BDF4 a ROM data na `0x10116`, `0x101FE`, `0x10210` a `0x1021E..0x10224` byly ověřeny jako shodné ve všech třech obrazech. Vstupy jsou pouze čtené.

| Soubor | SHA-256 |
|---|---|
| `01_Originalni_dumpy/AM27C010@PLCC32(0).BIN` (own 5WP4326) | `67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06` |
| `02_Stazene_podklady/OKSkodn___S.4326` (OK4326 reference) | `c852f0d413a6c8b5bdb2dda33b7c1fd7010ce78a486fbec67e8ca70bec179fa7` |
| `01_Originalni_dumpy/AM27C010@PLCC32(1.3MPI 50kw)(klimatizace)(5WP4329 06)(047 906 030 N)(Benzin SIMONS2.3D.BIN` (AC4329) | `5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056` |
| `03_Analyzy/RE_2026-10-22/disassembly/OK4326.disassembly.txt` | `236e373352986ac63dfd93b5508ae022d7ce9ee8229144b440627b7b9c1fb2c0` |
| `08_Nastroje/RE_2026-10-22/c166-dis-binary/c166_is.txt` | `552b125f121fac08439d6b76ba00ffdd6f7a020edf7f964be29fd12b82d2b9af` |
| `03_Analyzy/RE_2026-11-04/dpp_context_audit.md` | `a2a4080b4ca418e7bb40d259ffb91aa40b2acbabca705ff62e30f4f7e042a30f` |
| `03_Analyzy/RE_2026-11-04/fuel_unit_chain.md` (context for downstream Q scales) | `dfd51c9883bf3caea6b2a8902962b780e1223940a0cfd62a03fbf64ec87edb71` |
| `03_Analyzy/RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md` | `1174bcd476e73d496ba5a607155b78e6b3bc253fc21c8021944a0eab8cf43853` |
| `03_Analyzy/RE_2026-11-03/rpm_chain.md` | `6a04ec4595ed5e2bbf883a8d94e1762774ee05cc0be2c5178ad06696a74b780c` |
| `03_Analyzy/RE_2026-11-03/diagnostic_value_chain.md` | `4cdfaaf358ddb229cf9bde147a66082b6adc5f11b5e5e6868a976b3e3e8d3648` |
| `03_Analyzy/RE_2026-11-03/manual_pages/groups-26.png` | `6b59df28243213f9821ad485a73565f9c8def4e21bd9717fb6c9bbc61163bbb3` |

Raw reference anchors: `0xDA80–0xDAF2` for checksum validation and E142 writes; `0xDF6A–0xDF82` for checksum calculation; `0xDDBA–0xDDD8` for E604/E606/E608 record formation; `0xB006–0xB09A` for initialization; `0xB0CA–0xB220` for the pointer-dependent E144 writer; `0xBDF4–0xBEC0` for E13E; `0x194E2–0x1950A` for E67F; `0x8E38–0x8E68` for the guarded caller. The complete reference addresses these routines; the own image has documented FF blocks elsewhere in the fuel consumer path.
