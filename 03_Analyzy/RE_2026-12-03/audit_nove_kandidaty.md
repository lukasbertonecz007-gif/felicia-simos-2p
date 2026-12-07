# Nové kandidáty kalibrace mimo katalog 67

Navazující rozbor uzavřel přesný výpočet 120AC, teplotní váhu 11AE8 a pomocný člen E0F2. Zároveň přiřadil správnou bránu FD28.3 a rozlišil spouštěcí podmínku FD36.1. [Nové ověření](../RE_2026-12-04/audit_121d8_a_historie.md)

3. 12. 2026. Hledání porovnávalo staré raw pointer kandidáty s katalogem 67 tabulek, potom u kandidáta `120AC` zkontrolovalo surové volající, osu, velikost rozložení přes helper, návaznost na výstup a obsah ve všech třech obrazech. Nález přidává **jeden nově doložený 2D objekt a jeden 1D objekt používaný jako jeho měřítko**. Z hlediska číslování lookup objektů jde o kandidáty 68 a 69. Funkční role jsou spojené s výpočtem E0F2, ale číselné jednotky samotných 80 buněk nejsou odvozené.

## 0x120AC, tabulka 10×8 u16

Volání na `04BAE` předá C42C přímý pointer `0x20AC`. Za normální inicializace DPP0=4 jde o file offset `0x120AC`. Před ním na `04B92–04BA6` jsou dvě osové přípravy. C264 na pointeru `0x07BB` čte byte E284. C302 na `0x0AC0` čte word E0F6 a nastaví počet sloupců F670=8. C42C adresuje buňku jako

```text
address = 0x120AC + 2 * (8 * F66F + F66E)
```

Jde o row-major matici, kde řádky jsou E284 a sloupce E0F6. Rozměr je 10×8 a rozsah končí přesně na `0x1214C`. Ten nepřekrývá hlavní `11EAC`, která končí přesně na začátku `120AC`.

| E284 raw, pochází z E253 | 0 | 32 | 64 | 128 | 768 | 1000 | 1990 | 2000 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 21 | 6093 | 6093 | 5642 | 4506 | 2028 | 1386 | 2 | 0 |
| 32 | 4874 | 4874 | 4669 | 3072 | 1291 | 882 | 2 | 0 |
| 44 | 4014 | 4305 | 3478 | 2343 | 693 | 474 | 2 | 0 |
| 51 | 3344 | 3540 | 3049 | 2212 | 492 | 337 | 2 | 0 |
| 64 | 3011 | 3133 | 2980 | 2068 | 244 | 167 | 0 | 0 |
| 87 | 1843 | 1577 | 1393 | 1352 | 328 | 224 | 0 | 0 |
| 88 | 1843 | 1567 | 1382 | 1229 | 246 | 0 | 0 | 0 |
| 137 | 922 | 350 | 322 | 307 | 82 | 0 | 0 | 0 |
| 177 | 553 | 332 | 276 | 185 | 0 | 0 | 0 | 0 |
| 211 | 369 | 276 | 203 | 185 | 0 | 0 | 0 | 0 |

E284 kopíruje E253 na `73FC`; osa `0x107BB` se tak převádí stejnou doloženou teplotní škálou jako E253. Pro uzly 21, 32, 44, 51, 64, 87, 88, 137, 177, 211 je škála přibližně −32,25 / −24 / −15 / −9,75 / 0 / 17,25 / 18 / 54,75 / 84,75 / 110,25 °C.

Osa `0x10AC0` má u16 uzly 0, 32, 64, 128, 768, 1000, 1990 a 2000. Zdroj E0F6 se ve volající rutině při části přechodů vynuluje, nastaví režimový bit PW3.1 a na `04BCA–04BCCC` se při každém volání zvyšuje o jedna až do `FFFF`. Je to interní posloupnost kroků. Četnost volání se mění podle stavu, proto ji nepřevádíme na sekundy.

Výsledek matice jde do R7. Přilehlý desetibodový byte lookup na `0x11AE8` používá tentýž teplotní index F66F. Jeho hodnoty jsou `[147,147,147,147,154,154,154,154,154,154]`. Volající jej posune doleva o osm bitů do R9.

Pokud je nastaven bit `0x14.3`, C0DE převede `R7 × R9` na `min(65535, floor(product/32768))`, což bez saturace odpovídá `floor(matrix_cell × scale_byte / 128)`. Poté C106 škáluje ještě přes E285 jako `floor(value × E285 / 256)`. Bez tohoto stavového bitu jde do C106 přímo buňka matice. Další větve vytvoří pomocnou složku R8 z lookupů tlaku, teploty a E112. BF6A výslednou větev s R8 sečte se saturací a uloží E0F2. Existující `fuel_factor_paths.md` dokládá, že E0F2 vstupuje po `E0EC >> 1` do palivového násobitele, který se později dělí 2048. Úloha matice v této cestě je tedy podložena. Její samostatnou fyzikální jednotku, měřítko vůči milisekundám i vliv jedné buňky nelze přiřadit bez aktuálních vedlejších koeficientů a stavu.

Vlastní 4326 obsahuje bajty os, obou lookupů i instrukcí `04B92–04BC4`. Úplná větev, která pokračuje přes `04C00–04C3F`, je ve vlastním obrazu FF, proto pro složení R8 a konečný zápis E0F2 stojí důkaz na úplných referencích OK4326/AC4329. Data obou objektů a všechny jejich instrukční kotvy mají v těchto třech obrazech stejné hashe/bajty.

## Souhrn ověření

| Objekt | Rozměr | Ověřeno | Zbývá neověřeno |
|---|---:|---|---|
| `120AC` | 10×8 u16le | Přímý C42C volající, oba raw count headers a uzly, indexace, všechny buňky, další použití přes R7 | Fyzikální jednotka buňky, dosažitelný rozsah E0F6 v režimu PW3.1 a změna konečného vstřiku |
| `11AE8` | 10×u8 | Data délky vymezené osou 107BB, přímý C3A8 potomek F66F, posun do R9 a Q15 větev | Fyzikální název koeficientu a aktivní stav |

[Raw protokol se SHA-256 zdrojových obrazů a všemi buňkami](lookup_candidate_120AC.json) · [Reprodukční skript](../../04_Skripty/verify_lookup_candidate_120AC_2026_12_03.py) · [Ověřený palivový spotřebitel E0F2](../RE_2026-11-04/fuel_factor_paths.md)
