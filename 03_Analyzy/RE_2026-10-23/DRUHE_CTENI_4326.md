# Druhé nové čtení: standardní 5WP4326

Datum kontroly: 23. 10. 2026.

Soubor `AM27C010@PLCC32(nový)(bez klimatizace).BIN` má 131 072 bajtů. Přímo v datech obsahuje identifikaci **5WP4326 / SIMOS 2P / 7014 / 047906030N**. Odpovídá tedy dříve uloženému standardnímu 4326, nikoli obrazu 4329 vedenému jako jednotka s klimatizací.

SHA-256: `67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06`.

| Porovnání nového čtení | Odlišné bajty |
|---|---:|
| Starý vlastní `AM27C010@PLCC32(0).BIN` | 0 |
| Internetová reference `OKSkodn___S.4326` | 2 037 |
| Dříve uložená AC4329 | 2 420 |
| Nové čtení přejmenované na `AM27C010@PLCC32(nový)(klíma).BIN` | 2 420 |
| Archivní 50.TUN | 2 461 |

Nový soubor je ve všech bajtech totožný se starým vlastním čtením. **Všech 32 podezřelých bloků po 64 bajtech zůstává kompletně FF**, beze změny. Jedná se o bloky se začátky `0x30C0, 0x31C0, …, 0x3FC0` a `0x4000, 0x4100, …, 0x4F00`. Rozdíly proti OK4326 leží pouze v těchto blocích. Na `0x04110` i `0x04200` zůstává FF, zatímco zachovaná instrukce na `0x151EA` má bajty `DA 00 10 41`.

Horní polovina souboru `0x10000–0x1FFFF` je celá shodná s OK4326. Také hlavní tabulka `0x11EAC–0x120AB` je shodná. Je možné dál rozebírat zachovaná data a porovnávat je s úplnějším programem reference/AC, ale s označením původu každého důkazu.

Opakovaný stejný výsledek podporuje stabilitu uloženého výsledku. **Nerozhoduje mezi skutečným obsahem čipu a opakovaným problémem čtecí cesty nebo uložením starého bufferu.** Samotné porovnání souborů není test fyzického čipu, checksumu ani bezpečnosti kalibrace.

Prakticky je nyní důležité zjistit, zda standardní jednotka s tímto konkrétním původním EPROM prokazatelně fungovala v autě. Pro nezávislé prověření FF vzoru je třeba odlišná čtecí cesta; pouhé další stejné čtení stejným způsobem nemusí novou nejistotu odstranit. Není doložený důvod automaticky doplňovat FF místa bajty z internetu.

Soubor „klíma“ byl od první kontroly přejmenován z `AM27C010@PLCC32(nový).BIN`; jeho nynější obsah stále přesně odpovídá AC4329. Předchozí zpráva popisuje tehdejší název souboru.

Nové čtení bylo kontrolováno pouze binárním čtením souboru, SHA-256 před a po kontrole zůstal shodný. Originály nebyly upravené a neproběhl žádný zápis do hardware.
