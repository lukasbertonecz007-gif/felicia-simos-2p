# Felicia 5WP4326 · co sedí na obrázku WinOLS a v diskuzi ECU Connections

15. 12. 2026 · [Další ověření dvanácti adres](dalsi_overeni_12.md) · [Tabulka 16 tipů pro Excel](winols_16.csv) · [Bajty, kontrolní součty a větve](forum_a_diagnostika.json)

**Z 16 tipů na obrázku ukazuje devět přesně na začátek dat mapy, pět dovnitř dat a dva na osu.** Všech šest údajných os zatížení z diskuze patří do popisu diagnostických zpráv. Základ zážehu za jízdy je `111BA`. `11EAC` je základ paliva. V inventáři zůstává 172 doložených softwarových funkcí ze 184 pevných adres.

## Jaký soubor měl autor

V obrázku se u 5WP4326 uvádí 83F2, u 4329 jsou dvě možnosti 3C55 a 7B5C. Po sečtení všech 131 072 bajtů každého obrazu a ponechání dolních 16 bitů vycházejí tyto výsledky.

| Obraz | Součet hex | Vztah k obrázku |
|---|---|---|
| Vlastní čtení 5WP4326 | EEF6 | Od úplného OK4326 se liší v 2 037 bajtech v dolní polovině s výplněmi FF. |
| OK4326 | 83F2 | Číselná shoda se záznamem 4326. |
| AC4329 | 3C55 | Shoda s jednou ze dvou položek 4329. |
| 50.TUN, interně 5WP4352 | 4275 | Obrázek uvádí jinou variantu 4353. |

Pro shodu souborů po bajtech by byl potřeba původní soubor nebo jeho silný otisk. Součet 16 bitů k tomu nestačí. Příloha u příspěvku `341466` chybí v dodaném HTML. Archiv diskuse a screenshot mohou pocházet od různých autorů. Pro reprodukci jsou v JSON otisky obou dodaných podkladů. Soukromá stránka včetně účtu a odkazů relace se do projektu nekopíruje.

## Uložená diskuze ECU Connections

Podkladem je uživatelem uložené [vlákno 95112, zejména příspěvek 345112](https://ecuconnections.com/forum/viewtopic.php?p=345112#p345112). Obsahuje sedm příspěvků, poslední odpověď předchozí seznam cituje. Původní tazatel popisuje přestavěný motor s turbem a jinými vstřikovači. Jeho odhad výkonu nevypovídá o výsledku na zdejším motoru.

| Tip z diskuze | Co dělá zdejší firmware |
|---|---|
| `100DE`, následně opraveno na `100DF` | V `100DE` je 125, v `100DF` je 205. Na `16F10–16F26` vzniká E24E jako min(255, E002 >> 5). Převod je tedy 32 ot/min na krok. `100DE` dává v jedné větvi počáteční práh 4 000 ot/min. `AF9C–AFA6` používá `100DF` jako horní mez pracovního F68E. Hodnota 205 odpovídá 6 560 ot/min v této škále. Závěr o jediném pevném zásahu při 6 150 ot/min kód nepodporuje. [Celý výběr mezí](../RE_2026-11-04/rpm_limiter_candidates.md) |
| `1099C` a `10AF8` | Správné začátky prvních čísel os. Délka 16 je uložená o dvě místa dřív v `1099A` a `10AF6`. Obě jsou u16 LE. Liší se v jediném uzlu s indexem 10 od nuly, palivo 3 168 a zážeh 3 000 ot/min. |
| `10E64` | Šestibodová křivka otáček, při FD18.15=0 jde přes `8F50` jako 256×v do E0A2. Na `8F96` se sčítá s vybranou teplotní složkou. [Volnoběh a zátěž](../RE_2026-12-04/audit_volnobeh_zatez.md) |
| `111A2`, údajná matice zážehu 8×3 | Přesně 24 bajtů tvoří tři **samostatné** křivky po osmi u8. `111A2 → 4FA0` váží kladnou změnu, `111AA → 504A` zápornou a `111B2 → 4E92/4EBC` obousměrnou. Sdílejí osu vody `10814`. Navazují na přechodovou korekci vstřiku E102/E104. [Větvení výpočtu](../RE_2026-12-04/audit_121d8_a_historie.md) |
| `11EAC`, údajný předstih | `41D0–41D8` volá `1C42C`, čte u16 LE a zapisuje E0EE. **16×16, 512 bajtů**, základ vstřiku podle otáček a tlakového signálu. Jako u8 by vyšla jen polovina skutečného rozsahu. [Od mapy do vstřiku](../RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md) |
| `121D8`, odhad vstřiku | Rozměry 16×16 a u16 LE sedí. `4DC6–4DDA` připraví E002 a E06B, tedy otáčky a interní hodnotu klapky. Přes `4DE6` se uloží nový E106. Do E102 jde rozdíl oproti předešlému E106. Jde o přechodovou složku. V ustáleném bodu se stejným E106 je tento rozdíl nulový. |
| `1833F` až `184C6` | Šest odkazů míří na druhé uzly převodů v hlavičkách diagnostiky. Jejich příjemce a původ hodnot jsou doloženy níže. |

### Proč šest údajných os patří k diagnostice

`19540–19550` rozlišuje stav odesílání. Část pro hlavičku vybírá podle čísla skupiny adresu v ROM a volá kopii `1A6F2` do E677. Třetí bajt bloku je 02. Na větvi `19848–19856` se sestaví krátká odpověď F4 s hodnotami v E67A až E67D. V obou cestách se skupina vybírá samostatně. Všechny položky níže leží v blocích s přesně odpovídající délkou. Tomu odpovídá i práce s délkou tabulky v [knihovně KLineKWP1281Lib](https://github.com/domnulvlad/KLineKWP1281Lib/blob/84f90a9a1dc28d8706187fdbf9144e60799e6afe/src/KLineKWP1281Lib.cpp#L3670-L3739).

Každá z těchto šesti posloupností začíná `93 32 11 00 06 0D …`. Po typu 93 a parametru 0x32 je délka 0x11, tedy 17 bajtů včetně počáteční nuly. Adresa uváděná na fóru vždy tuto nulu přeskočí.

| Tip | První uzel | Skupina / pole | Hlavička v EPROM | Zdroj bajtu F4 | Čtení → uložení |
|---|---|---|---|---|---|
| `1833F` | `1833E` | 008 / 3 | `18332` | E0A8, horní bajt s XOR 0x80 | `19C04 → 19C0E` |
| `18359` | `18358` | 009 / 1 | `18352` | E0A8, stejná operace | `19BC8 → 19BD2` |
| `1838A` | `18389` | 010 / 1 | `18383` | E2AE | `19B9E → 19BA2` |
| `183A4` | `183A3` | 010 / 4 | `18383` | E2AD | `19BBC → 19BC0` |
| `183D0` | `183CF` | 012 / 3 | `183C3` | E2AE | `19B3C → 19B40` |
| `184C6` | `184C5` | 099 / 3 | `184A8` | E2AE | `1991C → 19920` |

Tento výsledek podporuje přiřazení převodů zobrazovaným hodnotám. Nevzniká tím šest nových kalibračních map motoru.

## Screenshot s 16 tipy WinOLS

Sloupec „Typ“ udává šířku buňky potvrzenou rutinou z kódu. Statistická detekce na obrázku se například u `11448`, `114D4` a `11A88` liší od skutečných čtení. Kompletní srovnání včetně šířek na obrázku je v [CSV](winols_16.csv).

| Tip | Adresa podle kódu | Typ | Význam |
|---|---|---|---|
| `1060C` | osa pro `10C60` | 8 uzlů u8 | Teplotní osa, časový člen zážehu v režimu 2. |
| `10792` | uvnitř osy `10790` pro `1100E` | 4 uzly u8 | Druhý uzel otáček, počet a první uzel jsou před ním. |
| `10FCE` | shoda | 8×8 u8 | Horní mez fázového povelu. |
| `11072` | shoda | 8×8 u8 | Příspěvek E0FA k násobiteli dávky. |
| `111BA` | shoda | 16×16 u8 | Základ fáze zážehu. Otáčky z `10AF6` po řádcích, absolutní tlak z `1081D` po sloupcích. |
| `11312` | `1130A` + 8 | 7×8 u8 | Požadavek odvětrání E2B9. |
| `1134A` | `11342` + 8 | 7×8 u8 | Mez E2BA pro stejnou část řízení. |
| `11448` | shoda | 8×8 u8 | Tlakový člen dávky. Volání `4524` je v mezeře vlastního dumpu. |
| `114D4` | shoda | 8×8 u8 | Teplotní člen E122. |
| `117F2` | `117F0` + 2 | 8×8 u8 | Záporný skok živé lambda korekce. |
| `11880` | `11870` + 16 | 8×8 u8 | Záporný krok při stavu 1/1. |
| `118C0` | `118B0` + 16 | 8×8 u8 | Kladný krok při stavu 0/0. |
| `11A88` | shoda | 8×8 u8 | Korekce zážehu přes E2CA a E2CC. |
| `11EAC` | shoda | 16×16 u16 LE | Základ dávky. Samotné buňky neurčují cílovou lambdu. |
| `120AC` | shoda | 10×8 u16 LE | Příspěvek do historie E0F2. |
| `121D8` | shoda | 16×16 u16 LE | Stav pro přechodovou korekci podle změny E106. |

**Dvojice se stejnými daty** je dobrý postřeh. Všech 64 bajtů `11870` a `118B0` je po dvojicích shodných ve všech čtyřech souborech. Při posunutí obou začátků podle obrázku by se při čtení 64 bajtů v každém obrazu lišilo 16 bajtů. Znaménko účinku určuje navazující kód. [Kroky lambda regulace](../RE_2026-12-04/audit_lambda_odvetrani_casovani.md)

## Co znamená poznámka o −37,5°

**Doplnění 16. 12. 2026.** [Český program 409.1](../RE_2026-12-16/VAG_4091_Simos.md) používá pro typ 8F posun −128. To rozhoduje spor níže pro tento diagnostický program. Skutečná poloha vůči HÚ zůstává otevřená.

**U obrázku je otazník. Přesný fyzický úhel z něj nevyplývá.** `41EC–41FA` vybírá při `FD16 & 7 = 2` volnoběžný základ `10FB6`, při 1 roztáčení `10FBE` a v ostatních stavech základ `111BA`. Hodnoty `10FB6` jsou ve všech čtyřech řádcích 124 a 118. Volbu na `4220–423F` dokládají tři úplné reference. U vlastního 4326 jsou zachovaná data, vstupní volba i samotný výpočet `111BA` na `4244–4260`.

**Nová vazba na skupinu 018.** Porovnání s číslem 18 v `19578` vybírá `19674`, které kopíruje 15 bajtů od `1842E`. Poslední pole má na `1843A` typ a parametry `8F 26 00`, tedy parametr **38** bez tabulky. Při odesílání hodnot vede `19886` do `19A2C`. `19A44–19A6C` z E2C5 vytvoří `q = min(64, floor((E2C5+17)/4))`. I když na `19A48` uloží původní bajt, před odesláním ho přepíše. Ze všech 256 vstupů vyjde 61 různých q, od 4 do 64.

Dvě veřejné implementace pro typ 8F používají rozdílný počátek stupnice. [KLineKWP1281Lib](https://github.com/domnulvlad/KLineKWP1281Lib/blob/84f90a9a1dc28d8706187fdbf9144e60799e6afe/src/KLineKWP1281Lib.cpp#L2356) počítá `(q−128) × 0,38`. [Tabulka AndrOBD](https://github.com/fr3ts0n/AndrOBD/blob/2e405f86aa0f2c573fd00cec0403433a414a7b24/library/src/main/java/com/fr3ts0n/ecu/prot/vag/res/vag_conversions.csv#L136) a [její výpočet typu 10](https://github.com/fr3ts0n/AndrOBD/blob/2e405f86aa0f2c573fd00cec0403433a414a7b24/library/src/main/java/com/fr3ts0n/ecu/VagConversion.java#L118-L127) dávají `q × 0,38`. Rozdíl je vždy 48,64°. Tyto definice pocházejí z obecných dekodérů. Žádná sama nedokládá mechanickou nulu této Felicie.

| Model při 850 ot/min | E253 | Základ `10FB6` | q při E2C5 rovném základu | KLineKWP1281Lib | AndrOBD |
|---|---:|---:|---:|---:|---:|
| 60 °C | 144 | 124 | 35 | −35,34° | +13,30° |
| 69,75 °C | 157 | 122 | 34 | −35,72° | +12,92° |
| 80,25 °C | 171 | 118 | 33 | −36,10° | +12,54° |

Model záměrně ponechává E2C5 rovné základu. Na běžícím motoru jej mění korekce. Ani jeden z uvedených převodů nedává **přesně** −37,50° pro žádný bajt E2C5. To nevylučuje zaokrouhlení nebo jiný význam poznámky, například posun stupnice. Pro posun stupnice není v obrázku rovnice.

Skupiny 015 a 016 a třetí pole 018 mají naopak typ `97 26 00`. Shodný parametr 38 zde není důkazem stejného nulového bodu ani stejného vstupu. [Skupiny 015 a 016](../RE_2026-11-04/diagnostic_retard_chain.md) a [časování CC4/CC5](../RE_2026-12-04/audit_zazeh_od_mapy_k_compare.md) dál oddělujeme od [chybějící mechanické reference](../RE_2026-12-03/absolutni_predstih.md).

### Reprodukce

Z kořene projektu spusť `python -B 04_Skripty/verify_forum_4326_2026_12_15.py`. Skript načte lokální obrazy, ověří otisky ROM, odvodí cíle obou sad skoků, rozbalí délky hlaviček a porovná čtení s inventářem. Odkazy na zdrojové kódy jsou připnuté na konkrétní revize. Další spuštění síť nepotřebuje.
