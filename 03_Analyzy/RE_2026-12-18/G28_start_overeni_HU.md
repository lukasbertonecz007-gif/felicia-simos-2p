# Odpovídá konec výřezu G28 horní úvrati u 136M?

**Doplnění po [úplném výpočtu přípustných intervalů](G28_intervaly.md).** Statické odečty nezvýhodňují polohu blízko HÚ. Je také nutné odlišit chování snímače po zapnutí ve stojícím motoru od chování při souvislé rotaci.

18. 12. 2026 · Felicia 1.3 MPI, 136M / AMH, 5WP4326

**Shoda koncové hrany s HÚ je možná, ale u 136M ji nemáme doloženou.** Pro tento motor jsem nenašel číselný tovární údaj o předstihu při protáčení startérem, který by určoval mechanickou polohu koncové hrany. Z naměřených úrovní vyplývá nová podmínka pro hypotézu 6° před HÚ. Při přesně určené výchozí nule a srovnatelných odečtech by se obě úrovně musely shodovat. Odečtené hodnoty se liší.

[Výpočet jednotlivých variant](G28_hypotezy.csv) · [Vstupy a výsledky](G28_hypotezy.json) · [Ověřovací skript](../../04_Skripty/verify_g28_edge_hypotheses.py) · [Průchod startovací větví](G28_start.md)

## Co přesně uvádějí prameny

| Podklad | Co z něj jde doložit | Meze použití pro 136M |
|---|---|---|
| [Dílenská příručka Škoda, motor 1,3 l, 13-17 a 13-18](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=34) | Při mechanické HÚ prvního válce má přerušený segment se zubem směřovat k olejové vaně. | Obrázek S13-0067 neudává úhlový rozdíl mezi snímačem a elektrickou hranou. |
| [Přehled zapalování Felicie](https://www.skodabook.ru/en/remain/Felicia/power/electrics/specifikacii-elektrooborudovaniya-dvigatelya) | 135M a 136M mají Simos 2P. Pro vícebodové vstřikování uvádí řízení předstihu jednotkou. | Číselné tabulky pro odstředivou a podtlakovou regulaci patří karburátorům. Hodnoty z nich nelze vztáhnout na protáčení 136M. |
| [Starší servisní příručka Simos 2P, kap. 01](https://www.scribd.com/document/359152210/skoda-felicia-Simos-2P-fuel-system-pdf) | Tabulka 018 označuje diagnostické pole předstihu. | Bez nominálního úhlu při protáčení. [Ověření převodu 018.4](../RE_2026-12-16/VAG_4091_Simos.md) ukazuje ztrátu informace o konečném povelu. |
| [Škoda Techweb, Regulace předstihu](https://www.skoda-techweb.cz/clanek.php?id=391) | Autor uvádí obecné rozmezí při spouštění a volnoběhu. V jiné pasáži uvádí pro Felicii MPI polohy 60° a 6° před HÚ, s poškozeným znakem stupně. | Obecné rozmezí není měřením 136M. Geometrie 60° až 6° dává šířku 54°. V článku není uvedeno měření polohy jiskry při startování konkrétního 136M. |
| [Škoda Techweb, Mono-Motronic](https://www.skoda-techweb.cz/clanek.php?id=294) a [Simos 2P](https://www.skoda-techweb.cz/clanek.php?id=335) | Stejná dvojice 60° a 6° je explicitně uvedená pro starší Mono-Motronic. Popis MPI zmiňuje odlišný setrvačník. | Nejde o dvě nezávislá potvrzení úhlu pro 136M. |
| [SEAT SSP 58, str. 4, 14 a 17](https://www.vag-technique.fr/ext_files/ssp/seat/SSP_058_Moteur_1.0L_Simos.pdf#page=14) a [VW SSP 203, str. 14](https://www.volkspage.net/technik/ssp/ssp/SSP_203.pdf#page=14) | U litrového AHT je značený začátek 48° před HÚ, vzdálenost hran činí 48°. Pro tuto geometrii vychází konec na HÚ. | Jde o geometrickou analogii pro příbuzný motor. Číslo 24,5° ve VW dokumentu je montážní vztah ke značce na skříni. Ani jeden údaj neurčuje okamžik jiskry Felicie. |

### Kontrola příbuznosti dílů

[VW SSP 201, str. 27](https://www.volkspage.net/technik/ssp/ssp/SSP_201.pdf#page=27) spojuje litrový AHT v Lupu s převodovkou 002 a odvozením od motoru Felicie 1.3. [Katalog snímače 047 907 319 A](https://www.oemvwshop.com/047907319a-speed-sensor-p234828/) uvádí Felicii, Arosu i Lupo. U setrvačníku jsou však oddělené položky [047 105 269 A pro Felicii](https://www.oemvwshop.com/047105269a-flywheel-p234381/?cid=65599) a [047 105 269 D pro Arosu a Lupo](https://www.oemvwshop.com/047105269d-flywheel-p234383/). Obě položky mají shodný souhrnný údaj o rozměrech. Neobsahují úhlové kóty obráběných výřezů ani polohu otvoru pro čidlo. Samotné rozdílné číslo dílu nedokazuje změnu úhlu. Shodné čidlo také nezaručuje stejnou montáž.

## Kontrola vůči oběma napětím

Využity jsou [dříve uložené polohy značek](../RE_2026-12-17/rysky_a_casovani_JMJM.md) a dva odečty signálu přibližně 0,7 V a 5 V. Samostatný údaj 5 V mezi napájecími kontakty se za odečet signálu nepočítá. Vyžadujeme, aby oba signálové odečty spolehlivě reprezentovaly dvě různé logické úrovně. Není prokázáno, že snímač při každém zapnutí v klidu reprodukoval svou úroveň za chodu.

**Hypotéza 6° před HÚ.** Při přesné nule a této poloze koncové hrany skončí jeden výřez v −6° a další ve 174°. Při šířce 54° by následující výřez začínal ve 300°, při šířce 48° ve 306°. V obou případech tedy platí:

- Počáteční údaj v 0° leží za koncem výřezu.
- Všechny odhady koncové polohy z fotografií včetně zkoušky citlivosti 201,78–221,42° leží v další mezeře za koncem výřezu.
- Výsledkem je stejná logická úroveň v obou bodech i při obrácení polarity. Rozlišovací zub leží uvnitř výřezu a tuto dvojici údajů nevysvětluje.

**Hypotéza shody s HÚ.** Při koncové hraně přesně v nule leží první odečet přímo na přechodu. Model mu záměrně nepřiřazuje konkrétní úroveň. Hodnota na přechodu sama nepotvrzuje shodu. Pro ukázku nejednoznačnosti vyhoví nízké a následně vysoké úrovni při jedné polaritě i koncová hrana 1° nebo 5° po HÚ. Jde o testovací příklady.

**Citlivost na značku.** Označme δ polohu koncové hrany ve stupních před skutečnou HÚ a ε chybu počáteční značky ve stupních po HÚ. Úrovně vztažené k této značce závisejí na součtu δ + ε. Například δ = 6° a značka 7° před HÚ dávají stejný výsledek jako δ = −1° a přesná značka. Příklad neodhaduje skutečnou chybu. Dokládá, proč bez ověření nuly nelze 6° definitivně vyloučit. Rozpětí 201,78–221,42° je kontrola citlivosti odečtu obrazu, nikoli zaručená mez chyby celé sestavy.

## Hrana, povel a skutečná jiskra

V pomalé větvi [modelu 5WP4326](G28_start.md) se konec pulzu přepíše na čas zachycené koncové hrany. Fyzické přepnutí nastává až během obsluhy. Pokud by k jiskře docházelo po této hraně s celkovou prodlevou τ v milisekundách, při přibližně rovnoměrném otáčení platí

`předstih jiskry = δ − 0,006 × ot/min × τ`

Při 250 ot/min odpovídá 1 ms úhlu 1,5°. To je převod jednotek, nikoli odhad prodlevy. O okamžiku výboje vypovídá [průběh primárního proudu a napětí](https://www.picoauto.com/library/automotive-guided-tests/ignition/distributor/AGT-399-primary-voltage-and-current/). Ani případný údaj o předstihu samotné jiskry nelze bez znalosti podmínek a prodlevy zaměnit za přesnou polohu hrany G28.

## Reprodukce a závěr

`python -B -X utf8 04_Skripty/verify_g28_edge_hypotheses.py` kontroluje 72 uložených řádků pomalé větve, 20 kombinací šířky, posunu, chyby a polarity a dva modely rozlišovacího zubu. Koncové úrovně se ověřují v celém intervalu mezi krajními odečty. Test ekvivalence posunuté značky obsahuje 7 200 porovnání.

**Pro 136M není ověřeno ani δ = 0°, ani konkrétní předstih při protáčení.** Ke kalibraci absolutního úhlu by byl rozhodující kótovaný podklad 136M nebo časově svázané měření hrany se skutečnou HÚ. Dříve spočítaných 18,816° se vztahuje ke koncové hraně výřezu v modelu 4 000 ot/min. Stav `111BA` zůstává částečný, inventář 172/184.
