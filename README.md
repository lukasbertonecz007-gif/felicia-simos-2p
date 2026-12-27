# Škoda Felicia 1.3 MPI · Siemens Simos 2P

Komunitní rozbor řídicí jednotky motoru **136M**. V projektu najdete editor map pro Windows, čtení diagnostiky přes K-line a důkazy z programu procesoru C167. Z **184 identifikovaných tabulek** má 172 doloženou softwarovou funkci pro referenční 5WP4326. [U zbývajících 12](03_Analyzy/RE_2026-12-15/audit_zbyvajicich_adres.md) popisujeme, co ještě chybí.

> [!WARNING]
> **Experimentální kalibrace. Nenahrávejte BIN naslepo do auta.** Nesprávný obraz nebo nastavení může způsobit poruchu jednotky či poškození motoru. Shodné číslo dílu, platné CRC ani úspěšný zápis čipu nepotvrzují kompatibilitu nebo bezpečnost.
>
> Uchovejte původní čip a ověřenou zálohu. Změny na motoru patří na odborně vedenou zkoušku s kontrolou směsi, klepání a teplot. **Nárůst výkonu v kW ani Nm nebyl změřen.** Projekt je nezávislý a experimenty provádíte na vlastní riziko.

## Kde začít

| Co chcete zjistit | První krok |
|---|---|
| Jak se liší základní dávka V5 od série | V editoru vyberte **V5 → 11EAC → Rozdíl → Série 7014**. Uvidíte devět odlišných buněk. Auto ani programátor nepotřebujete. |
| Co znamená konkrétní adresa | Stáhněte [interaktivní katalog](docs/prehled-map.html), otevřete jej v prohlížeči a zadejte třeba `111BA`. |
| Které oblasti odpovídají jízdě | Načtěte vlastní ZIP z FeliciaDiag přes **Jízda**. Zvýraznění ukazuje možné uzly interpolace. Skutečné použití závisí i na stavu ECU. |
| Jak ověřit nebo doplnit výzkum | Projděte [kritéria inventáře](03_Analyzy/RE_2026-12-03/prehled_inventury.md) a [poslední výsledky](06_Poznamky/RE_PREDANI.md). |

## Podporované obrazy

| Jednotka | SW | Použití |
|---|---|---|
| 5WP4326 | 7014 | Referenční série pro rozbor, základ V1 až V3 a V5 |
| 5WP4329 | 7016 | Druhá sériová reference s odlišnými kalibracemi |
| 5WP4352 | 7014 | Konkrétní archivní `50.TUN` pro porovnání, původ úprav zůstává otevřený |

Všechny tři obrazy uvádějí `047906030N` a mají 128 KiB. **7014 a 7016 nezaměňujte podle samotného čísla dílu.** [Rozdíly v datech a kódu](03_Analyzy/RE_2026-12-22/50TUN_souhrn.md) popisujeme zvlášť. Felicia 1.6 MPI s Magneti Marelli 1AV používá jiný systém.

## Simos 2P Map Editor 1.1 · Windows x64

**[Stáhnout ZIP včetně XDF a návodu](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/raw/refs/heads/main/10_Simos2P_Map_Editor/Simos-2P-Map-Editor-1.1-Windows-x64.zip)** · [Samostatné EXE](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/raw/refs/heads/main/10_Simos2P_Map_Editor/Simos%202P%20Map%20Editor.exe) · [Návod a sestavení ze zdrojů](10_Simos2P_Map_Editor/README.md) · [SHA-256 ke stažení](docs/SHA256SUMS.txt)

**Nově ve verzi 1.1** lze přes tlačítko **12 adres** otevřít [přehled chybějících důkazů](docs/otevrene-adresy.md) a z něj přejít přímo na konkrétní tabulku. Přes **Místní BIN** můžete připojit vlastní referenci pouze pro čtení. Soubor zůstane na vašem počítači.

Editor obsahuje pět referenčních obrazů. Zobrazuje barevné tabulky, otočný 3D graf a rozdíly hodnot. Ukládá novou kopii s CRC a historií. Do jednotky ani do čipu nezapisuje. Vyžaduje .NET Framework 4.8 a WebView2 Runtime. EXE není digitálně podepsané. Struktura XDF prošla automatickou kontrolou, import v TunerPro zatím nemáme potvrzený.

[![Simos 2P Map Editor se základní dávkou vstřiku a porovnáním pěti verzí](10_Simos2P_Map_Editor/Nahled.png)](10_Simos2P_Map_Editor/README.md)

## FeliciaDiag 1.4 · diagnostika přes K-line

**[Stáhnout FeliciaDiag-Sber.exe](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/raw/refs/heads/main/09_Diagnostika_C3/FeliciaDiag-Sber.exe)** · [Postup měření](09_Diagnostika_C3/SBER.md) · [Zapojení a firmware ESP32-C3](09_Diagnostika_C3/README.md) · [G28 a horní úvrať](09_Diagnostika_C3/G28.md)

Pro sběr dat potřebujete odpovídající převodník K-line s firmwarem Felicia Log C3. Nejdřív u stojícího auta ověřte identifikaci jednotky. Spojení přes K-line jsme vyzkoušeli na voze hlásícím SW 7016. **Za jízdy přenechte obsluhu spolujezdci.** [Doporučení pro záznam dat](https://www.ross-tech.com/vcds/tour/logging.php)

> [!IMPORTANT]
> Sériová [úzkopásmová lambda sonda](https://www.bosch-mobility.com/en/solutions/exhaust-gas-treatment/switching-type-lambda-sensor/) ukazuje přechod mezi chudou a bohatou směsí. Přesnou bohatost při plné zátěži z ní neurčíme. Skupina 018 neposkytuje mechanickou referenci horní úvrati. Hodnoty `111BA` proto v editoru zůstávají v interních jednotkách.

## Jak přispět

V [Issues](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/issues) uvítáme opravy výkladu i chyby aplikace. Uveďte označení jednotky, verzi SW, adresu tabulky a stručný postup, jak výsledek zopakovat. Zvlášť pomůže oscilogram G28 pro 136M s nezávisle určenou horní úvratí a popisem měření.

Před sdílením odstraňte VIN, registrační značky, osobní údaje a polohová data. Nevkládejte celé diagnostické archivy ani identifikační EEPROM. Sdílejte pouze podklady, ke kterým máte potřebná práva. U souborů třetích stran respektujte podmínky původních autorů.

[Průjezd otáčkami](docs/prujezd-4326.html) · [Porovnání série, V3 a virtuální V4](docs/v4-4326.html) · [Poloha G28 vůči HÚ](03_Analyzy/RE_2026-12-19/G28_5V_HU.md) · [Ověření podkladů rusEFI](03_Analyzy/RE_2026-12-19/G28_rusEFI_motor_a_HU.md)

## Rozbor kalibrací

[Virtuální ECU 5WP4326](docs/virtualni-ecu.html) přehrává sedm scénářů vybraných rutin C167. Posuvníky přepočítají označené buňky i model vstřiku a relativního časování. [Rozsah modelu a ověření 111BA](03_Analyzy/RE_2026-12-16/virtualni_ecu/rozbor.md)

Rozbor řídicí jednotky Siemens **5WP4326 / 047906030N** z vlastní Felicie. Projekt dohledává, jak firmware čte mapy paliva, zážehu, regulace klepání, volnoběhu a teplot. Ke každé tabulce zaznamenává adresu, osy, uložený formát, podmínky výběru a případné korekce.

![Stav inventáře Simos 2P. Ze 184 tabulkových adres je 172 doložených, u 12 chybí část důkazu.](docs/img/stav-map.png)

[Proklikávací přehled map](docs/prehled-map.html) · [Offline převodník F4](docs/diagnostika-4091.html) · [Inventura a její kritéria](03_Analyzy/RE_2026-12-03/prehled_inventury.md) · [Index analýz](06_Poznamky/RE_PREDANI.md)

Proklikávací přehled otevři v prohlížeči z naklonované složky nebo ze staženého souboru. Vyhledává podle adres a popisků a ukazuje důkazy i otevřené body u každého políčka.

[Česká verze 409.1 a diagnostika Simos 2P](03_Analyzy/RE_2026-12-16/VAG_4091_Simos.md) dokládá převod pole 018.4 a výběrové bity v 019. Převodník zpracuje uložená data 24 skupin. Zobrazené stupně samy o sobě neurčují skutečnou polohu jiskry vůči HÚ.

[Rychlost, volnoběh a dílenské příručky](03_Analyzy/RE_2026-12-16/prirucky_a_rychlost.md) porovnávají elektrická schémata s programem. U sériové Felicie 1.3 MPI chybí doklad o přívodu rychlosti do J361. Ve čtyřech obrazech vychází spotřeba v 013.4 nulová už při výpočtu.

[Ověření 16 tipů WinOLS a diskuze ECU Connections](03_Analyzy/RE_2026-12-15/overeni_fora_a_winols.md) rozlišuje skutečné začátky tabulek, jejich osy a šest převodů diagnostiky. [Podrobný rozbor 12 otevřených adres](03_Analyzy/RE_2026-12-15/dalsi_overeni_12.md) zahrnuje i rozdíl časovače 10D31 mezi 4326 a 4329.

## Co víme a co zbývá

| Oblast | Doložené | Otevřené |
|---|---|---|
| **Palivo** | `11EAC` určuje základ dávky podle otáček a absolutního tlaku. `10C50` přidává otáčkový člen při plné zátěži. Dohledali jsme adaptace, napěťový přídavek i výsledný povel vstřiku v krocích T1. [Palivový výpočet](03_Analyzy/RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md) | Skutečná směs, provozní čas vstřiku v milisekundách a přínos v kW/Nm. |
| **Zážeh** | `111BA` dává základ fázové větve. Kód dokládá stavové korekce, regulaci klepání a relativní časování výstupů CC4/CC5. [Rozbor zážehu](03_Analyzy/RE_2026-12-04/audit_zazeh_od_mapy_k_compare.md) | Absolutní úhel jiskry před mechanickou horní úvratí. Tuto referenci musí dodat měření na motoru. |
| **Klapka a volnoběh** | Jsou popsané cíle, přechodové rampy, náhradní poloha a povel PWM včetně kódových větví pro klimatizaci. [Regulace klapky](03_Analyzy/RE_2026-12-04/audit_rizeni_klapky.md) | Skutečná odezva pohonu a mechanická poloha klapky v provozu. |
| **Adaptace klepání** | [Podmínky 125A6 a naučené pole 16×4](03_Analyzy/RE_2026-12-15/volba_125A6_a_adaptace.md). V modelu běžného startu vychází korekce 125A6 u všech tří dostupných výpisů vypnutá. | Stav při jízdě a původní hodnoty jednotlivých slotů před uložením průměru do EEPROM. |
| **Zbývající adresy** | [U 12 položek](03_Analyzy/RE_2026-12-15/audit_zbyvajicich_adres.md) známe tvar a část funkce. [Kontrola čtení všech 184 tabulek](03_Analyzy/RE_2026-12-15/cteni_184.csv) | U pěti nenulových úseků o 62 bajtech se doložilo jen čtení pro kontrolní součet. [Nepřímé adresy, uložené korekce klapky a paliva](03_Analyzy/RE_2026-12-15/neprima_cteni_a_korekce.md) |

Ověřená položka znamená doloženou softwarovou větev. Důkaz o chování běžícího motoru má v projektu samostatný záznam. Vlastní čtení EPROM má v programové části 32 bloků vyplněných `FF`. Úplný referenční **OK4326** doplňuje dotčené instrukce a má totožných horních 64 KiB včetně kalibrace. [Porovnání opakovaných čtení](03_Analyzy/RE_2026-10-23/DRUHE_CTENI_4326.md)

## Kalibrační pokusy

| Verze | Obsah | Ověření |
|---|---|---|
| [**V1**](07_Testy_programatoru/5WP4326_WOT_V1/OVERENI.md) | Polovina zvýšení `10C50` z porovnávacího obrazu `50.TUN`. | Úspěšný zápis a shodné zpětné čtení celého čipu SST27SF010 v T48. |
| [**V2**](07_Testy_programatoru/5WP4326_WOT_V2/OVERENI.md) | Celá ověřená křivka přídavku `10C50` z `50.TUN`. | Ověřený soubor, kontrolní součet a výpočet. |
| [**V3**](07_Testy_programatoru/5WP4326_WOT_V3/OVERENI.md) | V2 s upravenými 18 buňkami základu `11EAC` ve vysokém zatížení. | Zápis a zpětné čtení čipu ověřeny. Osazení čipu v autě a chování motoru nepotvrzené. |
| [**V4**](03_Analyzy/RE_2026-12-19/virtualni_V4/V4.md) | Simulace změny zážehu a reakce na klapku při zachování paliva V3. | Pouze model. Bez BINu, bez ověření nárůstu výkonu a fyzické polohy HÚ. |
| [**V5**](07_Testy_programatoru/5WP4326_V5_MAP95/OVERENI.md) | Devět buněk 11EAC ze souboru 50.TUN, sériový přídavek 10C50, zapalování i regulace klepání. | Ověřený soubor a model pro 4326/7014. Provoz na motoru neověřen. |

[Srovnání map se sérií a 50.TUN](03_Analyzy/RE_2026-11-05/50TUN_rozbor.md)

## Podklady a reprodukce

- [**01_Originalni_dumpy**](01_Originalni_dumpy) obsahuje čtení EPROM. [**02_Stazene_podklady**](02_Stazene_podklady) drží referenční obrazy, manuály a archiv `50.TUN`.
- [**03_Analyzy**](03_Analyzy) obsahuje inventář, disassemblované výpisy, kontrolní součty a ověřené výpočty.
- [**04_Skripty**](04_Skripty) generuje inventář, ověřuje binární obrazy a skládá samostatné kalibrační pokusy.
- [**05_Vizualizace_3D**](05_Vizualizace_3D) obsahuje dřívější prohlížeč palivové matice.
- [**07_Testy_programatoru**](07_Testy_programatoru) obsahuje zkušební BINy a výsledky programátoru.
- [**08_Nastroje**](08_Nastroje) obsahuje pomocné skripty a [manifest Ghidry, C166, Javy a Rizinu](08_Nastroje/RE_2026-10-22/manifest.json).

Kontrola obrazů a obnovení vizuálu fungují z kořene projektu v Pythonu. Generátor obrázku používá Pillow.

```powershell
python 04_Skripty/verify_c166_crc_2026_10_24.py
python 04_Skripty/build_project_dashboard.py
```

[Rozsah repozitáře a lokální závislosti](docs/rozsah-repozitare.md)
