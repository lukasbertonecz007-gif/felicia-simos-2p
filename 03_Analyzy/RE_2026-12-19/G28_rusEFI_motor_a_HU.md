# Na kterém motoru byl zkoušen dekodér rusEFI a jak byla určena HÚ

19. 12. 2026 · Felicia 1.3 MPI, 136M / AMH, Simos 2P 5WP4326

**V konfiguraci připojené k autorovým říjnovým logům je zapsáno 136B.** Kód motoru při listopadové zkoušce, skutečné osazení setrvačníku a způsob určení mechanické HÚ zůstávají nedoložené. V opravené šabloně vychází při nulové uživatelské korekci konec souvislého výřezu na 0°. Není doloženo, že na testovaném autě tato korekce činila nulu.

[Ověřený výpis z XML](G28_rusEFI_1709.json) · [Přepočet šablony a oscilogramů](G28_5V_HU.md) · [Povel relé J17](G28_J17.md)

## Jak spolu souvisí fórum, konfigurace a oprava

V [diskuzi rusEFI o synchronizaci](https://rusefi.com/forum/viewtopic.php?f=17&t=2827) je 17 příspěvků, z toho 12 od DOBSOTOMI. Zkontrolovány veřejné texty příspěvků 50050, 50053, 50058, 50059, 50061, 50068, 50070, 50072, 50074, 50087, 50089 a 50100. Stejný účet odkazuje na dva konkrétní záznamy i na výslednou změnu kódu. To je přímá vazba mezi podklady i přes rozdílné přezdívky na fóru a GitHubu.

| Datum 2024 | Záznam | Co skutečně dokládá |
|---|---|---|
| 13. října | [50050](https://rusefi.com/forum/viewtopic.php?p=50050#p50050) | Autor uvádí původní 5V Hallův snímač a vstup desky uaEFI. Popisuje potíž se synchronizací při startování. |
| 18. a 19. října | [50061](https://rusefi.com/forum/viewtopic.php?p=50061#p50061) a [50070](https://rusefi.com/forum/viewtopic.php?p=50070#p50070) | Odkazy na [log 1429](https://rusefi.com/online/view.php?log=1429) a [log 1431](https://rusefi.com/online/view.php?log=1431). Oba přiřazují uživatelsky zvolenou [konfiguraci 1709](https://rusefi.com/online/view.php?msq=1709). Automaticky rozpoznaná konfigurace je na obou stránkách vedena jako neznámá. |
| 23. října | [Komentář Tomika012345 u návrhu 6995](https://github.com/rusefi/rusefi/pull/6995#issuecomment-2433501222) | Autor píše o měření hran na autě. Udává i polohy vůči HÚ, bez popisu stanovení nuly. Ve výčtu nesedí všechny součty. |
| Před opravou | [50074](https://rusefi.com/forum/viewtopic.php?p=50074#p50074) a [50087](https://rusefi.com/forum/viewtopic.php?p=50087#p50087) | Opakovaná kontrola se týká umístění malého zubu na opačném konci výřezu. Autor zmiňuje fotografii motoru se setrvačníkem. Příloha je pro hosta nepřístupná. |
| 1. a 2. listopadu | [Přijatá oprava 7023](https://github.com/rusefi/rusefi/pull/7023) a [50100](https://rusefi.com/forum/viewtopic.php?p=50100#p50100) | Autor změny uvádí zkoušku na fungujícím autě a volbu sestupné hrany v TunerStudiu. Na fóru je tím uzavřena závada synchronizace. [Obrázek autora](https://github.com/user-attachments/assets/bef3c286-f449-424f-b8c4-64f370540d77) značí HÚ u události 5. Chybí nezávislý záznam polohy pístu. |

[Veřejný přehled auta](https://rusefi.com/online/index.php?user_id=2465&vehicleName=Felicia+1.3+MPI) obsahoval jednu konfiguraci a čtyři logy z 18.–19. října. Přímé odkazy na stažení logů 1428–1431 vracely při kontrole HTTP 404. Hodnocení logů se opírá jen o veřejné stránky s jejich popisem. Samotné XML konfigurace šlo načíst a zkontrolovat.

## Motor a starší nastavení

[Původní XML 1709](https://rusefi.com/online/download.php?msq=1709) má 187 645 bajtů a podpis firmwaru `rusEFI master.2024.10.13.uaefi.2390121378`. [Výpis 13 polí](G28_rusEFI_1709.json) obsahuje SHA-256 zdroje, názvy, jednotky a řádky v původním XML. Stanovení motoru stojí na textových údajích, které rusEFI používá [k popisu vozidla](https://github.com/rusefi/rusefi/blob/c8a160a8f884c633deab00478eb344f3fe92d7dc/firmware/integration/rusefi_config.txt#L1020-L1022).

- Řádky 625–627 uvádějí `Skoda`, `136B` a `Felicia 1.3 MPI`. Řádek 260 uvádí 1,296 l, zatímco webový přehled zobrazuje 1,40 l. Z těchto hodnot nerozhoduji o skutečném objemu.
- [Škoda, Motor 1,3 l, tabulka 00-2](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=8) uvádí u 136B Mono-Motronic a u 136M Simos 2P. [Montáž setrvačníku, 13-18](https://milos.wrp.cz/rock/felicia/1_3l.pdf#page=24) výslovně odlišuje drážky u 136B a provedení se zubem u 136M. Výrobní kód bloku, použitý setrvačník ani původ převodovky žádný z citovaných příspěvků nepotvrzuje. Záměna popisku i přestavba zůstávají možnostmi.
- Řádek 95 uvádí kompresní poměr 9,0. Ten odpovídá [obecnému výchozímu nastavení rusEFI](https://github.com/rusefi/rusefi/blob/c8a160a8f884c633deab00478eb344f3fe92d7dc/firmware/controllers/algo/defaults/default_base_engine.cpp#L80). K identifikaci motoru jej nepoužívám.

## Proč z čísel 30°, 6° a 0° nevychází měření HÚ

| Pole v XML | Význam při ověření |
|---|---|
| `globalTriggerAngleOffset = 30°`, ř. 284 | [Výchozí hodnota desky uaEFI](https://github.com/rusefi/rusefi/blob/c8a160a8f884c633deab00478eb344f3fe92d7dc/firmware/config/boards/hellen/uaefi/board_configuration.cpp#L75-L85) je 0°. Říjnových 30° je přídavný posun, který se [sčítá s hodnotou daného dekodéru](https://github.com/rusefi/rusefi/blob/c8a160a8f884c633deab00478eb344f3fe92d7dc/firmware/controllers/math/engine_math.h#L43-L47). Jeho původ nelze určit. |
| `crankingTimingAngle = 6°`, ř. 275 | Hodnota odpovídá [výchozí konstantě 6](https://github.com/rusefi/rusefi/blob/c8a160a8f884c633deab00478eb344f3fe92d7dc/firmware/controllers/algo/defaults/defaults.h#L19), kterou [přebírá startovací nastavení](https://github.com/rusefi/rusefi/blob/c8a160a8f884c633deab00478eb344f3fe92d7dc/firmware/controllers/algo/defaults/default_cranking.cpp#L15). Nedokládá polohu G28. |
| `fixedTiming = 0°`, ř. 941 | Řádek 281 uvádí `timingMode = dynamic`. Hodnota pro pevný režim neprokazuje, že jej autor použil nebo co ukázal stroboskop. |

Řádky 299 a 706 uvádějí `Skoda Favorit` a `Rising`. V [dobovém zdroji z 13. října](https://github.com/rusefi/rusefi/blob/c8a160a8f884c633deab00478eb344f3fe92d7dc/firmware/controllers/trigger/decoders/trigger_vw.cpp#L12-L25) je `tdcPosition = 180 − 46`. V [opravě z 1. listopadu](https://github.com/rusefi/rusefi/blob/0251c4f1d526c3b0e563c34a334526a2767a9158/firmware/controllers/trigger/decoders/trigger_vw.cpp#L12-L25) je `180 + 47` a jiné rozložení hran. Údaj o datu firmwaru není otisk konkrétního sestavení. Nelze spojit říjnový posun s listopadovým dekodérem ani automaticky nastavit finální posun na nulu.

[Dokumentace rusEFI](https://wiki.rusefi.com/How-Do-I-Set-My-Trigger-Offset/) popisuje kontrolu pevného časování stroboskopem proti značce na motoru. Ve zveřejněném popisu konkrétního testu není potvrzen takový postup, úchylkoměr ani společný záznam hrany G28 a mechanické HÚ. Původní [diskuzi z roku 2021](https://rusefi.com/forum/viewtopic.php?f=5&t=1937) založil jiný přispěvatel. Jeho nejistotu o umístění zubu nelze připisovat autorovi listopadové opravy.

**Pro projekt 4326 zůstává 0° podmíněným modelem.** Pro shodu s konkrétní 136M by bylo potřeba potvrdit osazení a získat pozici skutečného vzestupu signálu vůči nezávisle určené HÚ. Samotná kontrola jiskry stroboskopem ještě nezaznamená elektrickou hranu G28. Stav `111BA` se nemění, inventář 172/184.

## Připravený dotaz k opravě 7023

Následující návrh nebyl odeslán.

> Hi, thanks for contributing the Škoda trigger fix in #7023. Was the test engine a stock 781.136M / AMH, a 136B with an MPI flywheel, or another combination? Do you know the flywheel part number and gearbox type?
>
> How did you establish the TDC mark at event 5 in your drawing? Was it measured against a piston or pulley reference, checked with a timing light, or inferred from the tooth pattern? Which trigger edge and global trigger angle offset did you use in the final working tune? A trace of the stock Hall signal with an independent TDC mark for cylinders 1 and 4 would be particularly helpful.
