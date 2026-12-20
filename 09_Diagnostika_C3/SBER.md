# FeliciaDiag · Sběr dat na notebooku

**[Stáhnout FeliciaDiag-Sber.exe](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/raw/refs/heads/main/09_Diagnostika_C3/FeliciaDiag-Sber.exe)** · Windows x64 · 20. 12. 2026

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

## Sestavení a kontrola

- [Okno Windows](pc/autodiag.py) · [řízení měření](pc/trip.py) · [testy](tests/test_trip.py) · [sestavení](build_auto.ps1).
- Sestavení z adresáře `09_Diagnostika_C3` přes `.\build_auto.ps1` používá Python, pyserial a PyInstaller. Nepřepisuje firmware ani soubory ECU.
- Na hlavním PC proběhlo 13 testů automatického sběru a 8 testů původního rozhraní. V zabaleném EXE byly ověřeny ukázkové měření, zobrazení živých hodnot a kontrola ZIP se 114 syntetickými vzorky. Nová verze zatím nebyla vyzkoušena s autem.
- SHA-256 vydaného EXE je `a7ef27efd263309aceb542a478d3fadd0d67e28f681ed5352bc8f0986dd7a305`.
