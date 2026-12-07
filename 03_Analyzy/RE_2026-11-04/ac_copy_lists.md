# Co tvoří většinu rozdílů standardní a AC kalibrace

4. 11. 2026. Porovnání OK4326 a AC4329 má 383 rozdílných bajtů. **298 z nich jsou čtyři seznamy zdrojových adres pro byte-copy smyčku.** Jejich číselné položky proto nejsou automaticky hodnoty paliva, předstihu nebo volnoběžné korekce.

| Začátek bloku | Vyhrazená délka | Počet záznamů v own/OK | Počet v AC/TUN | Rozdílných bajtů OK–AC |
|---|---:|---:|---:|---:|
| `0x10404` | 120 B | 0 | 38 | 77 |
| `0x1047C` | 120 B | 0 | 37 | 75 |
| `0x104F4` | 120 B | 0 | 35 | 71 |
| `0x1056C` | 120 B | 0 | 37 | 75 |
| Celkem | 480 B | 0 | 147 záznamů | **298** |

Každý blok začíná u16 little-endian počtem; následují u16 logické adresy. Zbytek vyhrazených 120 B je nulové doplnění. Vlastní standardní 4326 i reference OK mají celé čtyři bloky nulové. AC4329 a platný 50.TUN mají tyto bloky navzájem shodné.

## Důkaz z programu

Caller na `0x600A` spočítá adresu seznamu jako `R12=0x0404+120*u8(E3F6)` a zavolá `01:6CA8`. Následná tabulka přechodu na `0x18127` obsahuje `[1,2,3,0]`; při platném počátečním indexu 0–3 tedy seznamy cyklují. Výpočet file offsetů pro pointery 0404/047C/04F4/056C používá normální DPP0=4.

Po pevně daném snapshotu proměnných helper od `0x16D28` provádí:

```text
count = LE16([R12+])
repeat count times:
    source = LE16([R12+])
    destination = source & 0x3FFF
    MOVB [destination], [source]
```

Například zdroje E010/E011, E0E8/E0E9 nebo E002/E003 jsou v seznamu reprezentované jednotlivými word adresami. Směrem kopie jsou živé datové bajty z adresy v R14 do maskované adresy v R15. Skript žádné živé hodnoty nezná a nenahrazuje je bajty instrukčního BINu.

Fyzické mapování cílové oblasti ani účel tohoto rozhraní nebyly určené. Samotná maska nedokazuje zápis do kalibrace, externí RAM či konkrétního ladicího zařízení. Pro tuto klasifikaci stačí prokázaný formát a kopírovací instrukce. Při count=0 se přeskočí pouze číslovaná smyčka; pevný snapshot na začátku helperu tím není zrušený.

## Účet rozdílů

```text
298 B  čtyři adresové seznamy
 82 B  další rozdíly ve vstupní oblasti CRC
  2 B  uložený CRC word
  1 B  identifikace 5WP4326 -> 5WP4329
-----
383 B  celkem
```

Pozdější rozbor rozdělil uvedených 82 bajtů na 18 bajtů seznamu s počtem nula, 37 bajtů tabulek a jedné osy, 25 bajtů pevných parametrů a dva bajty textových identifikátorů. [Úplný účet a CSV všech 383 adres](../RE_2026-11-05/ac_lookup_paths.md)

[Kompletní záznamy, adresové dvojice a hashe](ac_copy_lists.json), [nezávislý audit](ac_copy_lists_review.md), [reprodukční skript](../../04_Skripty/verify_ac_copy_lists_2026_11_04.py). Vstupní BINy se nezměnily a hardware nebyl ovládán.
