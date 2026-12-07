# Nové čtení AM27C010 — 23. 10. 2026

Nový soubor `AM27C010@PLCC32(nový).BIN` má 131 072 B a je **byte-for-byte totožný** s dříve uloženým obrazem vedeným jako jednotka s klimatizací. Identita přímo v datech: **5WP4329, SIMOS 2P, 7016, 047906030N**.

SHA-256: `5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056`.

| Porovnání nového souboru | Odlišné bajty |
|---|---:|
| Dříve uložená AC4329 | 0 |
| Internetová reference OK4326 | 383 |
| Starý vlastní 4326 | 2 420 |
| Archivní 50.TUN | 171 |

V žádném z 32 dříve podezřelých 64B bloků už není úplná výplň FF. Dolní programová polovina nového souboru je shodná s OK4326 i s AC4329. To podporuje úplnost této konkrétní programové oblasti, ale neřeší původ vadně vypadajícího starého čtení 4326: nové čtení obsahuje jinou softwarovou variantu.

Nové čtení je tedy opakováním už známého AC4329 obrazu. Pro nalezení standardní jednotky je potřeba přečíst ještě druhý čip a určit jeho skutečné identifikátory a rozdíly, bez přejmenování obsahu podle předpokladu.

Nebyl proveden zápis, flash ani změna originálů. Kontrola SHA-256 před a po čtení všech pěti vstupů je shodná. Úplná identifikace fyzického hardware, checksum, funkce map a bezpečnost ladění nejsou touto kontrolou potvrzeny.

Podrobné vstupy a kontroly jsou v `overeni_noveho_cteni.json`.
