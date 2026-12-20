# 5WP4326 High Load Fuel V3

7. 12. 2026. **[Zkušební BIN V3](5WP4326_HIGH_LOAD_FUEL_V3_TEST.BIN)** má 131 072 B. Vychází z V2 se základním obrazem OK4326 a referenčním palivovým přídavkem `10C50`. Přidává úpravu základní mapy dávky `11EAC` v osmnácti uzlech s vysokým tlakem v sání. [Základ a WOT přídavek V2](../5WP4326_WOT_V2/OVERENI.md) · [Doložený výpočet 5WP4326](../../03_Analyzy/RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md)

Zvolil jsem polovinu kladné změny z `50.TUN` s omezením na **5 % sériové hodnoty dané buňky**. Jde o zvolený rozsah zkušební úpravy. Řádky jsou v ot/min, sloupce v absolutních kPa. Hodnoty ukazují přírůstek vstupních počtů dávky proti V2.

| Ot/min | 92 kPa | 98 kPa | 104 kPa |
|---:|---:|---:|---:|
| 3168 | +18 | +19 | +21 |
| 3488 | +37 | +39 | +43 |
| 4000 | +58 | +64 | +68 |
| 4448 | +82 | +88 | +91 |
| 5216 | +77 | +101 | +106 |
| 5856 | +68 | +88 | +94 |

Přechod k upraveným buňkám probíhá interpolací od sousedních uzlů 2880 ot/min a 86 kPa. Přímý výběr `11EAC` závisí na otáčkách a tlaku. Uvedené tlaky jsou uzly tabulky, skutečný absolutní MAP závisí na motoru a podmínkách. [Změny v donorové mapě](../../03_Analyzy/RE_2026-11-05/50TUN_rozbor.md)

V modelu při 4000 ot/min a 92 kPa jsou **V1 = 2148**, **V2 = 2170** a **V3 = 2230 počtů T1** ve výsledném povelu F742. Při shodných modelových vstupech tedy V3 proti V1 povel prodlužuje přibližně o **3,82 %**. Skutečná směs, jízdní odezva a výkon vyžadují provozní zkoušku.

Ověřil jsem 1 384 704 kombinací otáček a tlakových vstupů. Největší modelová změna interpolovaného základu je **5,05 %** kvůli celočíselnému zaokrouhlení. Proti V2 se liší 24 bajtů a každý patří do vybraných buněk `11EAC` nebo kontrolního součtu. **CRC `878B`** souhlasí po zpětném načtení uloženého souboru a dvěma výpočty.

```text
SHA-256  bfc9ea9e417cdd61b6a832918dbfc59bde6d7d86f999e017cb54512cb6c21898
```

Krátké porovnání s V1 dělej se stejnou hruškou, palivem a převodem, se zahřátým motorem na uzavřeném úseku. Při klepání, cukání nebo vadnutí motoru uber plyn a ukonči zkoušku. [Reprodukční skript](../../04_Skripty/build_5wp4326_high_load_v3.py) · [Haltech k zatěžování při zkouškách](https://support.haltech.com/portal/en/kb/articles/applying-load-to-the-engine)

## Zápis na SST27SF010

8. 12. 2026. T48 v XGPro 13.16 potvrdil ID čipu `BF A5` a kontrolu pinů. První čtení celého čipu se bajt po bajtu shodovalo s V1. [Záloha před zápisem](SST27SF010_PRED_V3_V1_2026-12-08.BIN) má shodný SHA-256 s uloženou V1.

Mazací cyklus, zápis rozsahu `000000–01FFFF` a automatické Verify prošly. Následné samostatné čtení se shoduje s V3 ve všech **131 072 B**, v celém výše uvedeném SHA-256 i v CRC `878B`.
