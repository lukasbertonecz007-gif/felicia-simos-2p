# Binární ověření ECU Felicia — 22. 10. 2026

## Výsledek

- Struktura hlavní tabulky: **STRUCTURE_VERIFIED**.
- Význam mapy: **SEMANTICS_UNPROVEN**. Buňky jsou surové hodnoty u16 little-endian; jejich fyzikální jednotka není tímto ověřením určena.
- Kontrolní součet: **NEOVĚŘEN**; algoritmus ani rozsah výpočtu nejsou doloženy.
- Nebyla provedena emulace ECU ani motoru a nejsou uváděny kW.

## Vstupy a zachování zdrojů

Načteno bylo všech 6 původních dumpů binárně. SHA256 a délky všech originálů i referencí jsou v overeni_re_2026_10_22.json. Kontrola hashů před a po analýze: **všechny vstupy beze změny**.
Reference OK4326 a další stažená kopie jsou byte-for-byte shodné: **True**.
Validní archivní 50.TUN: velikost 131072 B, CRC32 C853522E, ověření archivu a shoda s položkou archivu: **True**.
Další kopie 50.TUN: všech 131072 bajtů je nula: **True**.

## Rozdíly proti OK4326

| Porovnání | Odlišné bajty | Souvislé běhy |
|---|---:|---:|
| own_5WP4326_vs_OK4326 | 2037 | 39 |
| AC4329_vs_OK4326 | 383 | 42 |
| 50TUN_valid_vs_OK4326 | 424 | 56 |

U tří uložených vlastních EPROM čtení jsou oba další dumpy shodné s primárním: **True**. Tato shoda ale nevylučuje systematickou chybu čtení, která by se opakovala při všech třech čteních.
Všechny vlastní bajty lišící se od OK4326 jsou FF: **True**. Zarovnané 64B bloky vyplněné FF jsou vypsané v JSON.

## Struktura mapy

Kódové podpisy resetu, startu, odkazů na obě osy, tabulku 0x11EAC a interpolační rutinu byly porovnány přímo s bajty každého ze čtyř obrazů. Přehled očekávaných a skutečných bajtů je v JSON. Rozměr tabulky je 16×16, uložená oblast 0x11EAC–0x120AB, 256 buněk u16LE. Počty os se čtou jako u16LE z 0x1099A a u8 z 0x107A1; obě osy jsou kontrolovány na délku, hranice obrazu a přísně rostoucí hodnoty.

Soubor axes_4way.csv obsahuje raw uzly os ve všech čtyřech obrazech. map_0x11EAC_4way_16x16.csv obsahuje pro každou buňku offset, oba raw uzly os a hodnoty čtyř obrazů včetně rozdílů proti OK4326. diff_runs_vs_OK4326.csv uvádí souvislé běhy rozdílů.

## Starý disassembly

Rekonstrukce bajtů ze starého textového disassembly má 131057 B oproti 131072 B zdrojového AC4329. Po nahrazení CRLF dvojic jediným LF odpovídá rekonstrukce zdroji: **True**; přesnému původnímu binárnímu souboru neodpovídá. Podrobný počet CRLF, rozdílů a první problematické řádky jsou v JSON. Kódové podpisy výše se ověřují z původních binárních bajtů, nikoli z tohoto disassembly.

## Hranice závěru

Ověření potvrzuje uloženou strukturu, délky, hashe, rozdíly a přímé bajtové podpisy. Samo o sobě neprokazuje správné přečtení každého fyzického bajtu, význam mapy v řízení motoru, checksum, bezpečnost úpravy ani její výkonový účinek.
