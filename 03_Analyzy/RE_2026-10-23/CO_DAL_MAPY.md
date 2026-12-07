# Další rozbor map po ověření čtení

> Aktualizace 24. 10. 2026: CRC kalibrační oblasti už bylo nalezeno a přepočtem ověřeno. Přibyla také statická návaznost na CAPCOM. Aktuální důkazy a otevřené otázky jsou ve [STAV_A_DALSI_POSTUP.md](../RE_2026-10-24/STAV_A_DALSI_POSTUP.md). Níže je zachovaný stav k 23. 10.

23. 10. 2026. Cíl: doložené definice map standardní 5WP4326 a porovnání s 5WP4329, použitelné jako podklad pro pozdější ladění.

**Čtení T48 je opakovaně shodné. Další práce je přiřadit tabulkám skutečný význam a jednotky a doložit checksum. Kompletní ověřený mappack pro zápis ještě není hotový.** V tomto pokračování se programátor ani ECU neovládaly; původní BIN soubory zůstaly stejné.

## Co přibylo v tomto rozboru

Vznikl strojově čitelný katalog šesti struktur, celkem 572 buněk, s hlavičkami os, pořadím buněk, délkami, hashi a porovnáním tří obrazů. Data jsou čtená přímo z BIN. Všechny záznamy zatím ponechávají `raw_unit: UNKNOWN` a `semantic_status: UNPROVEN`.

| Offset v BIN | Struktura | Vlastní 4326 proti OK4326 | AC4329 proti vlastní 4326 |
|---|---|---|---|
| 0x11EAC | 16×16 u16 little-endian | Shodná | Shodná |
| 0x111BA | 16×16 u8 | Shodná | Shodná |
| 0x10D31 | 4 hodnoty u8 | Shodná | 4 změněné buňky |
| 0x10D35 | 3×8 u8 | Shodná | 11 změněných buněk |
| 0x11570 | 4×4 u8 | Shodná | 9 změněných buněk |
| 0x10C50 | 16 hodnot u8 | Shodná | Shodná |

Osy těchto struktur jsou mezi obrazy shodné. Tabulky zde mají neutrální názvy podle offsetu. Samotný tvar, shoda nebo změna tabulky nedokazuje, že jde o palivo, předstih nebo kompenzaci konkrétního příslušenství.

Katalog je v [verified_structures.json](offline_next/structures/verified_structures.json), souhrn v [structures_summary.csv](offline_next/structures/structures_summary.csv) a jednotlivé buňky v [table_cells_comparison.csv](offline_next/structures/table_cells_comparison.csv). Reprodukce: nový skript `04_Skripty/extract_verified_structures_2026_10_23.py`.

## Pořadí a výpočty

Helper pro hlavní 16×16 tabulku používá první osu jako řádky a druhou jako sloupce. Dvourozměrná interpolace provádí celočíselné mezikroky; staré výpočty s desetinnými čísly proto nejsou přesnou reprodukcí stejné posloupnosti.

Na vybraných skutečných instrukcích dvou skalárních helperů byl vytvořen malý instrukční model a porovnán s jejich algebraickým zjednodušením:

- `01:C106`: `min(65535, floor(u16(R12) * u16(R13) / 256))`; prošlo 10 121 případů.
- `01:C160`: `min(65535, floor(u16(R12) * u16(R13) / u16(R14)))` pro nenulové R14; prošlo 10 726 případů.

V návaznosti na hlavní tabulku tedy z kódu vychází:

```text
E0EE = výsledek lookupu tabulky 0x11EAC
E0F0 = min(65535, floor(E0EE * (2 * u8(E291)) / 256))
```

Tím je doložená raw aritmetika za uvedených podmínek, nikoli fyzikální jednotka výsledku. Model nebyl spuštěný na fyzickém C167 a neemuluje periferie, přerušení ani motor. Podrobnosti: [lookup_arithmetic.md](offline_next/lookup_arithmetic.md), [scalar_helper_checks.json](offline_next/scalar_helper_checks.json) a skript `04_Skripty/verify_simos_scalar_helpers_2026_10_23.py`.

## Důležitá oprava starých závěrů

Starý Perl disassembler má další chybu bitové adresace. Popisky `T3.9/T3.10` ve zkoumané cestě jsou ve skutečnosti **bity RAM 0xFD42.9/.10**. Nejsou důkazem přístupu k časovači T3. Dřívější předběžnou návaznost tabulky 0x111BA na timer-control jsme proto odvolali.

Nový kontrolní skript ověřil 27 konkrétních bitových instrukcí napříč třemi obrazy. Stejné operandové adresy potvrzuje Ghidra. Oprava a odkaz na pravidla výrobce jsou v [ERRATA_BIT_ADRESY.md](offline_next/ERRATA_BIT_ADRESY.md); starší vlastní reporty dostaly upozornění. Z tohoto nálezu nevyvozujeme jinou funkci mapy ani neopravujeme obsah EPROM.

## Procesor, dispatch a bloky FF

Uživatel potvrdil označení **SAK-C167SR-LM**. Dokumentace Infineon ho uvádí jako ROMless, takže vysvětlení přes interní programovou ROM tohoto procesoru není použitelné. Konkrétní zapojení externí paměti desky ale nebylo změřeno. Viz [architecture_sources.md](offline_next/architecture_sources.md).

Nově nalezená část programu načítá far ukazatele podle ID události z tabulky na CPU data adrese 0x18666 za předpokladu DPP2=6. Událost 0x11 ukazuje na 01:5160; uvnitř této rutiny je přímá volací sekvence na 00:4110. Následující událost 0x12 ukazuje na 00:8390, která zpracovává E2C4. To je silnější statická návaznost než původní samotné hledání čtyřbajtového CALLS vzoru. Podrobný rozbor podmínek je v [code_mapping.md](offline_next/code_mapping.md) a [map_111ba_consumers.md](offline_next/map_111ba_consumers.md).

V referenčních obrazech tyto cíle obsahují odpovídající kód. Ve vlastním obrazu je 0x04110 stále FF. Shoda opakovaných čtení, svědectví uživatele o provozu auta a tento statický tok se musejí vysvětlit společně; samotná data zatím nerozhodují mezi skutečnou paměťovou mapou, společnou chybou čtecí cesty a jinou nedoloženou odlišností. Jednoduché doplnění bajtů z internetu by nebylo ověřenou opravou.

## Další rozhodující důkazy

1. **Jednotky a význam map:** propojit konkrétní mezivýsledek RAM s diagnostickou hodnotou nebo s doloženým výstupním výpočtem. Příručka sice uvádí dobu vstřiku v ms a další veličiny, ale neuvádí jejich adresy RAM. Zatím chybí cesta od těchto polí až k hodnotám tabulek. Viz [diagnostic_units.md](offline_next/diagnostic_units.md).
2. **Checksum přesné verze:** najít skutečný algoritmus v programu, kontrolované rozsahy a uložení výsledku. XGPro ChkSum ani úspěšný Verify tuto ECU kontrolu nenahrazují.
3. **FF rozpor:** ověřit mapování příslušné programové cesty a podle zjištěného rozporu případně čtení jinou nezávislou cestou. Další stejné čtení stejným nastavením samo novou informaci nepřidá.

Teprve po doplnění těchto důkazů lze dokončit definice pro TunerPro/XDF s přesnými převody a jednotkami a odděleně řešit ověřování konkrétní úpravy. Nynější katalog je podklad k reverse engineeringu; neobsahuje změněnou kalibraci pro zápis.
