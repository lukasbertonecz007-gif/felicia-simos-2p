# Kontext DPP pro lookupy `00:4110` a `00:8C80`

Datum: 4. 11. 2026. Offline, read-only audit raw bajtů own 5WP4326, OK4326 a AC4329. Nebyl spuštěn další Ghidra import/headless běh, nebyl připojen hardware a původní BIN soubory nebyly změněny.

## Závěr

V normální inicializační cestě všech tří obrazů je přímo dekódovaný zápis `DPP0=4` na `0x17A9E`; hned poté se nastaví `DPP1=5` a `DPP2=6`. Resetovací/bootstrap cestu k této inicializaci popisuje [code_mapping.md](../RE_2026-10-23/offline_next/code_mapping.md). To odstraňuje důvod označovat DPP stav při analýze jako principiálně neznámý: firmware v běžném startu DPP0 explicitně nastavuje. Samotný Ghidra štítek `DPP context UNKNOWN` vyjadřuje, že listing/decompiler tento stav automaticky nepřenáší do každého přístupu.

Pro volání `00:4110` a `00:8C80` proto lze použít **podmíněný** výpočet s `DPP0=4`: datové operandy mapují do odpovídajících oblastí souboru. Kódové cíle `CALLS 00:4110` a `CALLS 00:8C80` jsou segment:offset volání a DPP0 je samo nepřemapuje. Přenos startup hodnoty DPP0 až do každého jednotlivého lookupu je silně podpořený běžnou cestou, ale tento audit neprokazuje globální invariant pro všechny alternativní větve ani skutečné elektrické adresování externí ROM.

Raw scan nalezl ve všech třech obrazech čtyři další výskyty `E6 00 04 00` na `0x16A84`, `0x16AA2`, `0x16B14` a `0x16B7A`. Každý následuje bezprostředně po čtyřbajtovém raw `CALLS 01:BDC6`. Pozdější cílený AC4329 probe v `crc_timer_ghidra/selected_listing.tsv` dekóduje všechna čtyři místa jako `mov 0xfe00,#0x4`; raw bytes na těchto adresách jsou shodné i v own/OK/AC. Starší široký export `ghidra_final/*/listing.tsv` je zde zastaralý snapshot a tyto adresy označuje `.byte`. Helper `01:BDC6` sám DPP0 přímo nezapisuje; jde o `EXTS` a nepřímá čtení, po jeho návratu caller znovu nastavuje čtyřku.

Existuje také oddělený initializer-shaped raw blok s `E6 00 07 00` na `0x1D04A`, následovaný raw vzory pro `DPP1=7`, `DPP2=7`, `DPP3=3`. Široký listing tento region označuje `.byte`; cílený KWP probe dekóduje pozdější rutinu od `0x1D086` a její volání `0x1D104`, ale DPP zápisy na `0x1D04A` neseeduje. V doloženém výpisu není přímý cross-reference do `0x1D04A`. Dostupný důkaz proto nedovoluje klasifikovat tuto oblast jako normální diagnostickou cestu, ani ji prohlásit za nedosažitelnou. Zápis 7 zůstává nevyřešeným samostatným kandidátem.

## Raw důkazy a jistota dekódování

Všechny níže uvedené raw bajty jsou shodné v own0, OK4326 a AC4329. SHA-256 obrazů:

| Obraz | SHA-256 |
|---|---|
| own 5WP4326 | `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06` |
| OK4326 | `C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7` |
| AC4329 | `5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056` |

| Offset | Raw bajty | Výklad a hranice důkazu |
|---:|---|---|
| `0x17A9E` | `E6 00 04 00` | Ghidra final listing v own/OK/AC: `MOV 0xFE00,#4`, tedy `DPP0=4`. Je to součást běžné inicializační cesty popsané v [code_mapping.md](../RE_2026-10-23/offline_next/code_mapping.md). |
| `0x17AA2` | `E6 01 05 00` | Dekódováno jako `DPP1=5`. |
| `0x17AA6` | `E6 02 06 00` | Dekódováno jako `DPP2=6`. |
| `0x16A80–0x16A87` | `DA 01 C6 BD E6 00 04 00` | Pozdější cílený Ghidra export dekóduje `CALLS 01:BDC6` následovaný `MOV 0xFE00,#4`; raw stejné ve všech třech obrazech. |
| `0x16A9E–0x16AA5` | `DA 01 C6 BD E6 00 04 00` | Stejný cílený decode: call `01:BDC6`, pak `MOV 0xFE00,#4`; raw stejné ve všech třech obrazech. |
| `0x16B10–0x16B17` | `DA 01 C6 BD E6 00 04 00` | Stejný cílený decode v další CRC větvi; raw stejné ve všech třech obrazech. |
| `0x16B76–0x16B7D` | `DA 01 C6 BD E6 00 04 00` | Stejný cílený decode v další CRC větvi; raw stejné ve všech třech obrazech. |
| `0x1BDC6–0x1BDD5` | `DC 35 98 A4 48 40 3D 02 08 51 DC 05 A8 B4 DB 00` | Raw helper `01:BDC6`: `EXTS`, nepřímá čtení přes R4, podmíněný posun R5 a `RETS`. V těchto bajtech není přímý zápis do DPP0. U `DC 05` starý Perl tiskne rozsah 0; podle EXTS errata znamená kódované pole 0 jednu následující instrukci. |
| `0x1D046–0x1D059` | `E6 08 00 FC E6 00 07 00 E6 01 07 00 E6 02 07 00 E6 03 03 00` | Předchází raw zápis CP; následují E6 immediate vzory odpovídající `DPP0=7`, `DPP1=7`, `DPP2=7`, `DPP3=3`. Široký listing je `.byte`; cílený KWP probe začíná až na `0x1D086` a tento dřívější blok nevyřešil. |
| `0x0040EA` | `E6 03 03 00` | Zápis odpovídající `DPP3=3` v samostatné reset/SRST cestě; není to zápis DPP0. |

Při přímém raw scan jsou přesné vzory `E6 00 04 00` na výše uvedených pěti místech a `E6 00 07 00` pouze na `0x1D04A` ve všech třech obrazech. Čtyři CRC zápisy jsou navíc dekódované cíleným Ghidra exportem, startupový zápis cíleným i širokým listingem. Samotný počet vzorů neurčuje dosažitelnost nevyřešeného bloku na `0x1D04A`.

## Dopad na oba lookupy

V [mapovém řetězci `0x111BA`](../RE_2026-10-23/offline_next/map_111ba_consumers.md) volající `00:4110` předává do lookupů logické datové adresy `0x0AF6`, `0x081D` a `0x11BA`. Pokud je při lookupu aktivní startupové `DPP0=4`, první dvě ukazují do souborových offsetů `0x10AF6` a `0x1081D` a tabulka `0x11BA` do kandidátního offsetu `0x111BA`.

V [diskrétním lookupu z `00:8C80`](discrete_lookup_helpers.md) caller nastaví `R12=0x086C`, načte hledaný byte z RAM `E24E`, volá `01:C4BA`, pak nastaví `R12=0x13BA` a volá `01:C532`. Při `DPP0=4` se ukazatele `0x086C` a `0x13BA` mapují na kandidátní file offsets `0x1086C` a `0x113BA`. Funkce a její lookup-helpery jsou dekódované; konkrétní runtime fyzické mapování těchto dat zůstává podmíněné hodnotou DPP0.

V prozkoumaných raw caller blocích není další přímý zápis DPP0. Není tím ale prohledán a vyřešen každý možný nepřímý zápis v celém nekompletně dekódovaném firmware. Pro fyzické adresy na čipu navíc stále chybí ověření mapování vnější sběrnice; DPP výpočet udává procesorový datový prostor, nikoli měření pinu adresní sběrnice.

## Čemu se vyhnout při interpretaci

- Nízké bitoff operandy `00–7F` ze starého Perl výpisu nejsou SFR `DPP0`; mapují se do IRAM `FD00 + 2×bitoff`. Například `6E 00` není přístup k `DPP0.6`. Podrobnosti a ověřené příklady jsou v [ERRATA_BIT_ADRESY.md](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md).
- Starší široké exporty Ghidra v `listing.tsv` označují `0x16A80…` a `0x1D04A…` jako `.byte`. Pozdější targeted CRC probe čtyři zápisy na `0x16A84/AA2/B14/B7A` dekóduje; targeted KWP probe ale nezačíná na `0x1D04A`. Nevyřešený DPP0=7 blok nelze zaměnit za dokončenou funkci nebo důkaz jejího volání.
- DPP0=4 při běžném startu je doloženo; tvrzení „DPP0 zůstává vždy 4 v celém programu“ doloženo není. Alternativní blok s hodnotou 7 je třeba uvést jako nevyřešenou samostatnou větev, ne jako normální runtime stav.

## Vstupy

Raw obrazy: `01_Originalni_dumpy/AM27C010@PLCC32(0).BIN`, referenční `03_Analyzy/RE_2026-10-22/ghidra_final/inputs/OK4326.bin` a originální AC4329 uvedený v [checksum reportu](../RE_2026-10-24/checksum_candidates.md). Instrukční křížová kontrola: startup v [Ghidra final listing OK4326](../RE_2026-10-22/ghidra_final/OK4326/listing.tsv); CRC restore instrukce v pozdějším [targeted CRC listing](../RE_2026-10-24/crc_timer_ghidra/selected_listing.tsv); KWP region v [targeted KWP listing](../RE_2026-10-24/kwp_probe/candidate_listing.tsv). Primární ISA [Infineon C166 Instruction Set Manual](../../08_Nastroje/RE_2026-10-22/ghidra_12.1.2_PUBLIC/Ghidra/Extensions/c166-ghidra-module/data/manuals/Infineon-c166_ism_v2.0_2001_03.pdf).
