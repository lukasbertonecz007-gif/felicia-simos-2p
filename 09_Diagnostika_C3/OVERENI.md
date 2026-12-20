# Felicia Log C3 · Kontrola před prvním spojením s autem

19. 12. 2026 · Lokální verze 1.0 · [Návod](README.md) · [První měření](../06_Poznamky/Prvni_zaznam_K_line_4326.md)

**20. 12. 2026 · Nahrání Felicia Log C3 1.0 na COM10 a ověření USB.** Předchozí kontrola z 19. 12. byla čistě softwarová. Připojení k autu, časování na K-line, odezva ECU a skutečná frekvence vzorků zůstávají neověřené.

Deska ESP32-C3 rev. 0.4 se 4 MB flash byla rozpoznána podle času připojení, sériového čísla a MAC z esptool 5.1.0. Lokální záloha celé paměti před zápisem je v adresáři `Zalohy_ESP/2026-12-20_COM10_pred_FeliciaLog`, který je vynechaný z Gitu. SHA-256 souboru `puvodni_flash_4MB.bin` je `28180431f0de5f017b31059e851800e19f6841b937059eb16916d9e064b10283`.

Zavaděč, tabulka oddílů i boot_app0 se shodovaly. Zapsána jen aplikace od 0x10000. Zpětné čtení všech 308 160 bajtů souhlasí po bajtech i podle SHA-256 `2e5d58786ae0420710839e2be79bf17d12a949ec48fcaa11577033e44454edf3`. Po restartu třikrát přišlo `FL1|READY|1.0|4|5|9600` na místní dotaz `?`. Žádný příkaz k navázání relace s vozem nebyl odeslán. Port byl uvolněn.

## Rozdíl proti původnímu projektu

V [původním zdroji pro ESP32](https://github.com/lukasbertonecz007-gif/Diagnostika-Felicia-1.3MPI-arduino-/blob/77783b7e7a4066c4b408a469ce9657bc96559828/arduino/Diagnostika_Felicia_KLine_ESP32/Diagnostika_Felicia_KLine_ESP32.ino) zůstala stará hlavička s 2/1. Kód a provozní dokumentace určují UART1, výstup GPIO 4, vstup GPIO 5. Nový firmware zachovává polaritu, echo, časování pomalého připojení a pevnou adresu 01. Zprávy jsou omezené na čtení závad a měřených hodnot, potvrzení a ukončení komunikace. Nepřenášejí se libovolné příkazy z počítače.

Původní funkce readRawGroup přijímala pouze E7. Pro tvar 02 a následné F4 používáme opakované čtení stejné skupiny podle příkladu [KLineKWP1281Lib](https://github.com/domnulvlad/KLineKWP1281Lib/blob/main/examples/03.Full_measurement_test/03.Full_measurement_test.ino) z místní verze 2.2.1 a [profilu odvozeného pro 4326](../03_Analyzy/RE_2026-12-16/VAG_4091_Simos.md). Shoda hlaviček jedenácti skupin byla ověřena ve vlastním obrazu, OK4326, AC4329 a 5WP4352. To nepotvrzuje, která odpověď dorazí na konkrétním autě.

## Výsledky

- Arduino CLI s esp32:esp32 3.3.7, ESP32C3 Dev Module, CDC zapnuté a 4 MB flash. Překlad uspěl, 308 010 B programu a 14 488 B globálních proměnných.
- [Hostitelský test](tests/firmware_test.cpp) spustil skutečné funkce firmwaru nad simulovanou sériovou linkou. Kontroluje odeslané bajty, jiné ID, více identifikačních bloků, závady, hlavičku, F4, E7, prázdnou skupinu, stop, přetečení hodin, špatné echo, neplatný konec či délku a pořadí bloků. Test zákazu jiných typů a skupin běží bez přístupu k portům.
- [Osm testů PC](tests/test_logger.py) zahrnuje vazbu na výstup hostitelského testu, všech 11 × 4 × 256 případů převodu F4, chybějící či cizí hlavičky, původní firmware, předčasné zastavení a nesoulad profilu.
- Zabalené EXE vytvořilo a znovu přečetlo 280 syntetických vzorků. TXT se shoduje po bajtech, všech 289 datových řádků CSV kromě označení původu. Při ručním zastavení ukázky se zachoval souhrn STOP. Kontrola na šířkách 1 280, 360 a 320 px zahrnovala přepnutí veličiny a kontrolu mapy.
- Výpočet polohy používá jen shodnou hlavičku a dvě veličiny jedné odpovědi F4. V syntetickém bodě 4 000 ot/min a 92 kPa je základ 11EAC v sérii 1 898 a ve V3 1 956. Srovnává se s [modelem vstřiku](../03_Analyzy/RE_2026-12-17/srovnani_4326.md) před korekcemi. Zvolený štítek verze se z ECU automaticky nezjišťuje.

## Identifikace sestavení

ZIP uložený vedle tohoto dokumentu obsahuje EXE, firmware pro C3, jeho zdroj, návod a seznam SHA-256. Po sestavení byla ověřena integrita archivu i jednotlivých souborů.

| Soubor | SHA-256 |
|---|---|
| FeliciaLog-C3.zip | 4304ad3734443040f9309f63f7522cc4422b6b57afada6de1eb5805226b25ddf |
| FeliciaLog.exe | 0eec6216a389d4b5ba43117b055c9655ed828a850ea9c9060200e0d7546d3fd2 |
| FeliciaLogC3.merged.bin | 86e5e3bcb7e890c4d1b0fc8908fef46687d20fef5358e8224afcea1a8bbbbe89 |
