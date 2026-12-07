# Otevřené kalibrace a volba základního zážehu při roztáčení a volnoběhu

Pozdější audity uzavřely časovač `11538`, sedm tabulek požadavku klapky a tři tabulky lambdy, odvětrání a monitoru. Aktuální inventář je **171/184**, tedy 13 částečných adres. Původní rozdělení 26 položek níže zachycuje stav před těmito uzavřeními. [Spoušť a obsluha 11538](audit_casovani_11538.md) · [Požadavek a náhrada polohy klapky](audit_rizeni_klapky.md) · [Lambda, odvětrání a monitor](audit_lambda_odvetrani_casovani.md)

4. 12. 2026. **160 ze 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové funkce.** Tento průchod zařadil všech 26 původně otevřených adres a uzavřel dvě aktivní základní fázové tabulky `10FB6` a `10FBE`. [Inventura CSV a JSON](../RE_2026-12-03/prehled_inventury.md) · [Raw rozsahy, osy, buňky a příklady](zbyvajici_kalibrace_raw.json)

## Rozdělení původních 26 položek

Vstupní rozdělení tvořilo **13 kandidátů pro další statické doložení**, **9 položek mimo doloženou sériovou cestu** a **4 položky s chybějícím průkazným podkladem**. Nejsoudržnější aktivní skupina pro dávku nebo zážeh jsou oba alternativní výstupy do E2C4 ze stejného selektoru. Druhý kandidát v časování výstupu, `11538`, má vlastní mechanismus a v tomto průchodu se podařilo ověřit jeho podmínku volání. Získala tím konkrétní chybějící podklad popsaný níže.

### Dále doložitelné z dostupných obrazů

| Adresa | Doložená vazba a další potřebný důkaz |
|---|---|
| `10FB6`, `10FBE` | Dvě aktivní alternativy pro E2C4. **Uzavřené níže.** |
| `10D35` | `940C–942A` váží E09A maticí při FD4C.4=1 a FD12.0 nebo FD12.1. K úplnému popisu zbývá vyčíslit interakci ořezu a kumulace při všech relevantních stavech E094/E024. |
| `10D65` | `15972` dává teplotní korekci E26E z E254. `946E–948A` ji čte jako váhu pro požadavek klapky. Zbývá spojit ověřený převod s výběrem a omezením této konkrétní větve do E024. |
| `10DE1` | `B330/B354` podle E252 snižuje akumulátor připravenosti lambdy. Zbývá přiřadit všechny volby snímku, reset hodnoty a kadenci obsluhy na čas. Provozní zahřátí sondy je samostatná otázka. |
| `10E70` | `157C6` vytváří nenulovou teplotní rezervu E0A0 v běžné konfiguraci. Vazba `9192–91B6` doloží kopii a doběh E09E. Zbývá dokončit účinek celé stavové větve. |
| `11538` | Podmíněný výpočet compare času z E128/E253. **Přeřazená mezi položky s chybějícím podkladem** po dohledání volání závislého na FD54.14. |
| `115A8` | `9364` dává E0A4 podle otáček a tlakové reference E25A. Osa E25A má již doloženou škálu 0,5 kPa. Zbývá popsat kombinaci s ostatními příspěvky a skutečnou aktivaci cílové větve. |
| `115B8` | `CD18–CD1C` zapisuje odhad úhlu do E275 podle E24E a E120. Zbývá uzavřít přesný výběr náhradní cesty, včetně FD2A.0/.1 a předchozí diagnostiky, i navazující výběr skutečného nebo náhradního signálu. |
| `11914` | `94CE–94D6` dává krok poklesu E096. Zbývá přesně vymezit spuštění a ukončení držení E098 a účinek ve výstupní větvi E024. |
| `11A10` | `C4FE` volí měřicí stav kolem P8.4 a F691 podle E24E a E258. Zbývá přiřadit výsledek měřicí větve k navazujícímu spotřebiteli. |
| `11E3C` | `6510` plní F6FE z horního bytu E1B0 při odvětrání. Zbývá spojit čítač, podmínky FD38 a konečný účinek na korekci paliva. |
| `11E5C` | `9524–9528` převádí E094 na E028 s fyzikální škálou výstupu raw/512°. Zbývá dovymezit přechody mezi E028, E024 a E026 a interní vstupní reprezentaci pro všechny režimy. |

### Mimo doloženou sériovou cestu

| Adresa | Důvod |
|---|---|
| `10D71`, `125DA` | Dvě různé větve potřebují FD1A.2. Přímý zápis `151D4` vyžaduje znaménkový byte E24F menší než −128, což v sériových obrazech nelze splnit. Případný jiný zapisovač zůstává otevřený. |
| `10FA8`, `11406` | Kvalifikace `10FA8` vyžaduje E019>255 a předchozí E01D>255. Oba vstupy jsou byte. Přímá cesta k FD1A.3 a poté k FD42.5 pro `11406` se z dostupných sériových dat neaktivuje. |
| `10E76`, `11488`, `11514`, `118F0` | V čtené alternativní sadě FD18.15=1 mají všechny buňky nulu. Sériový loader ROM[`1004D`]=0x80 volí FD18.15=0. Živý přechod do alternativní sady není doložený. |
| `125A6` | Výstupní signed korekce −9 až −14 je doložená, potřebuje však FD28.4. Sériový ROM byte 0x08 tuto volbu při běžné inicializaci nepovolí. Alternativní aktivace zůstává bez důkazu. |

[Aktivace FD1A.2](audit_kalibraci.md) · [Větev FD1A.3 a 11406](audit_kratkodoba_reakce_klapky.md) · [Sériový výběr FD18.15](audit_volnobeh_zatez.md) · [125A6 ve výstupním součtu](audit_klepani_ustalene_zatizeni.md)

### Chybějící podklad

| Adresa | Co přesně chybí |
|---|---|
| `10D24`, `10D29` | Zápisy lookupů `169D8→F690` a `1598E→E2CE` jsou doložené, přímí následní čtenáři se nenašli. Zbývá důkaz nepřímého použití nebo podklad, že jde o nevyužitý stav. |
| `10D31` | Časovač založí čtyři kroky 10ms banky na jeden raw krok a callback nastaví FD30.0. Další doložený účinek FD30.0 spočívá v blokování dalšího načtení téhož čítače. Chybí důkaz dopadu na řízení motoru. |
| `111BA` | Přímý lookup podle otáček a MAP i relativní cesta do compare výstupů jsou doložené. Pro uzavření hlavní mapy v absolutních stupních chybí fyzická poloha zachycené hrany vůči HÚ a ověření skutečné zapalovací hrany. |

**Přeřazená položka 11538.** Při běžném DPP2=6 z `17AA6` dává tabulka na `18576` far cíl `00:87F2` pro index 1. `179D0` vytváří index instrukcí PRIOR a potvrzuje ho maska `1870C=0xBFFF`, která na `179DE` vymaže FD54.14. Pro skutečné spuštění chybí doložený zapisovač **FD54.14**. Kontrola přímo kódovaného bitového zápisu na short bit adresu 0x2A a přímo adresovaného slova FD54 nastavující větev nepotvrdila.

`11538` je 8×6 u8 diskrétní. `2632–263E` a `267A–2686` kopírují do F768:F766 krátké zachycené intervaly F7EA:F7E8 nebo F7CA:F7C8 v počtech T1. `87F2–880C` vytvoří E128 omezením na 65535. Osa `10B6A` používá E128 v T1, `108D8` používá E253 v teplotní škále. `8830` ukládá byte v do F871. Čtení `3662/37B2` v příslušné compare větvi počítá `round_half_up(P×v×481/65536)` v počtech T1, kde P je krátký interval oříznutý na 65535. Výpočet následuje při dané variantě zpracování pulzu. **Aktivace konkrétního lookupu v sériovém firmware zůstává otevřená.** CC5 spotřebitel je přímo ve vlastním obrazu, část CC4 doplňují reference. [Zdroj krátkých intervalů](../RE_2026-11-04/capture_state_chain.md) · [Dřívější důkaz k FD30.0](../RE_2026-11-05/fd30_status_audit.md) · [Infineon ISA pro PRIOR a násobení](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

## Dvě uzavřené alternativy základního povelu zážehu

Událost `11` volá přes `151EA` rutinu `4110`. Ta na `41EC–41F8` vybírá podle `FD16&7`. Kód `737C/7380` nastavuje současně příznak roztáčení FD12.1 a režim 1. Stejnou volbu může při nízkých otáčkách obnovit `7554/7558`. Režim 2 se zapisuje zároveň s FD12.2 pro volnoběh na `75DC/75E0`, `78A8/78AC`, případně při návratu po roztáčení na `7A32/7A36` a v další volnoběžné větvi `77A8/77AC`.

| Tabulka | Podmínka a formát | Otáčková a teplotní osa | Buňky po řádcích otáček |
|---|---|---|---|
| **10FBE** | `FD16&7==1`. 2×8 u8, interpolovaná. Čtenář `4218`. | E002 `10AA2` 416/736 ot/min. E253 `10775` raw 24/44/64/91/117/144/177/211, tedy −30/−15/0/20,25/39,75/60/84,75/110,25 °C. | [123,123,120,118,118,118,118,118] a [133,130,124,112,105,104,104,104]. |
| **10FB6** | `FD16&7==2`. 4×2 u8, interpolovaná. Čtenář `423C`. | E002 `10A98` 512/704/850/1216 ot/min. E253 `10772` raw 144/171, tedy 60/80,25 °C. | [124,118] v každém ze čtyř otáčkových řádků. Otáčky se předávají do lookupu, ale při shodě řádků v těchto obrazech výsledek nemění. |

Obě matice jsou uložené v pořadí podle otáček, uvnitř řádku podle teploty. `C2B4` a `C354` vyberou sousední uzly a mimo rozsah vrátí krajní. `C3DE` nejprve interpoluje podél teploty a potom podél otáček. Každý mezikrok používá `y0 + sign(y1−y0)×floor(abs(y1−y0)×dx/rozestup)` přes pomocníky `C498/C476`. Záporná změna od dolního uzlu se tedy ořízne směrem k nule. Na E253=77 a E002=560 dává `10FBE` výsledek **120**. Na E253=157 a E002=850 dává `10FB6` výsledek **122**.

Výstup je přímo **unsigned byte základního fázového povelu**. Na `421C` nebo `4240` vstupuje beze změny do R6. Společný konec `42D2–42EA` ukládá E2C4 s ořezem 0–255. Při daném rozsahu tabulek ořez jejich hodnoty nezmění. Událost `12` v `8390` čte E2C4. Režim 1 přes `83A8` přeskočí korekce režimu 2 a v běžném stavu roztáčení přes `8842–885C` předá E1E4 jako nový fázový cíl. Při režimu 2 se před zápisem E1E4 započtou podmíněná otáčkově-tlaková korekce `11494/10D75`, E2CC a člen omezený E2DB s vahou `113C2/10C60`. Následují ještě brány volnoběhu pro `11AD4/10FCE`. Změna o jeden krok E2C4 je jeden krok základního byte povelu, který při uložení do fázového wordu odpovídá 256 word počtům při totožných dalších stavech a mimo ořez. [Korekce při volnoběhu](audit_volnobeh_zatez.md) · [Navazující fázový výstup](audit_zazeh_od_mapy_k_compare.md)

**Původ důkazů.** Ve vlastním 5WP4326 jsou přímo hodnoty obou matic a obou dvojic os, rozvětvení `41EC–41FC`, kopie výsledku režimu 2 na `4240`, zápis E2C4 a následný kód zážehu. Chybějící kód `4200–423F` s vlastními dvěma čteními doplňují byte-identické OK4326, AC4329 a 5WP4352. Podobně jsou v kompletních obrazech doložené počáteční instrukce `4110–413F`. Hodnoty a osy `10FB6/10FBE` se shodují ve všech čtyřech obrazech. Základní mapu `111BA` nadále eviduji jako částečnou pro absolutní úhlový převod.

Po tomto kroku zbývá **10 kandidátů pro další statické doložení, 9 mimo doloženou sériovou cestu a 5 s chybějícím podkladem**. Nový ověřovací skript porovnává 28 kódových a tabulkových rozsahů, 37 kotev a 2584 uzlových a hraničních případů číselného modelu. [Reprodukční skript](../../04_Skripty/verify_phase_alternatives_2026_12_04.py)
