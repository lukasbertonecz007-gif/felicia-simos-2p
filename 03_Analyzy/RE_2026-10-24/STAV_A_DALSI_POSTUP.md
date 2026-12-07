# Stav ověření map 5WP4326 k 24. 10. 2026

> Pokračování 3.–4. 11. 2026: nalezena skutečná diagnostická cesta, přiřazené veličiny v RAM a katalog rozšířený na 12 struktur. Aktuální výsledek je ve [VYSLEDEK_ROZBORU.md](../RE_2026-11-03/VYSLEDEK_ROZBORU.md). Text níže zachovává dřívější stav.

Primární cíl je vlastní standardní jednotka 5WP4326; 5WP4329 s klimatizací a stažený OK4326 jsou srovnávací obrazy. Hotový mappack s ověřenými fyzikálními jednotkami ještě není doložen. Následující závěry rozlišují shodu bajtů, statický program a skutečný běh ECU.

Po dodání osmi fotografií AC desky: procesor a potisk krystalu jsou potvrzené obrazem, nastavení hodin ani shoda osazení se standardní deskou zatím ne. [Výsledek prohlídky PCB a další důkazy](pcb_photos/VYSLEDEK_FOTEK_PCB.md).

## Co je nově potvrzené

**CRC kalibrační oblasti je nalezené v programu a nezávisle přepočtené.** Reflektovaný CRC-16 používá polynom `0xA001`, počáteční stav čte jako little-endian word z `0x10044` (v těchto obrazech `0x3038`), počítá bajty `0x10000–0x125E9` včetně a porovnává s LE wordem na `0x125EA`. Počítaná oblast má 9 706 B a obsahuje hlavní tabulku `0x11EAC`.

| Obraz | Vypočtený i uložený CRC |
|---|---:|
| Vlastní 5WP4326 | `A3CB` |
| Referenční OK4326 | `A3CB` |
| Vlastní AC4329 | `6006` |
| Archivně ověřený 50.TUN | `D54B` |

Jde o čtyři soubory a tři různé obsahy kontrolované oblasti: vlastní a referenční 4326 mají horní polovinu shodnou. Podmíněná aktivace kontroly vychází ze stavů RAM `E234`; následky neshody pro motor zatím nejsou doložené. [Instrukční důkaz](checksum_candidates.md), [výsledky](checksum_verification.json), [skript pouze pro výpočet](../../04_Skripty/verify_c166_crc_2026_10_24.py).

**Rozsah CRC prošel i zápornými kontrolami.** Dva ekvivalentní výpočty souhlasily ve všech 16 případech nad čtyřmi obrazy. Překlopení jednoho bitu tabulky `0x11EAC` zneplatní porovnání; změna bajtu `0x04110` CRC nezmění; změna uloženého checkwordu způsobí neshodu při stejném vypočteném CRC. Změny existovaly jen v operační paměti testovacího procesu, žádný upravený BIN se neuložil. Hash všech čtyř originálů zůstal stejný. [Kontroly rozsahu](checksum_scope_checks.json), [reprodukce](../../04_Skripty/verify_c166_crc_scope_2026_10_24.py).

**Za výpočtem mapy je nalezená cesta k časovači CAPCOM.** V referenčním programu vede cesta z `E0F0` do `E0E6/F740`; příslušné instrukce čtení a zápisu jsou zachované i ve vlastním obrazu. Celá rutina však ve vlastním obrazu obsahuje i bloky FF, takže její souvislé provedení tím není potvrzené. Podmíněná obsluha přerušení CC0 a CC3 používá `F740 + T1` pro zápis do compare registrů; manipuluje také CPU piny `P2.0` a `P2.3`. Startup nastavuje T1 na `fCPU/64`, tedy periodu jednoho kroku `64/fCPU`. To podporuje výklad časového mezivýsledku, ale neurčuje fyzikální jednotku samotné tabulky ani zapojení pinu ke konkrétnímu akčnímu členu. [Raw bajty, vektory a podmínky](capture_compare_path.md).

## Krystal a absolutní čas

Uživatel 24. 10. 2026 opsal označení krystalu **`8.0000`**; jde o uživatelem hlášený údaj odpovídající nominálním 8 MHz, nikoli o změřený takt CPU. Propojení této součástky na XTAL piny procesoru nebylo trasováno.

C167CR/SR volí zdroj a násobení hodin přes `CLKCFG = RP0H.7–5`, které se zachytí z pinů `P0.15–13` při dlouhém hardwarovém resetu. Označení krystalu samo nevybírá jednu z těchto konfigurací. Absolutní převod na mikrosekundy proto zatím není přiřazen. Zdroj: [Infineon C167CR/SR datasheet, tabulka 15](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf), [User's Manual, kapitola 6.2](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf).

Podmíněné příklady pro skutečný 8MHz vstup: násobič ×2 znamená CPU 16 MHz a krok T1 **4 µs**; ×2,5 znamená CPU 20 MHz a krok **3,2 µs**. Žádná z těchto variant není potvrzená pro desku. Potvrzený typ SAK-C167SR-LM má podle produktové tabulky datasheetu maximum 25 MHz; obecný násobič ×4 by s 8MHz vstupem dal 32 MHz, tedy hodnotu mimo specifikaci této varianty. Nelze ho převzít jako domnělý výchozí takt ECU. Baudový dělič ve startupu také není jednoznačný důkaz taktu. [Rozbor hodin a resetového latchu](clock_mode_evidence.md).

## Co zůstává otevřené pro ladění

| Oblast | Doložený stav | Potřebný další důkaz |
|---|---|---|
| Šest struktur, 572 buněk | Offsety, typy, osy, pořadí a raw interpolace; porovnání obrazů | Fyzikální role a jednotky vstupů i výsledků |
| `0x11EAC`, 16×16 u16 LE | Lookup a návazné škálování; část kódu odpovídající tabulce v referencích | Spojit výsledek s měřenou veličinou a výstupem ECU |
| CAPCOM | Statická podmíněná cesta `E0F0 → E0E6/F740 → T1/CC0/CC3` | Takt, runtime stav a fyzické zapojení výstupů |
| Vlastní 4326 a bloky FF | Opakovaná čtení stejná; 32 celých 64B FF bloků oproti referenci | Vysvětlit společně funkční auto, ROM mapování a rozdíl v čtení |
| Diagnostika | ASC0 RX/TX a buffery v referenci; zdroj uživatelova programu na tomto PC není | Konkrétní vazba diagnostické hodnoty na RAM a její převod |

CRC **nekontroluje bloky FF v dolní polovině obrazu**. Jeho shoda proto neřeší rozdíl 2 037 bajtů oproti referenčnímu 4326 ani neprokazuje úplnost celé EPROM. Vlastní `0x4110` je FF, přesto do odpovídající reference vede doložený statický dispatch. Svědectví uživatele o normálním provozu je součást důkazů; zatím neurčuje příčinu rozdílu. Žádné FF se nedoplňovalo z internetu.

Tabulka `0x111BA` není potvrzená jako předstih. Staré popisky T3 v její cestě jsou chybou bitového adresování disassembleru; skutečné adresy jsou RAM `FD42`. Nově nalezená cesta CC0/CC3 je samostatný důkaz založený na jiných instrukcích a skutečných periferních adresách.

## Navazující podklady

- [Katalog šesti struktur a původní aritmetické důkazy](../RE_2026-10-23/CO_DAL_MAPY.md).
- [Strojově čitelné tabulky, osy, hodnoty a hash](../RE_2026-10-23/offline_next/structures/verified_structures.json).
- [Omezený průchod diagnostickým kódem](diagnostic_handler_candidates.md).
- [Možnosti nezávislého čtení programátoru a jejich neověřené části](independent_reader_options.md).
- [Další odhalené chyby dekodérů a tabulky výrobce](ERRATA_DEKODERU_A_TABULEK.md).

Druhé dekódování CRC a vybraných timer instrukcí v Ghidře potvrdilo raw instrukce včetně `EXTS #1` a `XOR #A001`. Export paměti odpovídá celému AC4329 BIN bajt po bajtu, 317 řádků exportu souhlasí se zdrojem a oba vstupní hashe zůstaly stejné. Automatický dekompilát timerů obsahuje chyby toku, proto není důkazem jejich chování. Přestože byl projekt otevřen `-readOnly`, Ghidra změnila dvě podpůrné zálohové položky v projektu; hlavní programová databáze a vstupní obrazy zůstaly stejné. [Přesné kontroly a omezení](crc_timer_ghidra/verification.json).

Toto pokračování použilo pouze lokální analýzu. Obsah čipu, originálních obrazů ani nastavení programátoru se neměnil.
