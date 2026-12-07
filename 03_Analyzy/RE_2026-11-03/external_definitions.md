# Veřejné XDF/A2L/DAMOS definice pro Siemens SIMOS 2P 5WP4326/4329

Datum: 2026-11-03. První cílený průchod veřejnými GitHub zdroji a webovými výsledky; pouze read-only. Nic jsem nestahoval do projektu, neinstaloval, nespouštěl na ECU ani nevytvářel/neupravoval mapy.

## Výsledek

V provedeném hledání jsem **nenašel veřejnou XDF, A2L nebo DAMOS definici doloženě určenou pro přesnou kombinaci Škoda Felicia 1.3 MPI / Siemens SIMOS 2P / 047 906 030 N / 5WP4326**. Stejně jsem nenašel přesnou definici pro **5WP4329**. Neznamená to, že žádná soukromá nebo nezindexovaná definice neexistuje; znamená to, že v tomto bounded průchodu není zdroj, který bych mohl doporučit jako match.

Výsledky GitHub pro 5WP4326 a 047906030N byly převážně produktové katalogy, prodejní JSON nebo diagnostický projekt KW1281. Nenašel se v nich soubor map (.xdf, .a2l, .dam, .ols) ani vazba jeho offsetů na odpovídající software. Některé webové nabídky prodávají originální soubor pro 5WP4326, ale neposkytují veřejnou definici ani ověřitelný hash; nejsou důkazem adres, škálování nebo fyzikálních jednotek.

## Hledání a filtrování

Přes GitHub connector jsem zkoušel repository search 5WP4326, Simos 2P XDF, simos ECU tuning map, Siemens Simos XDF, Simos A2L DAMOS automotive a TunerPro XDF VAG; relevantní repozitář se specifickou definicí se nevrátil. File/code search zahrnoval 5WP4326, 047906030N, 11EAC ECU, 111BA SIMOS, 0x11EAC, 5WP4326 XDF, 5WP4329 XDF a Simos 23D. Výsledky s výrazy 11EAC a 111BA byly náhodné číselné podřetězce v nesouvisejících projektech, ne ECU definice.

Ve webovém hledání byly dotazy "5WP4326 XDF", "5WP4326 A2L/DAMOS", "5WP4329 XDF/A2L/DAMOS" a "SIMOS 23D XDF". Objevily se nabídky ECU/souborů a seznamy součástek, ale žádný veřejný definition file s verzí, vstupním binárním ID, hashy a tabulkami.

Veřejné XDF projekty Siemens MS41/MS42, které se ve výsledcích objevují, jsou BMW DME s jiným softwarem a paměťovým layoutem. Jsou to **neodpovídající platformy** a nepoužil jsem jejich tabulky jako odhad pro C167 SIMOS 2P. Příklad rozdílu: [MS41 definice](https://github.com/ms4x-net/ms41) váže XDF na konkrétní software 1429861 a ROM velikost; [MS42 definice](https://github.com/ms4x-net/ms42) váže mapy na software 0110C6 a výslovně rozlišuje velikosti obrazu. Tyto projekty podporují požadavek verzovat definici podle identifikátoru a layoutu, ale neposkytují data pro Felicii.

### Výsledky, které jsem vyloučil
- GitHub repository-search nevrátil repozitář pro exact 5WP4326/Simos 2P XDF. File search našel laravelcompany/ecudocs.com JSON s nabídkami ECU 5WP4326 02 a 5WP4329 05; jde o e-commerce popisy, ne definiční soubory nebo primární mapová data.
- GitHub našel thomcrielaard/website-ecurepair/scripts/Skoda/Detailed Engine Control Unit.json, který odkazuje na produktovou stránku ecu.eu pro 5WP4326/5WP4329; neobsahuje mapové adresy ani převody.
- Veřejné ms4x-net/ms41 a ms4x-net/ms42 obsahují XDF pro BMW Siemens DME a software 1429861 / 0110C6; jsou to jiné ECU, a proto nejsou kompatibilními definicemi pro Felicii C167 SIMOS 2P.
- Přesné výrazy 11EAC, 111BA a 0x11EAC v GitHub code search vracely nesouvisející substringy. Žádný nalezený výsledek nepřiřazuje těmto hodnotám jednotky pro 5WP4326/4329.
## Rozlišení místních variant

Zde rozlišuji čtyři obrazy podle lokálního hash/identifikačního evidence, ne podle stejného názvu modelu:

| Obraz | Identifikace | SHA-256 | Použití v této rešerši |
|---|---|---|---|
| vlastní originální 4326 own_0.bin | uživatelem potvrzený běžně jezdící původní 5WP4326; 128 KiB | 67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06 | Hlavní target. |
| OK4326.bin | referenční obraz s textovým ID 5WP4326 | C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7 | Příbuzný 4326 obraz; nelze jej bez dalšího pokládat za byte-identickou repliku own 4326. |
| AC4329.bin | vlastní klima / 5WP4329, textové ID 5WP4329 | 5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056 | Příbuzný, ale jiný software; ne přesný target. |
| 50.TUN | samostatný tuned reference obraz | 268FF44E09C289ED3A6F39BA6A553B568F96AEF7EBBEE24053702D86D609B762 | Jen tvarová/strukturální křížová kontrola, ne stock definice 4326/4329. |

Lokální read-only porovnání [OK4326 vs AC4329](../RE_2026-10-24/pcb_photos/ac_vs_standard_software.md) uvádí, že jejich 128 KiB obrazy se liší v 383 bytech a na offsetu 0x18006 se mění ASCII software ID 5WP4326 → 5WP4329; hlavní 512B oblast 0x11EAC–0x120AB je v těchto dvou konkrétních obrazech stejná. To **neprokazuje** shodné jednotky, stejné mapy ve všech verzích ani přenositelnost změn. Jiný lokální report pro 0x111BA říká, že 256B 16×16 u8 oblast a osy jsou byte-for-byte shodné ve vlastním 4326, OK4326 a AC4329, ale spotřebitelská cesta v own 4326 zůstává nevyřešená; viz [map_111ba_consumers.md](../RE_2026-10-23/offline_next/map_111ba_consumers.md).

Lokální [diagnostic_units.md](../RE_2026-10-23/offline_next/diagnostic_units.md) ponechává 0x11EAC jako 16×16 u16LE s jednotkou unknown raw counts; připojený servisní manuál dokumentuje jednotky V.A.G. měřicích bloků, ale neadresuje 0x11EAC a nepropojuje ji s KWP response/konverzí. Zatím tedy nelze tvrdit palivo, ms, stupně ani jinou fyzikální veličinu na základě veřejné definice.

## Co by představovalo skutečný match

Přijatelný externí kandidát by musel obsahovat soubor definice, jmenovité HW/SW číslo, podporovanou velikost/layout BIN, zdrojovou revizi a mapové položky, jejichž adresy lze porovnat s konkrétním obrazem. Pro 5WP4326 by se musel křížově porovnat alespoň software identifikátor, 128 KiB layout, osy/rozměry a raw bytes několika vybraných tabulek v own_0.bin nebo OK4326.bin. 5WP4329 by se posuzoval zvlášť. Definice pro 5WP4329 05/06, 5WP4326 02/05, jiný SIMOS 2.x nebo jiný C167 ECU nesmí být bez takového binárního cross-checku použita jako match.

Ani nalezený XDF/DAMOS by sám o sobě nebyl "100% ověřený". Nejdřív by musel projít raw adresa/dimensions/endianness cross-checkem v přesném BIN a následně by se musela fyzikální jednotka potvrdit samostatným výpočtovým řetězcem nebo diagnostickými daty. V tomto průchodu žádný takový externí zdroj pro uvedený target nalezen nebyl.