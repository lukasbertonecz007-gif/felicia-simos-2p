# FeliciaDiag · Sběr dat na notebooku

**[Stáhnout FeliciaDiag-Sber.exe](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/raw/refs/heads/main/09_Diagnostika_C3/FeliciaDiag-Sber.exe)** · Windows x64 · verze 1.4 · 21. 12. 2026

Na notebooku zavři starou aplikaci a vyměň pouze EXE. Název okna začíná **FeliciaDiag 1.4**. Firmware na desce zůstává Felicia Log C3 1.0. VAG-COM nech zavřený. ESP32 si vyžádá měřené hodnoty přímo od ECU. Předchozí ZIP zachovej.

Pro sběr dat na notebooku stačí samostatné EXE a připravený převodník K-line. Aplikace běží bez internetu, Codexu, instalace Pythonu a bez dalšího přehrávání desky. Je to samostatná měřicí verze ve stylu [původní diagnostiky FeliciaDiag](https://github.com/lukasbertonecz007-gif/Diagnostika-Felicia-1.3MPI-arduino-/blob/77783b7e7a4066c4b408a469ce9657bc96559828/pc/FeliciaKLineDiagApp/FeliciaKLineDiagApp.cs). Používá již nahraný [Felicia Log C3 1.0](OVERENI.md). Původní program zůstal zachovaný.

## Celá jízda

1. **Před odjezdem** připoj stávající ESP32-C3 k autu a datovým USB k notebooku. Notebook i kabel zajisti mimo pedály a prostor airbagů. Nech notebook otevřený s dostatečně nabitou baterií.
2. Spusť EXE, nech výchozí **Celá jízda · časování 018** a klikni **Spustit jízdu**. Verze čipu je pouze tvá poznámka. Nastartuj, pokud motor ještě neběží. Počkej na **Nahrávám jízdu** a první vzorky. Od tohoto okamžiku sběr pokračuje automaticky.
3. Při jízdě se věnuj řízení. Stačí normální cesta, bez cílených zkoušek plného plynu. [Pokud je třeba obsluhovat notebook za jízdy, patří to spolujezdci.](https://www.ross-tech.com/vcds-lite/manual/datalogging.html)
4. **Po zaparkování** klikni ideálně před vypnutím zapalování na **Zastavit a uložit**. Počkej na dokončení ZIPu. **Ukázat výsledný ZIP** označí soubor `Felicia_…zip`, který přenes na hlavní PC. Pokud se spojení přerušilo, přenes i neúplný ZIP. Žádné automatické odesílání dat.

| Režim | Co se v jízdě čte | Délka jednoho bloku |
|---|---|---|
| **Plyn a vstřik** | Střídavě 004 (otáčky, tlak, vstřik) a 007 (klapka, provozní stav) | 10 minut |
| **Střídání skupin** | Postupně 004/007, 018, 015/016, 011/012 a 005. Poté znovu od začátku. | 120, 60, 45, 30 a 15 sekund |
| **Časování 018** | 018 včetně otáček, tlaku, korekce 1/4 a interního údaje q | 10 minut |
| **Teploty a napětí** | 005 včetně otáček, napětí a teplot vody a sání. Přímý stav ventilátoru chybí. | 10 minut |

Stávající ESP32 přijímá příkaz na nejvýše 600 sekund. Po každém bloku se znovu naváže K-line a zkontroluje identifikace. Mezi bloky tak vznikají zpravidla několikasekundové mezery. Režimy celé jízdy se opakují do zastavení. Ukázka bez auta končí sama. Při dlouhém záznamu se paměť závad nečte. Úvodní 005 slouží k potvrzení otáček před zahájením první relace jízdy. Její konec STOP je očekávaný.

### Ukládání a výpadky

- Režimy **časování 018** a **střídání skupin** přidávají do ZIPu `casovani_018.csv`. Pro platné F4 obsahuje možné hodnoty otáček a vnitřního povelu E2C5. Mezera mezi vzorky se počítá pouze uvnitř jedné relace. Starší ZIPy lze znovu převést přes `pc/check_trip.py` s volbou `--timing-csv novy.csv`. K-line neobsahuje nezávislou mechanickou referenci pístu. Pro samostatný výpočet ze souběžných signálů je určena záložka [G28 a horní úvrať](G28.md).

- Program přidává každý vzorek do `prubeh.csv` a jeho pole do `vag_4091.csv`. Každá relace má samostatný přenos a tabulku. Soubory zapisuje průběžně na disk, při příjmu dat navíc přibližně po 15 sekundách vynutí zápis vyrovnávacích pamětí. Po každém bloku aktualizuje souhrn. Po ukončení záznamu vytvoří a zkontroluje **jeden ZIP**. Při náhlém vypnutí počítače uchovej celou složku pokusu, závěrečný ZIP nemusí existovat.
- V `prubeh.csv` jsou na jednom řádku pouze údaje ze stejné odpovědi. Prázdné místo znamená, že daná skupina tuto veličinu neposlala. V časech používej číslo relace, čas UTC a milisekundy ESP společně. Po výpadku napájení může čítač ESP začít znovu. Mezeru od posledního přijatého vzorku počítá aplikace podle hodin notebooku a uvádí ji v `prehled.txt` i `jizda.json`.
- Po krátkém výpadku USB nebo vypršení časového limitu K-line následují až tři pokusy o obnovu. Při opětovném připojení se vybírá stejný převodník podle USB identity, i kdyby se změnilo číslo portu. Změna identifikace ECU zastaví sběr. Při neúspěšné obnově nebo chybě protokolu program uloží dosažený výsledek. Pokud motor při běžícím sběru hlásí nulu a ECU dál odpovídá, jízdní režim dál zaznamenává.
- Během měření jízdní režim žádá Windows o [potlačení automatického uspání při nečinnosti](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate). Vypnutí obrazovky nevadí. Zavření víka nebo vybití baterie může záznam přerušit.
- V režimu celé jízdy **Hotovo** znamená úspěšné uložení po zastavení s naměřenými daty. U střídání skupin lze skončit i před koncem prvního cyklu. Ve výsledku je uvedeno, které skupiny se stihly načíst. Při výpadku se záznam označí jako částečný.

## Krátký test · 11 skupin

1. Auto bezpečně odstav [venku mimo garáž](https://www.cdc.gov/carbon-monoxide/about/index.html). Připoj svůj stávající převodník K-line k autu a datovým USB k notebooku. Ostatní diagnostické programy zavři. Notebook nech otevřený a vzhůru.
2. Spusť **FeliciaDiag-Sber.exe** a v první záložce **Sběr dat** vyber **Krátký test · 11 skupin**. Klikni na **Spustit sběr**. Volba verze čipu je jen poznámka. Pokud si nejsi jistý, ponech „Neznámá“.
3. Nastartuj a nech motor běžet na volnoběh. Pokud už běží, není potřeba startovat znovu. Program vybere převodník sám. Počítej přibližně se čtyřmi minutami po potvrzení otáček včetně navazování spojení. Pro první test není potřeba vyjíždět. Na hlavní stránce uvidíš počty vzorků po skupinách. Celkový počet vzorků zahrnuje i čekání na motor, přehled skupin pouze hlavní měření.
4. Po zeleném **Hotovo** stiskni **Ukázat výsledný ZIP**. Přenes soubor `Felicia_…zip` na hlavní PC, například přes flashku. Vlož jej do tohoto chatu nebo do složky `09_Diagnostika_C3/Zaznamy`. Data se nikam automaticky neposílají.
5. Pokud se měření přeruší, vezmi i neúplný ZIP. Při chybě zápisu uchovej celou složku pokusu. **Zastavit a uložit** ukončí záznam předčasně, dokončení aktuálního bloku může trvat několik sekund.

**Ukázka bez auta** používá vymyšlené vzorky. Nevstupuje na USB a používá oddělené soubory `UKAZKA_…zip`. K rozboru vozidla přenes soubor začínající `Felicia_`.

## Co program dělá

Po kliknutí vyčká až pět minut na jediný odpovídající převodník podle USB VID, PID a jeho sériového čísla. Nezáleží na čísle COM. Jiné porty nezkouší. Po USB ověří odpověď FL1. V každé relaci si firmware nejprve vyžádá identifikaci motoru na adrese 01 a měřené skupiny povolí jen pro 047 906 030 N. Při chybě komunikace nepoužívej jiný COM naslepo.

Pro potvrzení běhu se čeká na dvě po sobě jdoucí hodnoty otáček alespoň 400 ot/min ve skupině 005, případně 004, pokud 005 není dostupná. Jde o kritérium záznamníku. Když před identifikací ECU neodpovídá, po krátké pauze zkusí spojení znovu. Toto čekání je časově omezené. Rychlý děj během samotného startování nemusí K-line zachytit.

Následující pořadí platí pro krátký test.

| Část | Skupiny | Doba sběru bez inicializace |
|---|---|---:|
| Diagnostické časování | 018 | 15 s |
| Korekce při klepání | 015 a 016 | 35 s |
| Signál snímače klepání | 017 | 10 s |
| Závady, teploty, vstřik a směs | Čtení závad, 005, 004, 007, 011, 012 | 5 × 10 s |
| Teplota vody, napětí sondy a stavové bity | 001 | 10 s |
| Poloha klapky a povel pohonu | 003 | 10 s |
| Zatížení, vstřik a klapka | 004 a 007 | 45 s |
| Teploty a napětí na konci | 005 | 10 s |

Program mezi částmi znovu navazuje relaci s ECU. Časy bloků jsou různé. Záložky Živá data, Paměť závad a Informace o ECU zobrazují údaje z aktuálního nebo posledního pokusu. Přepnutí záložky měření nezastaví. Aplikace neposílá příkazy k mazání chyb, základnímu nastavení, adaptacím ani programování.

Výsledky jsou ve složce `Zaznamy` vedle EXE, při nemožnosti zápisu v `%LOCALAPPDATA%/FeliciaDiag/Zaznamy`. U krátkého testu se po každé části aktualizuje průběžný ZIP stejného pokusu. **Hotovo** u krátkého testu označuje přijetí všech plánovaných skupin a úspěšnou kontrolu archivu. Při chybě K-line nebo odpojení zařízení se ukládá důvod ukončení. Některé hodnoty mohou zůstat pouze v surovém tvaru.

## Měřené hodnoty VAG-COM 409.1

V záložce **Živá data (08)** vyber řádek, například 018.4. Tabulka ukazuje poslední hodnotu Simosu, původní bajt v šestnáctkové soustavě a čas převodníku. Pod ní je přiřazení ke kódu ECU a samostatný model toho, co by zobrazila česká 409.1. Každá skupina má vlastní čas měření. Pomlčka znamená, že hodnota zatím nepřišla.

- **01 Motor** je adresa jednotky. **08** je označení [měřených hodnot ve VAG-COMu](https://www.ross-tech.com/vag-com/tour/m-blocks.html). [Firmware](esp32/FeliciaLogC3/FeliciaRead.h) používá pro konkrétní skupinu čtecí dotaz KW1281 29h. Například pro desítkovou skupinu 018 následuje bajt 12h. Pole .4 určuje čtvrtý bajt hodnot F4. Adresy paměti uvedené v tabulce slouží pouze k vysvětlení původu dat.
- [Profil](../03_Analyzy/RE_2026-12-16/VAG_4091_Simos.md) spojuje 24 skupin ve čtyřech referenčních obrazech Simos s převody české verze 409.1. ESP32 s firmwarem 1.0 dovoluje vyžádat 11 z nich, dohromady 44 polí. Samotné EXE další skupiny na této desce nepovolí. U odpovědi E7 se používá vlastní popis a položky převodu F4 zůstanou prázdné.
- **018.4** v tabulce zůstává bajtem q. Model 409.1 používá typ 8F s parametrem 38. Například pro q = 33 ukáže −36,1°. Vyjádření vnitřního povelu E2C5 má v tomto případě rozsah 115–118. Úhel jiskry vůči HÚ z tohoto údaje určit nelze.
- **Tlak** je v interní stupnici E258 po 0,5 kPa. Obecný údaj pro typ 98 se nesmí číst jako tlak. Číselný model 011.3 neurčuje skutečný násobitel vstřiku. Signál 017 sám nepotvrzuje klepání.

## Rozbor na hlavním PC

Od 1.2 obsahuje každý ZIP také [export](pc/vag4091.py) `vag_4091.csv` s jedním řádkem na každé přijaté pole platného vzorku. Při kontrole se sestaví znovu z přenosu a porovná se po bajtech. Pro starší ZIP lze ze stejných dat vytvořit nový soubor volbou `--vag-csv "prehled_vag.csv"`. Původní stav měření a časové mezery zůstanou zachované. Nevyžádané nebo chybějící skupiny se nedoplňují.

[Kontrolní skript](pc/check_trip.py) spouštěný z kořene repozitáře příkazem `python -B -X utf8 09_Diagnostika_C3/pc/check_trip.py "cesta_k_zipu"` načte archiv bez rozbalení, ověří SHA-256, porovná bajty TXT a CSV a vypíše čas, počty, závady, rozsahy a počet vzorků stavu 007.4 = 0001. Archiv obsahuje `prehled.txt`, `jizda.json`, `sha256.json` a na každou relaci `prenos.txt`, `mereni.csv` a `souhrn.json`. Před vyhodnocením zkontroluj zdroj AUTO a výsledný stav. Studené a teplé vzorky posuzuj samostatně. Z volnoběhu nelze potvrdit výkon při plné zátěži. [Omezení předstihu a směsi](../03_Analyzy/RE_2026-12-19/virtualni_V4/V4.md)

Přidáním `--csv "novy_soubor.csv"` vznikne po kontrole samostatná tabulka. Existující soubor se nepřepíše. U starších ZIPů zůstávají `result`, `samples`, `groups`, `missing` a `raw_only` podle původního programu. Položka `recovered_from_raw` uvádí dodatečně převedené odpovědi. Počty po novém převodu jsou v `after_replay`, rozsahy v `observed_ranges` a chybějící skupiny ve `still_missing`. Jedna odpověď odpovídá jedné skupině. Při nulovém počtu vzorků 007 nelze rozhodovat o zátěži.

## Co změnila verze 1.1

- [Čtení USB](pc/capture.py) ponechá neúplný řádek do dalšího čtení. [pySerial](https://pyserial.readthedocs.io/en/latest/pyserial_api.html#serial.Serial.read_until) může po vypršení limitu 220 ms vrátit jen začátek zprávy. Program při čekání dál potvrzuje spojení s ESP a umožňuje zastavení. Stále platí limit 256 bajtů a při měření 12 s bez celé zprávy. Slepené řádky se dvěma značkami FL1 se odmítnou. Počet složených řádků je v `usb_joined`.
- [Převod skupin](pc/metrics.py) rozlišuje vlastní hlavičku 02 a převod podle uloženého [profilu ROM](../03_Analyzy/RE_2026-12-16/profil_4091cz.json). Na `19540` se načte číslo skupiny. Stav `E40B=90h` pošle popis 02. Po přechodu na stav 7 na `19808` může další dotaz 29h přejít přes `1981A` rovnou na F4 v `19848`. Dispečer od `1985A` vybírá podle právě žádané skupiny. Číslo skupiny ve zprávě FL1 přidává firmware C3.
- Bez vlastní hlavičky lze převést jen následující skupinu v odpovídajícím pořadí profilu 2, 3, 4 nebo 5. Vyžaduje se konkrétní sekvence identifikace 047906030N / SIMOS 2P / 7014 nebo 7016, odpovídající první hlavička, platné čtyřbajtové F4 a souvislá čísla odpovědí po dvou modulo 256. Při rozporu se tato možnost do konce relace vypne. Skupina s jinou hlavičkou zůstane surová. Číslo verze v identifikaci neověřuje obsah celého čipu.
- V živých datech i v CSV je uveden původ převodu. V ZIPu udává `rom_samples` počet vzorků podle profilu ROM. U 011.3 zůstává přímo bajt z odpovědi. Diagnostický kód `19B80–19B8A` odesílá horní bajt po XOR s 8000h, obecný přepočet zobrazovače by byl zavádějící jako násobitel vstřiku.

## Sestavení a kontrola

- [Okno Windows](pc/autodiag.py) · [řízení měření](pc/trip.py) · [testy](tests/test_trip.py) · [sestavení](build_auto.ps1).
- Sestavení z adresáře `09_Diagnostika_C3` přes `.\build_auto.ps1` používá Python, pyserial a PyInstaller. Nepřepisuje firmware ani soubory ECU.
- Lokálně prošlo 50 testů včetně [testů jízdy](tests/test_road.py) a [výpočtu G28](tests/test_crank.py). V zabaleném EXE byly ověřeny ukázky všech pěti režimů. Ověřené jsou přechody mezi relacemi, zastavení za běhu, simulované výpadky USB a kontrola jízdních tabulek proti přenosu. Verze 1.4 dosud nebyla vyzkoušena na autě. Import G28 byl testován na syntetických časových průbězích.
- SHA-256 vydaného EXE je `0edee95c9351e27afbbee7c32f2a293198bbfab9b2ae1b90cab947545c6915eb`.
