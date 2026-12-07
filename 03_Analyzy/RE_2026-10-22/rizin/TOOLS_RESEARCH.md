# Veřejné nástroje pro mapování SIMOS 2P

Tento přehled rozlišuje nástroje, které pomáhají s dekódováním C166, od nástrojů, které by samy dokazovaly význam mapy nebo správnost checksumu. Žádný nalezený otevřený projekt nepotvrzuje mapy ani checksum pro konkrétní dump 5WP4326/4329.

## Doporučený postup

Pro instrukce a řízení toku je hlavní volba Ghidra s modulem [keyhana/c166-ghidra-module v1.2.2](https://github.com/keyhana/c166-ghidra-module/releases/tag/v1.2.2). Má SLEIGH dekódování C166/C167, podporu DPP/EXTP a headless regresní případy. Vydání obsahuje opravu EXTP přístupu přes R0 a opravu helper skriptů pro Ghidra API. Poslední veřejný asset je sestaven pro Ghidra 12.1.2; jeho SHA-256 je `fd7d880c32620917501d0e87b1c4495fbf0cb1f57c8eade2c139438754d9de92`. Language IDs jsou `C166:LE:16:default` (C167CR) a `C166:CS:LE:16:default` (C167CS). C167SR-LM není v seznamu zařízení, takže je nutné ručně ověřit SFR a paměťový model. Modul neodvozuje DPP z programu. Nastavení DPP se musí opřít o reset kód, firmware zápisy a adresní rozsahy, kde hodnoty zůstávají platné. V tomto dumpu jsou na startovací cestě přímé zápisy DPP0=4, DPP1=5, DPP2=6.

Jako nezávislý kontrolní dekodér lze vedle Ghidry použít přenosnou verzi [Rizin 0.9.1](https://github.com/rizinorg/rizin/releases/tag/v0.9.1). Release 0.9.0 přidal C166; v této práci jsem ověřil C166 dekódování na skutečných bytech OK4326 a own_0. Zjištěné `CMP R5,[R3]` potvrzuje konkrétní bajty `48 5B`; zároveň se ukázala chyba Rizin výpisu `MOVBZ` na 0x04136 (zdroj ho chybně zpracuje jako byte-destination, a proto tiskne RH6 místo word registru R13), takže vybrané instrukce je třeba porovnat s manuálem. Výpisy v tomto adresáři vznikly přímým dekódováním zadaných offsetů bez automatických DPP/EXTP xrefů.

## Doplňkové nástroje a limity

[OpenRemap Core](https://github.com/v-arapidis/openremap-core) (MIT, verze 0.7.7) umí heuristicky hledat monotonní 16bitové osy a obdélníkové tabulky. Je vhodný pouze k vytvoření seznamu kandidátů. Jeho vlastní [pravidla skóringu](https://github.com/v-arapidis/openremap-core/blob/main/contributing/map-scoring.md) upozorňují na falešné kandidáty, zkrácení os a přehlédnutí oscilujících povrchů. Jeho C166 rutina není plný dekodér: sbírá omezený soubor MOV/MOVB přímých paměťových operandů a nedokáže sledovat EXTP/EXTS stránkování. Paritu instrukčních délek uvádí na ME7, EDC15/16, MS43, PPD a SID, ne na SIMOS2. Jeho SIMOS identifikátor rozpoznává i velikost 131072 bajtů, ale SIMOS stránka výslovně uvádí, že rodinný checksum profil chybí a běží jen obecný sweep. Soubor `siemens-simos-128k.mimic` v testech je syntetický fixture; manifest projektu říká, že tyto fixture nejsou důkazem o reálných ECU.

Třetí strana [r2-c166](https://github.com/inferiorhumanorgans/r2-c166) je starší radare2 plugin. Jeho vlastní stav funkcí říká, že analýza neřeší DPP/extended opcodes a ESIL zůstává rozpracovaný. Je méně vhodný než nová podpora C166 přímo v Rizin.

[NXT-Tronic/ms43-c166-emulator](https://github.com/NXT-Tronic/ms43-c166-emulator) je plnohodnotný Ghidra emulační harness pro BMW Siemens MS43. Je specializovaný na jiný firmware a periferní model; výsledky nelze přenést na Felicia SIMOS 2P. Všeobecný C166 emulátor pro tento SIMOS jsem v hledání nenašel.

Pro `5WP4326` ani `5WP4329` jsem nenašel otevřený checksum algoritmus. [OpenRemap dokumentace Siemens SIMOS](https://github.com/v-arapidis/openremap-docs/blob/main/content/manufacturers/siemens/simos.md) to výslovně potvrzuje. Kandidátní slovo na 0x125EA z místních poznámek proto zůstává hypotézou, dokud se algoritmus a rozsah nepotvrdí na více známých obrazech nebo přes nezávislý read/verify.

## Licence a instalace

- Ghidra C166 modul je MIT. Upstream v1.2.2 nabízí hotový Ghidra 12.1.2 ZIP a dokumentuje instalaci přes Extension Manager; sestavení proti jiné verzi Ghidry používá `GHIDRA_INSTALL_DIR`.
- Rizin v0.9.1 má upstream statický Windows ZIP. Zde je rozbalen lokálně; žádný installer ani systémová instalace nebyla spuštěna. C166 plugin source označuje licenci LGPL-3.0-only.
- `r2-c166` má GPL-3.0 licenci a jeho README vyžaduje nightly Rust/Clang a výslovně uvádí nedotažené DPP/extended operace.
- OpenRemap Core je MIT a publikuje Python balíček 0.7.7; tento běh jej neinstaloval.
- MS43 emulátor je MIT, ale jeho ECU model je BMW MS43.
## Podklady výrobce

[Infineon C166 Family Instruction Set Manual V2.0](https://www.infineon.com/gated/c166-ism-v2.0-2001-03_7001a149-68a4-4ff4-8cd6-4982810f53b8) popisuje instrukce, DPP adresování a EXTP/EXTS; dostupná kopie manuálu je [PDF hostovaný Keil](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf). Pro konkrétní C167CR/C167SR DPP SFR adresy a reset hodnoty slouží [oficiální Infineon datasheet](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf?ack=t&fileId=db3a304412b407950112b41daf9f30b4).

Místní audit současně zjistil, že uložený `ac4329_c167_linear_disasm.txt` vznikl textovým načtením binárního vstupu a od offsetu 0x0473C už jeho bajty nesouhlasí se zdrojem. Proto tento starý adresní výpis nepoužívat jako referenční listing; nové výstupy zde jsou dekódovány přímo ze surových souborů.

`100% ověřené mapy` z těchto nástrojů samotných nevzniknou: Ghidra/Rizin ověřují strojové instrukce, OpenRemap vytváří kandidáty a výrobní manuály určují ISA. Význam os, jednotky buněk, přesný interpolační výsledek, checksum a chování auta vyžadují samostatné důkazy.