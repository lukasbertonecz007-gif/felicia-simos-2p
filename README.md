# Škoda Felicia 1.3 MPI · Simos 2P

## Simos 2P Map Editor 1.0 · 23. 12. 2026

**[Stáhnout editor pro Windows x64](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/raw/refs/heads/main/10_Simos2P_Map_Editor/Simos%202P%20Map%20Editor.exe)** · **[ZIP pro notebook včetně definic XDF](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/raw/refs/heads/main/10_Simos2P_Map_Editor/Simos-2P-Map-Editor-1.0-Windows-x64.zip)** · [Návod a náhled](10_Simos2P_Map_Editor/README.md)

Editor porovnává série 7014 a 7016, V3, V5 a 50.TUN. V katalogu je 184 tabulek, u 12 zůstává část funkce nedoložená. Pro zobrazení vlastní jízdy otevři místní ZIP z FeliciaDiag. Editor ukládá změny do nové kopie BIN s CRC a historií. Nezapisuje do auta ani do čipu.

[Testovací V5 pro 4326/7014](07_Testy_programatoru/5WP4326_V5_MAP95/OVERENI.md) · [Rozbor 50.TUN](03_Analyzy/RE_2026-12-22/50TUN_souhrn.md) · [Stav výzkumu](06_Poznamky/RE_PREDANI.md)

## FeliciaDiag 1.4 na notebooku · 21. 12. 2026

**[Stáhnout FeliciaDiag-Sber.exe](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/raw/refs/heads/main/09_Diagnostika_C3/FeliciaDiag-Sber.exe)** · [Rychlý postup](09_Diagnostika_C3/SBER.md)

Pro sledování časování nech výchozí režim **Celá jízda · časování 018** a před odjezdem klikni na **Spustit jízdu**. Po zaparkování zvol **Zastavit a uložit** a potom **Ukázat výsledný ZIP**. Na hlavní PC přenes archiv `Felicia_…zip`. Režimy pro palivo, střídání skupin, chlazení i krátký test zůstaly dostupné.

Ze stávajícího ESP32-C3 a K-line získáme vnitřní povel zážehu. Nová záložka [G28 a horní úvrať](09_Diagnostika_C3/G28.md) počítá polohu hran z externího záznamu s nezávislou referencí. Samotný jízdní ZIP mechanickou HÚ neobsahuje.

### Ruční diagnostika a podklady

[Stav rozboru](06_Poznamky/RE_PREDANI.md) · [První měření přes K-line](06_Poznamky/Prvni_zaznam_K_line_4326.md) · [Felicia Log C3 pro Windows](09_Diagnostika_C3/FeliciaLog-C3.zip) · [Ověření převodníku](09_Diagnostika_C3/OVERENI.md)

Na notebooku rozbal `09_Diagnostika_C3/FeliciaLog-C3.zip` do zapisovatelné složky a spusť `FeliciaLog.exe`. ESP32-C3 už má nahraný firmware 1.0 a odpovědělo přes USB. Číslo portu se může změnit. První krok u auta je pouze identifikace motorové jednotky. Spojení s autem zatím není ověřené.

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

[Rozsah privátního repozitáře a lokální závislosti](docs/rozsah-repozitare.md)
