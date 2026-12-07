# Regulace klepání za ustáleného zatížení

4. 12. 2026. **158 ze 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové funkce.** Přibylo 19 tabulek. Audit sleduje měřicí okno, nastavení čipu HIP9010, digitální práh, změnu povelu zážehu a uvolnění korekce. [Inventura](../RE_2026-12-03/prehled_inventury.md) · [Osy, všechny buňky, rozdíly a instrukční kotvy](klepani_ustalene_raw.json)

## Jak ECU vybere otáčky, zatížení a měřicí slot

`87E2` volá `A352`. Do regulace pustí FD28.12. Ve čtyřech obrazech ho na `5E44` povoluje ROM[`1004D`]=0x80. `A2E0–A2EC` inicializuje pracovní otáčky E2E1 z E24E a pracovní tlak E2E2 z E258. `A366–A3BE` je obnovuje, až když absolutní rozdíl dosáhne **2 raw kroků otáček (64 ot/min)** nebo **6 raw kroků tlaku (3 kPa)**. Rovnost obnovu povolí. Při ustálení tak oba indexy mohou držet poslední aktualizovanou hodnotu. Společný práh `1137A`, doložený dříve, určí FD1C.2 podle E2E2 a stavů FD12.0/.1. [Dřívější ověření povolení](audit_zazeh_od_mapy_k_compare.md)

`16E88–16EAA` používá stav F67E=0/1/2/3. Podle tabulky `18128` mu odpovídají výpočetní sloty F680=2/3/0/1. Proto dvojice 0/2 a 1/3 zachovávají paritu, i když jde v obou částech o jiný registr. F67F na `18127` má pro stejné vstupy 1/2/3/0. Diagnostické skupiny 015 a 016 potvrzují, že E2E9–E2EC patří korekcím při klepání. Z dumpu samotného zůstává otevřené přesné přiřazení pořadí jednotlivých válců ve dvojici a fyzická škála raw hodnot. [Škoda Simos 2P, skupiny 015/016](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf#page=29) · [Diagnostický datový tok](../RE_2026-11-04/diagnostic_retard_chain.md)

## Časové okno a parametry HIP9010

Na fotografii jednotky s klimatizací je čitelné označení **HIP9010AB**. Obsah sériových příkazů z firmwaru odpovídá všem pěti formátům datasheetu. Programovaný význam je doložený tímto spojením protokolu a fotografie. Fyzické propojení pinů, režim testovacího vstupu ani takt HIP9010 ve vlastním standardním 4326 nebyly proměřené. Níže uvedené fyzické parametry datasheetu platí nominálně při jeho referenčním taktu 4 MHz. [Označení čipu na PCB](../RE_2026-10-24/pcb_photos/component_roles.md) · [Renesas HIP9010, příkazy a tabulka 2](https://www.renesas.com/en/document/dst/hip9010-datasheet#page=9)

Čtyři matice měřicího okna jsou **16×4 u8, diskrétní**. `A482–A496` připraví E2E1 proti `106EB` a E2E2 proti `1090A`. Osa MAP má uzly **56/68/80/92 kPa**, osa otáček sahá od **512 do 5408 ot/min**. Helper C54A vybírá dolní uzly včetně rovnosti a omezuje na krajní hodnoty.

| Tabulka | Význam na výstupu lookupu | Výběr F67E a RAM cíle |
|---|---|---|
| **115E8** | Začátek okna v krocích měřicího intervalu, všechny hodnoty 3 | 1 → F805, 3 → F803 |
| **11628** | Začátek okna, rozsah 3–4 | 0 → F804, 2 → F806 |
| **11668** | Konec okna, rozsah 6–9 | 1 → F809, 3 → F807 |
| **116A8** | Konec okna, rozsah 6–9 | 0 → F808, 2 → F80A |

`A4AE–A550` vynutí konec vyšší než začátek. Při jeho menší nebo stejné hodnotě uloží začátek+1. Obsluha `3B64–3F00` načte začátek s a rozdíl konec−s. `3F1A–3F90` v běžném rozsahu počítá `q=floor(u32(F7C2:F7C0)/30)`. F7C2:F7C0 je perioda použitá i při převodu otáček. Program odvozuje start compare od CC15 pomocí s×q a délku pomocí `(konec−s)×q` v počtech T1. Větev při přetečení součinu použije 65535. Při zmeškaném termínu může `3F68` okamžitě nastavit P2.12 a vyžádat obsluhu místo čekání na původní compare. Například při periodě 3002 T1 počtů a uzlech s=3 a konec=7 jsou plánované offsety 300 a 700 a délka 400 počtů. Tato čísla popisují relativní programové časování. [Původ periody F7C2:F7C0](../RE_2026-11-03/rpm_chain.md) · [Infineon CAPCOM a instrukce DIVLU](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf) · [Infineon ISA](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf#page=79)

Sousední `A554–A656` vybere další čtyři diskrétní matice se stejnými osami, pak samostatnou frekvenční křivku. Obsluha CC12 sestaví pět bajtů ve F861–F865. `38F4–38FE` spojí každý s maskou a předponou z `180F8` a zapíše do vysílacího registru SSC. `390C–3928` čte odpověď, porovná její komplement s vyslaným bajtem a při shodě pokračuje k dalšímu příkazu. Při chybě opustí tuto výměnu s příznakem poruchy přenosu. [Renesas, formáty pěti příkazů](https://www.renesas.com/en/document/dst/hip9010-datasheet#page=8)

| Tabulka | Formát a výběr | Význam kódu za nominálních podmínek |
|---|---|---|
| **116E8**, **116EC** | 4×u8, diskrétní E2E1 na `1090F`, uzly 256/3008/4704/5888 ot/min. 116E8 pro F67E 1/3, 116EC pro 0/2. | Obě mají [42,52,56,56]. Stejná buňka tvoří frekvenční index F862 i F863, tj. **7,27 / 11,65 / 13,72 / 13,72 kHz** pro referenční i klepací pásmo. |
| **11770**, **117B0** | 16×4 u8, první pro F67E 0/2 do F819/F817, druhá pro 1/3 do F81A/F818. | Dolních 6 bitů F864 volí index útlumu, předpona je 0x80. Rozsah kódů 13–63 u 11770 a 10–63 u 117B0 odpovídá nominálním rozsahům **0,649–0,133** a **0,706–0,133**. |
| **116F0**, **11730** | 16×4 u8, první pro F67E 0/2 do F81D/F81B, druhá pro 1/3 do F81E/F81C. | Dolních 5 bitů F865 volí index integrační časové konstanty, předpona je 0xC0. Kódy 8–15 u 116F0 odpovídají **80–150 µs**, kódy 7–16 u 11730 **75–160 µs**. Jde o časovou konstantu obvodu. Délku měřicího okna určuje CC12 výše. |

První vysílaný byte běžné sekvence je 0xE3. Podle datasheetu volí vstup 1 a útlum referenčního filtru při uvedeném režimu. Další čtyři bajty používají předpony 0x40, 0x00, 0x80 a 0xC0. Číselný model například převede payload [3,42,42,13,8] na `E3 6A 2A 8D C8`. Jde o příklad kódování. [Renesas, volba vstupu, útlum a integrační konstanty](https://www.renesas.com/en/document/dst/hip9010-datasheet#page=9)

Po zachycení se ve větvích `3B78–3E98` zapíše horních 8 bitů z F6B8>>2 do slotů F81F–F822. Tabulka `18088` nese dvojici 0xF000, F6B8. V injekčním přenosu `0C6C–0CA6` to představuje **ADC kanál AN15** a výstup s maskou 0x03FF. F81F–F822 a E2F0 jsou proto v jednotce kroku z 8bitové redukce ADC. Převod na vibrace nebo voltáž čidla se z této kódové cesty neurčuje.

## Digitální práh a první zásah

`A426–A482` získá faktor q z **11950** pro F680=0/2 a **11990** pro 1/3. Obě jsou 16×4 u8, diskrétní. Pracovní osy jsou `10932` (E2E1 ×32 ot/min) a `10943` (E2E2 ×0,5 kPa). Tlakové uzly jsou 56/68/80/92 kPa. Osa otáček má na indexu 10 uzel **3392 ot/min**, na rozdíl od 3136 na ose `106EB` použité pro měřicí okno. Pro ustálenou větev s FD1C.8/.9 nulovými filtr `A6B4–A6D8` přibližuje E1F0 slotu k F81F<<8 vahou 11/256. Horní byte E1F0 se omezí shora na 115 v `A6E2–A6F8`.

**12590** je 16bodová diskrétní křivka na E2E1, osa `106EB`. `A82A–A832` čte hodnoty jako s8. V sérii jsou −3 až −6. `A806–A868` tvoří práh pro následující vyhodnocení téhož slotu:

```text
background = max(35, E1F0[slot] >> 8)
adjusted   = sat_u8(background + s8(12590(E2E1)))
E2F0[slot] = min(255, floor(adjusted × q / 32))
```

Například pozadí 56, signed člen −3 a faktor 52 dají 86 ADC kroků. Přímý záporný nebo kladný příspěvek do povelu zážehu se volí v oddělené části. Dříve popsané krátkodobé přepnutí FD1C.8/.9 má vlastní audit. [Krátkodobá změna filtru a práhu](audit_kratkodoba_reakce_klapky.md)

`A716–A774` používá index ze samostatné osy `10948` × `10959` pro 64 uložených buněk každého slotu. Jestliže je regulace povolená, FD4A.3/.6=0, E2DD=0 a slot zůstává ve stejném binu, `A778–A7DA` porovná naměřenou hodnotu s dříve uloženým E2F0:

- **Pod prahem** se v běžné ustálené větvi přičte vratný krok `11DA8` k E1F8 s horní mezí 0x8000. Rovnost patří do větve zásahu, pokud její další brána dovolí odečet.
- **Od prahu do dvojnásobku včetně** se vybere **10DC1**, tedy E2DF. **Nad dvojnásobkem** se vybere **10DD1**, tedy E2E0. Obě jsou 16×u8, diskrétní E2E1 v ot/min přes osu `106A2`. `A7A2–A7C0` od E1F8 odečte **256×v** s dolní saturací na nulu. Chybový stav FD4A.3 či FD4A.6 na `A706–A712` vede do `A94C–A95E` a použije E2DF jednou samostatnou cestou.
- **Změna binu** čte `E2F6[64×slot+bin]<<8`. Pokud je tato hodnota vyšší než aktuální E1F8, může se rozdíl přijmout přímo jen do velikosti `11DA8`. Větší rozdíl omezuje ROM[`103D0`]=1365. Dolní směr má vlastní limit 1365 z `103D2`. Při doběhu E2DD po návratu z vedlejšího režimu existuje přímé převzetí buňky na `A922–A94A`.

## Uvolnění, meze a skutečný softwarový výstup

**11DA8** je 16×u16 LE s diskrétní osou E2E1 `106EB`. `A758` používá jen první index F66F, přestože kód připravil i tlakovou osu. V 4326 má hodnoty 9–60 word kroků, 27 v prvním uzlu a 50 v posledním. Slouží jako kladný přírůstek na `A7E4` i mez rozdílu pro převzetí buňky na `A8B2`. Například návrh 0x8000 po odečtu v=4 klesne na 31744. Krok návratu 60 dá 31804 a horní byte v obou případech zůstane 124. Spodní byte E1F8 tak dovoluje kumulovat menší kroky mezi jednotlivými změnami příkazu zážehu. Příklad předpokládá neutrální další korekce a neaktivní ořez. V samostatné náhradní cestě `A98A–A9BE` může ECU přičíst k E2E9<<8 hodnotu 7949 z ROM[`1028C`] a omezit na 0x8000, pokud FD42.1 a FD44.11 dovolí. Tato cesta má jiný krok než návrat `11DA8`.

`ADBC–ADCE` tvoří E2D2 jako celočíselný průměr čtyř stavových bytů E2E9–E2EC. `A9C2–AA0C` omezuje word kandidáta vůči tomuto průměru o **nejvýše 11 byte kroků dolů a 16 nahoru**. Sériové konstanty se čtou z ROM[`101D2/101D3`]=11/16. Poté může další kalibrace zvednout spodní mez:

| Tabulka | Vstup a role |
|---|---|
| **10DB9** | 8×u8 interpolovaná podle E253 na `10699`. `158BE` ve fázi E2CF=3 ukládá E2ED. Váha v/256 určuje, jak daleko se smí hodnota spodní meze `1139A` odchýlit od neutrálu 128. Hodnoty 97/127/148/154/230/255/255/255. |
| **1139A** | 8×4 interpolovaná u8, aktuální E24E `10859` v krocích 32 ot/min a E258 `10867` v krocích 0,5 kPa. Ve všech 32 buňkách je 85. `AA28–AA38` vytvoří `(128+floor((v−128)×E2ED/256))<<8`. Při FD16.5=1 a FD32.1=0 se tato spodní mez ještě posune o rozdíl k neutrálu od vážené korekce E1E7. `AA5A` omezí mez shora na 0x8000 a `AA64` vybere větší z kandidáta a spodní meze. |

`AA72` ukládá horní byte omezeného kandidáta do E2E9[slot]. `AA76–AA94` k jeho word hodnotě přičte `(128−E2DE)×256` v 16bitové aritmetice a uloží E1F8 s horní mezí 0x8000. Normální větev `A976–A986` používá před ořezem opačný signed příspěvek E2DE−128. Při zásahu FD1C.5 může `AA9C–AACC` sjednotit sloty 0 a 2 na nižší z jejich stavů. Do fázové větve vstupuje **E2E9[slot]−128** jako signed byte. Například 124 znamená −4 interní kroky do součtu s E2C5 před další lokální korekcí, saturací a doplňkem. Pokračování do CC4/CC5 a vztah ke skupinám 015/016 jsou doložené, fyzická nula a převod na stupně zůstávají otevřené. [Výstupní vazba CC4/CC5](audit_zazeh_od_mapy_k_compare.md)

Událost `15` volá přes `186BA` kód `ADAC`, který po výpočtu průměru obsahuje ještě samostatnou úpravu globálního E2DE po jednom byte kroku. Vstup na `ADD2–ADDA` potřebuje mimo jiné FD44.9. Přímý teplotní zapisovač `158C6–158DC` ho v sériových obrazech zapíná jen při `223<E253<224`. V bajtové doméně nemá tato podmínka žádné řešení. Přičtení 11DA8 a změny uložených buněk jsou doložené samostatnými větvemi.

**1140A** je 16×u8 diskrétní E2E1 na `106EB`. `AB24–AB28` vyžaduje **aktuální** E258≥v pro pomalé učení uložené buňky. Buňky mají 80 (40 kPa) nebo 240 (120 kPa). Prah 120 kPa leží nad běžným stropem E258=217 (108,5 kPa) a nad maximem doložené náhrady. V těchto pásmech běžný producent tlaku učení neumožní. Pro pokračování se vyžaduje FD1C.2 a současně nulové chybové/stavové brány z `AADC–AB18`. `AB2A` navíc při FD16.5=1 požaduje FD32.1=1. `AB32–AB38` kontroluje nulové ROM[`100C9`] a FD4A.6=0.

Při splněných branách čítače E206/E204 s mezemi 5/10 rostou po obsluhách s F67F=0. Při dosažení meze kód projde čtyři sloty aktuálního binu. Pokud je uložený byte vyšší než E2E9, sníží ho o jeden přes `AB7E`. Pokud je nižší, zvýší ho o jeden přes `ABD2`. Rovnost drží hodnotu. Současný slot a bin se přes `AC0A` kopíruje do dalšího odpovídajícího úložiště. To je jiný mechanismus než vratný krok `11DA8` ve fázovém wordu. [Doložená škála a náhrada E258](audit_castecne_zatizeni.md)

## Obrazy a hranice závěru

- **Přímo ve vlastním 5WP4326** je celý výpočet A352–ADAB, osy i tabulky, vstupní pointer ADC, třídění slotů a převod CC15→CC12 na `3F02–3F9F`. Úplný přenos SSC a některé obsluhy CC12 doplňují úplné OK4326, AC4329 a 5WP4352. V dolní části vlastního 4326 mají bloky 38C0–38FF, 3BC0–3BFF, 3CC0–3CFF, 3DC0–3DFF a 3EC0–3EFF mezery FF. Přesné rozdílné bajty jsou v raw protokolu.
- Všech 19 tabulek a os má vlastní 4326 shodných s OK4326 a AC4329. **5WP4352** při shodném kódu mění pět buněk 10DC1, čtyři 10DD1, po osmi v 11950 a 11990 a šest v 11DA8. Například 10DC1 v dotčených uzlech mění přímý krok z −2560 na −1024 word počtů a 11950/11990 mění násobitele v posledních dvou otáčkových řádcích. To jsou dílčí změny softwarových parametrů. [Původní porovnání 50.TUN](../RE_2026-11-05/50TUN_rozbor.md)
- **125A6** zůstává částečná. `AC80–ACD0` kóduje přesnou signed korekci −9 až −14 do místní složky všech čtyř slotů při FD1C.2=1, FD4A.3=0 a FD28.4=1. Sériový konfigurační byte 0x08 tuto volbu v běžné inicializaci nepovoluje. Aktivaci a význam alternativního nastavení tento průchod neuzavřel.
- Při přirozeném zásahu závisí aplikovaný povel na čidle, stavu slotu, prahu, ořezech, uložené hodnotě a globálním stavu. Absolutní úhel před HÚ, skutečná intenzita klepání a odolnost motoru v provozu zůstávají bez měření.

[Reprodukční skript](../../04_Skripty/verify_steady_knock_2026_12_04.py) ověřuje raw rozsahy, osy, odlišné buňky i číselné příklady AC/ADC cesty a výstupního povelu.
