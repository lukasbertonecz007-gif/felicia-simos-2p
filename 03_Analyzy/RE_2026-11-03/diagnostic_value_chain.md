# Diagnostická RAM a hodnotové řetězce v AC4329

Datum: 3. 11. 2026. Offline, read-only analýza binárního obrazu AC4329. Nebyla připojena ani ovládána ECU, K-Line, COM port, programátor, diagnostický program ani nativní UI. Vstupní BIN dump a analyzovaná kopie zůstaly byteově stejné. Ghidra byla spuštěná s `-readOnly`; tento režim nevylučuje údržbu podpůrných metadat projektu, jejichž celková neměnnost zde nebyla doložená.

## Hlavní výsledek

V AC4329 je staticky doložená cesta od group-selection k sestavení odpovědní datové oblasti pro očíslovanou skupinu 005. Její čtyři bajtové položky jsou v pořadí:

| Pole skupiny 005 | RAM zdroj v instrukci | Slot odpovědní oblasti | Jednotka podle manuálu |
|---:|---|---|---|
| 1 | E24E | E67A | otáčky motoru, 1/min |
| 2 | E252 | E67B | napětí akumulátoru, 12,8–14,4 V |
| 3 | E253 | E67C | teplota chladicí kapaliny, 80–115 °C |
| 4 | E254 | E67D | teplota nasávaného vzduchu, 15–60 °C |

Přiřazení pozic a fyzikálních veličin podporuje originální servisní příručka pro skupinu 005 na tištěné straně 01-21. Jde o statickou vazbu pořadí polí; nevypovídá sama o sobě o konkrétní hodnotě, která byla někdy načtena za provozu.

Pro zvláštní blok skupiny 000 je doložen druhý sestavovací blok s délkou 13 a značkou F4. Jeho deset slotů E67A–E683 odpovídá deseti polím v tabulce skupiny 000 na tištěné straně 01-20. To umožňuje přiřadit jednotky jednotlivým slotům podle pořadí v manuálu. U části polí je potvrzený zdrojový RAM operand; u některých mezilehlých hodnot není v tomto průchodu úplně rozluštěna předchozí převod ani příslušný ADC kanál.

Firmware v těchto větvích sestavuje F4 datový blok o délce 07 pro očíslovanou čtyřpolovou skupinu a 0D pro desetipolovou skupinu 000. Tato nalezená cesta používá vlastní formát F4; nepředpokládám pro ni normalizovanou odpověď E7 ani trojice vzorec/A/B.

## Ověřená cesta skupiny 005

V cíleném C166 dekódování AC4329 vychází tato posloupnost:

| Offset | Instrukční význam |
|---:|---|
| 01909E | Začíná příkazový stavový dispatcher; pracuje s předaným R12 a globálním E40A. |
| 019100, 019108 | Větev příkazu 0x28 nebo 0x29 pokračuje do zpracování očíslované skupiny. |
| 019824 | Čte příkazový bajt z [R0+0x12]; porovnává jej s 0x28 a 0x29. |
| 019848 | Inicializuje délku E677 = 07 a značku E679 = F4. |
| 019856 | Čte číslo skupiny z [R0+0x04] do RL3. |
| 0198EA–0198EC | Porovnání RL3 s 05; při shodě skok do 019C74. |
| 019C74–019C94 | Kopíruje čtyři zdrojové bajty do E67A–E67D a skáče do společného pokračování 019E00. |
| 019E00–019E0E | Nastaví E40B = 07 a E40A = 28, poté skočí do pomocné formátovací rutiny 01A676. |

Blok 019C74 obsahuje tyto přímé přenosy: E24E → E67A, E252 → E67B, E253 → E67C a E254 → E67D. Pořadí přesně odpovídá polím skupiny 005 v manuálu: otáčky, napětí akumulátoru, teplota chladicí kapaliny a teplota nasávaného vzduchu.

## Ověřená cesta skupiny 000

Stavový dispatcher u 01909E čte E40A. Porovnání 0x11 na 0190F0 a 0x12 na 0190F8 vedou obě na 0194A6; porovnání 0x28 a 0x29 na 019100 a 019108 vedou do cesty očíslovaných skupin přes 019540. Tím jsou v ROM vidět dvě příkazové větve: zvláštní desetipolová skupina 000 a samostatná čtyřpolová skupina podle čísla skupiny.

Blok 0194A6 připraví desetipolové pole:

| Offsety | Pole skupiny 000 | Zdroj a operace | Slot |
|---:|---|---|---|
| 0194A6–0194B0 | Rámec | Nastaví délku E677 = 0D a značku E679 = F4. | hlavička |
| 0194B4–0194B8 | 1 | E254 | E67A |
| 0194BC–0194C0 | 2 | E252 | E67B |
| 0194C4–0194C8 | 3 | E253 | E67C |
| 0194CC–0194D0 | 4 | E258 | E67D |
| 0194D4–0194DE | 5 | (F7AA & 03FF) >> 2 | E67E |
| 0194E2–01950A | 6 | Podepsaná/omezená transformace hodnoty E13A | E67F |
| 01950E–019512 | 7 | Návratová hodnota volání 01A7F0 | E680 |
| 019516–01951A | 8 | E275 | E681 |
| 01951E–019524 | 9 | horní bajt E0E8, tedy E0E8 >> 8 | E682 |
| 019528–01952C | 10 | E24E | E683 |

Příručka řadí pole skupiny 000 zdola nahoru: 1 teplota nasávaného vzduchu, 2 napětí akumulátoru, 3 teplota chladicí kapaliny, 4 absolutní tlak v sacím potrubí, 5 napětí lambda-sondy, 6 aditivní přizpůsobení doby vstřiku, 7 stav lambda-regulace, 8 úhel škrticí klapky, 9 doba vstřiku a 10 otáčky motoru. Přenosy E254/E252/E253/E258 a E0E8/E24E sedí na polohy v této tabulce.

| Slot | RAM nebo mezivýsledek | Pole a jednotka podle skupiny 000 | Jistota vazby |
|---|---|---|---|
| E67A | E254 | teplota nasávaného vzduchu, 15–60 °C | vysoká pro slot a popisek; konverzní bajt nebyl dekódován |
| E67B | E252 | napětí akumulátoru, 12,8–14,4 V | vysoká pro slot a popisek |
| E67C | E253 | teplota chladicí kapaliny, 80–115 °C | vysoká pro slot a popisek |
| E67D | E258 | absolutní tlak v sacím potrubí, 0,030–0,055 MPa | vysoká pro slot a popisek |
| E67E | F7AA maskované na 10 bitů a posunuté o 2 bity | napětí lambda-sondy, 0–1 V | středně vysoká; skupinová pozice sedí, připojení tohoto ADC zdroje ke konkrétnímu pinu nebylo ověřeno |
| E67F | transformace E13A | aditivní přizpůsobení doby vstřiku, ±0,5 ms | střední; zdroj je ověřen, přesný převod na manuálovou hodnotu není v této části úplně rozluštěn |
| E680 | návrat z 01A7F0 | stav lambda-regulace | střední; pozice odpovídá poli 7, sémantika návratového bajtu nebyla samostatně úplně ověřena |
| E681 | E275 | úhel škrticí klapky, 3–7° v požadovaném rozsahu skupiny 000 | vysoká pro slot; nezávislá kalibrace E275 nebyla v tomto průchodu provedena |
| E682 | E0E8 >> 8 | doba vstřiku, 1,02–3,06 ms | vysoká pro zdroj a pozici pole 9 |
| E683 | E24E | otáčky motoru, 760–820 1/min v kontrolním režimu | vysoká pro slot a popisek |

Skupina 000 na straně 01-20 také uvádí požadované interní hodnoty: pro IAT 84–144, napětí akumulátoru 128–144, chladicí kapalinu 170–218, tlak 60–110, napětí lambda-sondy 0–50, vstřik 1–3 a otáčky 24–26. Jsou to hodnoty/tolerance z manuálu, ne přímé naměřené hodnoty v této analýze.

## Doba vstřiku a mezní interpretace

Skupina 004 má na straně 01-21 pole 3 označené jako dobu vstřiku s rozsahem 1,02–3,06 ms. Kód pro větev skupiny 004 v 019C98 volá 01B9A8. Pomocná rutina čte E0E8, dělí ho hodnotou 25 a výsledek omezuje na 255; větev uloží tento výsledek do pole E67C. To nezávisle potvrzuje, že E0E8 vstupuje do pole vstřikovací doby.

Ve skupině 000 se do slotu 9 kopíruje E0E8 >> 8. Porovnání rozsahu 1–3 v manuálu s krokem 256 v této reprezentaci dává přibližně 1,02 ms / 256 = 3,98 µs na jeden tick. Přibližně 4 µs/tick je tedy konzistentní odhad interního rozlišení E0E8, ne přímé měření časovače ani potvrzení skutečného fCPU. Při 16 MHz by perioda Timer T1 nastaveného na fCPU/64 byla 4 µs, ale skutečná konfigurace hodin procesoru nebyla zjištěna; toto srovnání zůstává podmíněné.

## Co tato cesta zatím nepřiřazuje

V cílených skupinových blocích 000, 004 a 005 se nenašlo přímé použití RAM adres E002, E0E6, E0EE, E0F0 ani E2C4. E0E8 se naopak prokazatelně používá pro dobu vstřiku. Starší aritmetické/control-path čtení E0E6/E0EE/E0F0 nebo prahová kontrola E002 samy o sobě jejich měrnou jednotku nedokládají. E2C4 zůstává stavová/proměnná značka bez vazby na měřicí pole v této cestě.

Ghidra export i cílené headless dekódování zachovaly DPP jako UNKNOWN_NOT_INJECTED. Proto report váže fyzické jednotky k pozici měřicího pole a dekódovaným RAM operandům v obrazu, ale netvrdí neověřené fyzické bankové mapování DPP ani živou hodnotu ECU. BFLDL operand-order erratum je zachováno: žádný závěr o bajtových maskách zde nespoléhá na zobrazené operandy BFLDL.

## Vstupní integrita a reprodukovatelné podklady

| Vstup | Délka | SHA-256 |
|---|---:|---|
| Původní AC4329 BIN a jeho kopie AC4329.bin v Ghidra inputs | 131072 B | 5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056 |
| MPI_Simos_2P.pdf | 8478785 B | 70cae5bf68e51c2562995861311d7e7ddae35437515c453ed502388a6464c7ca |

Hash původního dumpu a kopie použité pro read-only Ghidra export se shoduje. Nebyl proveden import do nového projektu, analýza celého firmware ani uložení Ghidra databáze. Použity byly přesně vybrané seed adresy pro command dispatcher a payload bloky; DPP nebyl injektován.

- Cílené dekódování: ProbeKwpMeasurementValueChain03112026.java a výstup ghidra_full_value_chain/targeted_listing.tsv.
- Související raw-pointer scan: ScanRamDescriptorClusters03112026.py a výstupy descriptor_scan/ram_descriptor_scan.txt, descriptor_scan/ram_descriptor_hits.csv. Kandidátní zásahy kolem 0194B6 a 019C7E se po cíleném dekódování ukázaly jako součást instrukcí MOVB, ne jako samostatná pointer tabulka.
- Manuálový zdroj je [MPI_Simos_2P.pdf](../../02_Stazene_podklady/MPI_Simos_2P.pdf). Vykreslené originální stránky 01-20 (PDF str. 26) a 01-21 (PDF str. 27) jsou lokálně v [groups-26.png](manual_pages/groups-26.png) a [groups-27.png](manual_pages/groups-27.png).
- Firmware listing v existujícím read-only exportu: ghidra_final/AC4329/listing.tsv; projekt status uvádí jazyk C166:LE:16:default, compiler tasking a DPP UNKNOWN_NOT_INJECTED.
