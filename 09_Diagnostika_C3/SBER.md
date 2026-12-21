# FeliciaDiag · Sběr dat na notebooku

**[Stáhnout FeliciaDiag-Sber.exe](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/raw/refs/heads/main/09_Diagnostika_C3/FeliciaDiag-Sber.exe)** · Windows x64 · verze 1.1 · 21. 12. 2026

Pokud se dříve objevila zpráva „Přerušená USB zpráva“, zavři původní aplikaci a na notebooku vyměň jen EXE. Název okna začíná **FeliciaDiag 1.1**. Firmware na desce zůstává Felicia Log C3 1.0. Předchozí ZIP zachovej.

Na notebook stačí jediné EXE z privátního repozitáře. Aplikace běží bez internetu, Codexu, instalace Pythonu a bez dalšího přehrávání desky. Je to samostatná měřicí verze ve stylu [původní diagnostiky FeliciaDiag](https://github.com/lukasbertonecz007-gif/Diagnostika-Felicia-1.3MPI-arduino-/blob/77783b7e7a4066c4b408a469ce9657bc96559828/pc/FeliciaKLineDiagApp/FeliciaKLineDiagApp.cs). Používá již nahraný [Felicia Log C3 1.0](OVERENI.md). Původní program zůstal zachovaný.

## U auta

1. Auto bezpečně odstav [venku mimo garáž](https://www.cdc.gov/carbon-monoxide/about/index.html). Připoj svůj stávající převodník K-line k autu a datovým USB k notebooku. Ostatní diagnostické programy zavři. Notebook nech otevřený a vzhůru.
2. Spusť **FeliciaDiag-Sber.exe** a v první záložce **Sběr dat** klikni na **Spustit sběr**. Volba verze čipu je jen poznámka. Pokud si nejsi jistý, ponech „Neznámá“.
3. Nastartuj a nech motor běžet na volnoběh. Pokud už běží, není potřeba startovat znovu. Sleduj rostoucí počet vzorků. Program vybere převodník sám. Čtení po potvrzení otáček trvá obvykle zhruba tři minuty včetně navazování spojení. Pro první test není potřeba vyjíždět.
4. Po zeleném **Hotovo** stiskni **Ukázat výsledný ZIP**. Přenes soubor `Felicia_…zip` na hlavní PC, například přes flashku. Vlož jej do tohoto chatu nebo do složky `09_Diagnostika_C3/Zaznamy`. Data se nikam automaticky neposílají.
5. Pokud se měření přeruší, vezmi i neúplný ZIP. Při chybě zápisu uchovej celou složku pokusu. **Zastavit a uložit** ukončí záznam předčasně, dokončení aktuálního bloku může trvat několik sekund.

**Ukázka bez auta** používá vymyšlené vzorky. Nevstupuje na USB a používá oddělené soubory `UKAZKA_…zip`. K rozboru vozidla přenes soubor začínající `Felicia_`.

## Co program dělá

Po kliknutí vyčká až pět minut na jediný odpovídající převodník podle USB VID, PID a jeho sériového čísla. Nezáleží na čísle COM. Jiné porty nezkouší. Po USB ověří odpověď FL1. V každé relaci si firmware nejprve vyžádá identifikaci motoru na adrese 01 a měřené skupiny povolí jen pro 047 906 030 N. Při chybě komunikace nepoužívej jiný COM naslepo.

Pro potvrzení běhu se čeká na dvě po sobě jdoucí hodnoty otáček alespoň 400 ot/min ve skupině 005, případně 004, pokud 005 není dostupná. Jde o kritérium záznamníku. Když před identifikací ECU neodpovídá, po krátké pauze zkusí spojení znovu. Toto čekání je časově omezené. Rychlý děj během samotného startování nemusí K-line zachytit.

| Část | Skupiny | Doba sběru bez inicializace |
|---|---|---:|
| Závady, teploty, vstřik a směs | Čtení závad, 005, 004, 007, 011, 012 | 5 × 10 s |
| Zatížení, vstřik a klapka | 004 a 007 | 45 s |
| Korekce při klepání | 015 a 016 | 35 s |
| Diagnostické časování | 018 | 15 s |
| Teploty a napětí na konci | 005 | 10 s |

Program mezi částmi znovu navazuje relaci s ECU. Časy bloků jsou různé. Záložky Živá data, Paměť závad a Informace o ECU zobrazují údaje z aktuálního nebo posledního pokusu. Přepnutí záložky měření nezastaví. Aplikace neposílá příkazy k mazání chyb, základnímu nastavení, adaptacím ani programování.

Výsledky jsou ve složce `Zaznamy` vedle EXE, při nemožnosti zápisu v `%LOCALAPPDATA%/FeliciaDiag/Zaznamy`. Po každé části se přepíše pouze průběžný ZIP stejného pokusu. Původní soubory se ukládají průběžně. **Hotovo** označuje přijetí plánovaných skupin a úspěšnou kontrolu archivu, nikoliv bezchybný stav motoru. Při chybě K-line nebo odpojení zařízení se ukládá důvod ukončení. Některé hodnoty mohou zůstat pouze v surovém tvaru.

## Rozbor na hlavním PC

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
- Lokálně prošlo 19 testů automatického sběru a 8 testů původního rozhraní. Ověřené jsou rozdělené zprávy, vypršení limitu, nesouhlas hlaviček, přetečení pořadového čísla, převod staršího ZIPu a ukázka v zabaleném EXE se 114 syntetickými vzorky. Verze 1.1 dosud nebyla vyzkoušena na autě.
- SHA-256 vydaného EXE je `c3582084390c4f217c2fca5f1f7ce362461e37f1351807c17d3a7a28ef952f52`.
