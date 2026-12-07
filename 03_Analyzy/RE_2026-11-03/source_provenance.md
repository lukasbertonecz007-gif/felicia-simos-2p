# Provenance vlastního 5WP4326 a společného referenčního kódu

Datum: 3. 11. 2026. Pouze porovnání existujících binárních souborů; nevznikl opravený ani zapisovatelný BIN.

## Výsledek

- Tři vlastní dumpy 5WP4326 jsou byte-for-byte stejné, SHA-256 67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06.
- Proti OK4326 se liší 2,037 bajtů. Všechny rozdíly jsou FF bajty v 32 úplných blocích po 64 B; mimo tyto bloky je own s OK4326 shodný.
- CRC vstupní oblast [0x10000, 0x125EA) a celá horní polovina [0x10000, 0x20000) jsou v own a OK4326 shodné.
- OK4326 a AC4329 se liší 383 bajty: 380 v CRC vstupu, 2 v uloženém CRC wordu a 1 ASCII identifikačním bajtem.

## 32 FF bloků

Každý interval je [začátek, začátek+64); začátky jsou:

0x030C0, 0x031C0, 0x032C0, 0x033C0, 0x034C0, 0x035C0, 0x036C0, 0x037C0, 0x038C0, 0x039C0, 0x03AC0, 0x03BC0, 0x03CC0, 0x03DC0, 0x03EC0, 0x03FC0, 0x04000, 0x04100, 0x04200, 0x04300, 0x04400, 0x04500, 0x04600, 0x04700, 0x04800, 0x04900, 0x04A00, 0x04B00, 0x04C00, 0x04D00, 0x04E00, 0x04F00

V každém bloku jsou všechny vlastní bajty FF. V součtu je 11 bajtů FF i v OK4326, proto počet odlišných bajtů je 2037 místo 2 048.

## Cílená porovnání

Hranice jsou offsety souboru v intervalu [začátek, konec).

| Rozsah | Bajtů | own=OK | own=AC | OK=AC | own vs OK diff |
|---|---:|:---:|:---:|:---:|---:|
| 0x04110–0x05000 | 3824 | False | False | True | 942 |
| 0x1C0CA–0x1C4BA | 1008 | True | True | True | 0 |
| 0x1808C–0x180B0 | 36 | True | True | True | 0 |
| 0x10000–0x125EC | 9708 | True | False | False | 0 |
| 0x10000–0x20000 | 65536 | True | False | False | 0 |

V oblasti 0x04110–0x05000 je 942 rozdílných bajtů; vlastní hodnoty na všech rozdílných místech jsou FF. Rozsahy 0x1C0CA–0x1C4BA a 0x1808C–0x180B0 jsou totožné ve všech třech obrazech. SHA-256 každého cíleného rozsahu je v JSON.

## OK4326 vs AC4329 a CRC

380 rozdílů je v CRC vstupu [0x10000, 0x125EA), 2 bajty uloženého CRC na 0x125EA–0x125EB a jeden ASCII znak na 0x18006: own/OK 6, AC 9; prefixy jsou 5WP4326  a 5WP4329 . Žádné další rozdíly nebyly nalezeny.
CRC-16: reflektovaný polynom 0xA001, počáteční LE word 0x3038 na 0x10044, vstup 0x10000–0x125E9 včetně. Own/OK vypočítají a ukládají A3CB; AC vypočítá a ukládá 6006. CRC shoda own/OK nepokrývá dolní FF bloky.

## Pravidlo pro instrukční důkazy

Instrukci lze označit jako důkaz z vlastního dumpu jen tehdy, když jsou její bajty přítomné na vlastním offsetu a příchozí cesta je doložená ve vlastním obrazu pod výslovně uvedeným adresovým mapováním. Když je funkce úplná jen v OK4326/AC4329 a vlastní vstup nebo hrana spadá do FF bloku, označit vlastní runtime cestu COMMON_REFERENCE_ONLY. Shoda souborů dokazuje shodu uložených čtení, nikoli nezávislou správnost T48.

Příklad: referenční kód na 0x04110 obsahuje větev k lookupu 0x111BA; vlastní bajt 0x04110 je FF. Raw CALLS-like bajty na 0x151EA samy nedokazují, že vlastní ECU vykonává tuto referenční funkci.

## Hranice závěru

Porovnání určuje shodu uložených bajtů, nikoli příčinu FF bloků. Ani funkční auto, ani stejný výsledek tří čtení T48 sám neurčuje, zda jde o záměrný obsah, systematickou chybu čtení nebo důsledek externího mapování ROMless C167SR-LM. Nebyla vytvořena opravená kopie; není tvrzena 100% správnost čtení, fyzické mapování ani bezpečnost obrazu pro flash.

Podrobné hashe, diff běhy, všech 32 bloků, CRC a kontrolu vstupů před/po analýze obsahuje source_provenance.json.
