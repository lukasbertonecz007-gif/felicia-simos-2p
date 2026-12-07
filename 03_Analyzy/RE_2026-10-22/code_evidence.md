# Lokální důkazy pro C166 mapy — 2026-10-22

**Doplnění 23. 10. 2026:** bitové popisky T3/DPP/SP a další z nízkého bitoff ve starém Perl výpisu jsou chybné. Tvrzení o návaznosti na T3/timer v tomto historickém reportu je odvolané; opravené adresy a rozsah dopadu jsou v [ERRATA_BIT_ADRESY.md](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md). Raw bajty a struktury tabulek tím nejsou změněné.

Čtení bylo pouze statické. Nebyl upraven žádný dump, původní poznámka ani skript; neproběhl flash, zapojení ani měření auta. Výpisy níže znovu čte lokální `c166-dis.pl` s `PERLIO=:raw`; surové bajty a SHA-256 jsou rozhodující. Text disassembleru používám jako vodítko, ne jako autoritu pro všechny operandy.

## Vstupy a identita

- Vlastní sériový dump 5WP4326: `01_Originalni_dumpy/AM27C010@PLCC32(0).BIN`, 131 072 B, SHA-256 `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06`.
- Vlastní dump 5WP4329 AC: `01_Originalni_dumpy/AM27C010@PLCC32(1.3MPI 50kw)(klimatizace)(5WP4329 06)(047 906 030 N)(Benzin SIMONS2.3D.BIN`, 131 072 B, SHA-256 `5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056`.
- Stažená referenční 5WP4326: `02_Stazene_podklady/OKSkodn___S.4326`, 131 072 B, SHA-256 `C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7`.
- Tři vlastní výpisy 5WP4326 (0), (1), (3) jsou stejné podle původního auditu; zde jsou byte-range kontroly z (0). Skript a poznámky v projektu jsou hypotézy, které jsem porovnal s bajty.

## Hlavní tabulka 0x11EAC

V osobním 5WP4326 i AC4329 jsou tyto instrukční sekvence byte-for-byte stejné:

| Offset | Bajty | Co z bajtů a raw výpisu plyne |
|---|---|---|
| `0x041A6` | `E6 FC 9A 09` | Nastaví adresní argument `0x099A`; navazuje čtení 16bitové osy z `0x1099A`. |
| `0x041AA` | `F2 FD 02 E0` | Čte RAM `E002` jako vstup osového vyhledání. |
| `0x041AE` | `DA 01 B4 C2` | Volá `01:C2B4`. |
| `0x041B6` / `0x041BA` | `E6 FC A1 07` / `C2 FD 58 E2` | Druhá osa má adresu `0x107A1`; vstup je `E258`, případně při bitu `0x17.11` alternativa `E01B` (větev v `0x041B2`). |
| `0x041BE` / `0x041CC` | `DA 01 54 C3` | Obě větve volají `01:C354`. |
| `0x041D0` | `E6 FC AC 1E` | Nastaví adresní argument `0x1EAC`, odpovídající ROM `0x11EAC` v segmentu 1. |
| `0x041D4` | `DA 01 2C C4` | Volá `01:C42C`; callee leží v obrazu na offsetu `0x1C42C`. |
| `0x041D8` | `F6 F4 EE E0` | Po návratu ukládá výsledek `R4` do RAM `E0EE`. |
| `0x151EA` (caller) | `DA 00 10 41` | V obou vlastních obrazech volá segment `0x00`, offset `0x4110`, tedy hlavní lookup routine. |
| `0x041DE–0x041E8` | `C2 FD 91 E2 5C 1D DA 01 06 C1 F6 F4 F0 E0` | Čte byte `E291`, násobí jej dvěma před voláním `01:C106`, pak ukládá druhý výsledek do `E0F0`. |

V ROM jsou na `0x1099A` hlavička počtu `10 00` a 16 little-endian word breakpointů `448, 768, 1088, 1408, 1696, 1920, 2144, 2240, 2528, 2880, 3168, 3488, 4000, 4448, 5216, 5856`. Na `0x107A1` je počet `10` a 16 byte breakpointů `28, 40, 52, 64, 76, 88, 100, 112, 124, 136, 148, 160, 172, 184, 196, 208`. Tabulka `0x11EAC–0x120AB` má 512 B, tedy 16×16 hodnot typu u16 LE při uvedeném indexování. Osová hlavička i celý rozsah jsou v osobním 4326 a AC4329 shodné.

RPM interpretaci podpírá nezávislá dataflow cesta. Rutina kolem `0x16E72–0x16F26` bere časové/capture hodnoty, výsledek ukládá do `E002` (`0x16EDE` a `0x16F00`) a na `0x16F20–0x16F26` tvoří `E24E = E002 >> 5` (se saturací při `0x1FE0`). Kód `0x09724–0x0973A` předává `E24E` vyhledání byte osy na ROM `0x10652`; hlavička a hodnoty osy jsou `04 26 4E 64 99`, tedy čtyři breakpointy `38, 78, 100, 153`, které po násobení 32 dávají `1216, 2496, 3200, 4896` ot./min. To silně podpírá, že `E002` je RPM a `E24E` RPM/32. Hlavní osa `0x1099A` se porovnává přímo s `E002`.

Výsledek hlavní tabulky není v kódu doprovázen popisem fyzikální veličiny. Je uložen do `E0EE`, upraven pomocí `E291` na `E0F0` a `E0F0` se dál čte v rutinách na `0x04122`, `0x044E0`, `0x045B8` a `0x04752`. `E0EE` se dále čte například v okolí `0x0B7CA`, `0x0B9A8` a `0x0B9C6`. To potvrzuje aktivní číselnou cestu; zatím to neurčuje jednotky hodnoty tabulky ani vazbu na vstřikovač či cívku. Druhá osa je v samotném call-site vybírána z `E258` nebo `E01B`, ale fyzikální převod vstupu na hodnoty 28–208 zde není prokázán.

## Kandidát tabulky 0x111BA a výstupní RAM

Ve vlastním 4326 je větev pro `FD16 & 7` jiné než 1 nebo 2 zachována. Kód na `0x04244–0x04264` nastavuje osy `0x0AF6` (word axis, ROM `0x10AF6`) a `0x081D` (byte axis, ROM `0x1081D`), poté adresní argument `0x11BA` (ROM `0x111BA`) a volá `01:C3DE`. Přímá data mají 16 breakpointů na každé ose: word osa `448, 768, 1088, 1408, 1696, 1920, 2144, 2240, 2528, 2880, 3000, 3488, 4000, 4448, 5216, 5856`; byte osa `28, 40, 52, 64, 76, 88, 100, 112, 124, 136, 148, 160, 172, 184, 200, 208`. `0x111BA–0x112B9` má 256 B, takže tento kód přistupuje k 16×16 byte tabulce. Raw call path přesune výsledek do `R6`; na `0x042D8–0x042EA` jej ořízne a uloží do `E2C4`.

Samostatná rutina začínající na `0x08390` načítá `E2C4` na `0x0839A`, upravuje jej v režimových větvích a v jedné navazující cestě tvoří `E1E4 = R6 << 8` na `0x087D6`, poté volá `0x08836`. Ta čte `E1E4/E1E8` a pracuje s bity SFR `T3.9/T3.10` (v lokální tabulce SFR je `T3` na řádku `08_Nastroje/c166-dis/c166_sfr.txt:28`). Raw line-sweep zatím neukázal přímý caller/branch target do `0x08390`; nepřímý dispatch nebo vektor není zkontrolován, takže jde o důkaz spotřebitelského kódu, ne ještě o uzavřenou dosažitelnou cestu od mapy. Ani tato cesta nedokazuje, že `0x111BA` je předstih, kolik stupňů představuje byte hodnoty, nebo že konkrétní bit T3 přímo ovládá zapalovací cívku. Jiná oblast (`0x08C28–0x08C7C`) také čte `E2C4` a ukládá mezivýsledky `E1EA/E1E8`; přímý caller této rutiny nebyl v lineárním výpisu nalezen. `E2C5` se pak čte v oblasti `0x0ACF6+` při dalších výpočtech.

Dvě alternativní větve jsou v obrazu AC4329 viditelné: `0x0FBE` s osami `0x0AA2/0x0775` a `0x0FB6` s osami `0x0A98/0x0772`. Ve vlastním 4326 jsou ale bajty `0x04200–0x0423F` doslova `FF`; chybí tedy oba call paths (včetně mapových volání na `0x04218` a `0x0423C`). Výchozí větev k `0x111BA` na `0x04244` zůstává přítomná. Nejde tedy o úplnou jistotu chování vlastního 4326 pro režimy `FD16&7 == 1/2`.

## Lokální disassembler: rozsah spolehlivosti

`08_Nastroje/c166-dis/c166-dis.pl:225` otevírá vstup jako `open (IFILE,"<$ARGV[0]")`, bez binárního režimu. Audit projektu proto správně označuje uložený lineární disassembly jako nespolehlivý od `0x0473C` (CRLF normalizace posouvá bajty). Znovu vytvořené lokální výpisy pro tento report používaly `PERLIO=:raw` a čtou přímo neměněné BIN.

Je tu navíc nezávislá chyba formátování operandů: `c166-dis.pl:93–94` funkce `cRw` používá `ord(pack("B*","0000".shift()))`; 2bit pole `11` se tak vypíše jako registr 12, ačkoli pole v příslušném opcodu dovoluje jen R0–R3. Příklad `48 5B` je v generovaném textu chybně jako `CMP R5,[R12]`. Primární dokument [Infineon C166 Instruction Set, CMP encodings](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf) na tištěné straně 63 potvrzuje, že dané pole je dvoubitové a volí pouze R0–R3. Proto jsou zde adresy a raw bytes pevná fakta, zatímco některé textové operandy a podrobnosti aritmetiky jsou jen předběžné do potvrzení Ghidra.

V adresování helperů byl v předchozích poznámkách někdy zaměňován `C3DC` s helperem 2D byte lookup. Raw kód vrací z předchozí funkce na `0x1C3DC`; začátek 2D byte routine je `0x1C3DE`, což odpovídá call bajtům `DA 01 DE C3`.

## Helper adresy a heuristický katalog call-site

Následující názvy jsou pracovní klasifikace z raw-mode lineárního výpisu a opcodů; Ghidra má potvrdit přesné operandy. Cíl `DA 01 LL HH` je pro volání v segmentu 1 uveden little-endian; samotné `R12` při call-site je poslední předchozí `MOV R12,#literal`, tedy pouze kandidát adresního argumentu. Tabulka počítá přesné 4B sekvence kdekoliv v obrazu; níže uvedený seznam obsahuje jejich rozpoznání v lineárním disassembly. Lineární průchod může zaměnit data za kód a sousední call může být jiná větev. Zvlášť v osobním 4326 jsou některé oblasti `FF`.

| Pracovní role | Cíl z raw call bajtů | Počet výskytů přesné 4B sekvence v souboru: vlastní 4326 / AC4329 / stažený OK4326 |
|---|---|---|
| axis16 | `DA 01 B4 C2` → `01:C2B4` | 30 / 33 / 33 |
| axis8 | `DA 01 54 C3` → `01:C354` | 29 / 33 / 33 |
| lookup1d8 | `DA 01 A8 C3` → `01:C3A8` | 64 / 66 / 66 |
| lookup1d16 | `DA 01 C4 C3` → `01:C3C4` | 27 / 27 / 27 |
| lookup2d8 | `DA 01 DE C3` → `01:C3DE` | 40 / 44 / 44 |
| lookup2d16 | `DA 01 2C C4` → `01:C42C` | 8 / 8 / 8 |

### Call-site v AC4329 (raw c166 line sweep)

**axis16 (0xC2B4)**

```text
00004154 DA01B4C2 <- R12=0x0B58 set@0000414C
000041AE DA01B4C2 <- R12=0x099A set@000041A6
00004204 DA01B4C2 <- R12=0x0AA2 set@000041FC
00004228 DA01B4C2 <- R12=0x0A98 set@00004220
0000424C DA01B4C2 <- R12=0x0AF6 set@00004244
00004272 DA01B4C2 <- R12=0x099A set@0000426A
0000445A DA01B4C2 <- R12=0x0B7C set@00004452
0000457C DA01B4C2 <- R12=0x0A04 set@00004570
00004C04 DA01B4C2 <- R12=0x0AD2 set@00004BFC
00004DCE DA01B4C2 <- R12=0x099A set@00004DC6
00006650 DA01B4C2 <- R12=0x0A74 set@00006648
0000676C DA01B4C2 <- R12=0x0A74 set@00006764
00006ACA DA01B4C2 <- R12=0x0A74 set@00006AC2
000083D8 DA01B4C2 <- R12=0x0B46 set@000083CC
000085AC DA01B4C2 <- R12=0x0BDA set@000085A4
000086BE DA01B4C2 <- R12=0x0B18 set@000086B6
00008782 DA01B4C2 <- R12=0x0C0C set@00008776
00008F2A DA01B4C2 <- R12=0x0A44 set@00008F22
00008F48 DA01B4C2 <- R12=0x0A44 set@00008F40
00009286 DA01B4C2 <- R12=0x09FA set@0000927E
00009294 DA01B4C2 <- R12=0x09FA set@0000928C
000093F8 DA01B4C2 <- R12=0x09E0 set@000093F0
0000951C DA01B4C2 <- R12=0x0A86 set@00009514
00009BF8 DA01B4C2 <- R12=0x0C1E set@00009BEC
00009C6E DA01B4C2 <- R12=0x09E8 set@00009C62
00009D36 DA01B4C2 <- R12=0x0BC8 set@00009D2A
00009D62 DA01B4C2 <- R12=0x0BB6 set@00009D56
00009E2E DA01B4C2 <- R12=0x0BE8 set@00009E22
0000BC58 DA01B4C2 <- R12=0x0BA4 set@0000BC50
0000D164 DA01B4C2 <- R12=0x0B34 set@0000D158
0000D184 DA01B4C2 <- R12=0x0B22 set@0000D178
0001544A DA01B4C2 <- R12=0x0A52 set@00015442
0001553C DA01B4C2 <- R12=0x0C02 set@00015534
```

**axis8 (0xC354)**

```text
00004160 DA0154C3 <- R12=0x08C3 set@00004158
000041BE DA0154C3 <- R12=0x07A1 set@000041B6
000041CC DA0154C3 <- R12=0x07A1 set@000041C4
00004210 DA0154C3 <- R12=0x0775 set@00004208
00004234 DA0154C3 <- R12=0x0772 set@0000422C
00004258 DA0154C3 <- R12=0x081D set@00004250
00004466 DA0154C3 <- R12=0x08E4 set@0000445E
0000451C DA0154C3 <- R12=0x08B1 set@00004514
00004C8C DA0154C3 <- R12=0x07D8 set@00004C84
00004CF6 DA0154C3 <- R12=0x07D8 set@00004CEE
00004D10 DA0154C3 <- R12=0x07D8 set@00004D08
00004DDA DA0154C3 <- R12=0x07F2 set@00004DD2
0000622A DA0154C3 <- R12=0x0848 set@00006222
00006536 DA0154C3 <- R12=0x0848 set@0000652E
00006802 DA0154C3 <- R12=0x0848 set@000067FA
0000741C DA0154C3 <- R12=0x0639 set@00007414
000083E4 DA0154C3 <- R12=0x08BA set@000083DC
000084D2 DA0154C3 <- R12=0x0883 set@000084CA
000085B8 DA0154C3 <- R12=0x0924 set@000085B0
000086F6 DA0154C3 <- R12=0x065C set@000086EE
000091D6 DA0154C3 <- R12=0x08F4 set@000091CE
00009276 DA0154C3 <- R12=0x08DF set@0000926E
0000935C DA0154C3 <- R12=0x08FE set@00009354
00009404 DA0154C3 <- R12=0x0661 set@000093FC
0000A3D6 DA0154C3 <- R12=0x0862 set@0000A3CE
0000AA20 DA0154C3 <- R12=0x0867 set@0000AA18
0000BC64 DA0154C3 <- R12=0x0914 set@0000BC5C
0000C6C6 DA0154C3 <- R12=0x0759 set@0000C6BE
0001522E DA0154C3 <- R12=0x0973 set@00015226
000152AE DA0154C3 <- R12=0x079C set@000152A6
00015826 DA0154C3 <- R12=0x0639 set@0001581E
00015952 DA0154C3 <- R12=0x0983 set@0001594A
00016A34 DA0154C3 <- R12=0x06FC set@00016A2C
```

**lookup1d8 (0xC3A8)**

```text
00004142 DA01A8C3 <- R12=0x104A set@0000413E
0000427A DA01A8C3 <- R12=0x0C50 set@00004276
000043B0 DA01A8C3 <- R12=0x1590 set@000043AC
000043EE DA01A8C3 <- R12=0x1052 set@000043EA
00004486 DA01A8C3 <- R12=0x1302 set@00004482
000044A2 DA01A8C3 <- R12=0x1590 set@0000449E
0000453C DA01A8C3 <- R12=0x12BA set@00004538
00004584 DA01A8C3 <- R12=0x0D6B set@00004580
000047CC DA01A8C3 <- R12=0x141A set@000047C8
00004B60 DA01A8C3 <- R12=0x10F6 set@00004B5C
00004BB8 DA01A8C3 <- R12=0x1AE8 set@00004BB4
00004BE0 DA01A8C3 <- R12=0x105A set@00004BDC
00004BF6 DA01A8C3 <- R12=0x1062 set@00004BF2
00004C0C DA01A8C3 <- R12=0x106A set@00004C08
00004E92 DA01A8C3 <- R12=0x11B2 set@00004E8E
00004EBC DA01A8C3 <- R12=0x11B2 set@00004EB8
00004F8A DA01A8C3 <- R12=0x1AE0 set@00004F86
00004FA0 DA01A8C3 <- R12=0x11A2 set@00004F9C
0000504A DA01A8C3 <- R12=0x11AA set@00005046
000060B4 DA01A8C3 <- R12=0x0C43 set@000060B0
000060CA DA01A8C3 <- R12=0x0E8C set@000060C6
00006482 DA01A8C3 <- R12=0x0C43 set@0000647E
00006498 DA01A8C3 <- R12=0x0E8C set@00006494
0000763E DA01A8C3 <- R12=0x0FA8 set@0000763A
00007C64 DA01A8C3 <- R12=0x1052 set@00007C60
00008428 DA01A8C3 <- R12=0x13C2 set@00008424
00008590 DA01A8C3 <- R12=0x194C set@0000858C
000086D2 DA01A8C3 <- R12=0x156C set@000086CE
000086E2 DA01A8C3 <- R12=0x1568 set@000086DE
00008718 DA01A8C3 <- R12=0x1406 set@00008714
0000878A DA01A8C3 <- R12=0x1AD4 set@00008786
00008F32 DA01A8C3 <- R12=0x0E6A set@00008F2E
00008F50 DA01A8C3 <- R12=0x0E64 set@00008F4C
000092D8 DA01A8C3 <- R12=0x0D61 set@000092D4
000094CE DA01A8C3 <- R12=0x1914 set@000094CA
00009734 DA01A8C3 <- R12=0x0D31 set@00009730
00009C00 DA01A8C3 <- R12=0x1ADC set@00009BFC
00009C76 DA01A8C3 <- R12=0x0D59 set@00009C72
00009E36 DA01A8C3 <- R12=0x1A34 set@00009E32
0000AC80 DA01A8C3 <- R12=0x25A6 set@0000AC7C
0000AEDC DA01A8C3 <- R12=0x0C28 set@0000AED8
0000B330 DA01A8C3 <- R12=0x0DE1 set@0000B32C
0000B354 DA01A8C3 <- R12=0x0DE1 set@0000B350
0000D238 DA01A8C3 <- R12=0x0C2B set@0000D234
0001536E DA01A8C3 <- R12=0x0C33 set@0001536A
00015452 DA01A8C3 <- R12=0x0E7C set@0001544E
00015544 DA01A8C3 <- R12=0x1AD0 set@00015540
000155CC DA01A8C3 <- R12=0x0D55 set@000155C8
00015670 DA01A8C3 <- R12=0x0D75 set@0001566C
0001567C DA01A8C3 <- R12=0x0D71 set@00015678
00015710 DA01A8C3 <- R12=0x1514 set@0001570C
00015720 DA01A8C3 <- R12=0x18F6 set@0001571C
00015730 DA01A8C3 <- R12=0x1488 set@0001572C
00015740 DA01A8C3 <- R12=0x18F0 set@0001573C
00015750 DA01A8C3 <- R12=0x0E76 set@0001574C
0001579E DA01A8C3 <- R12=0x151A set@0001579A
000157AE DA01A8C3 <- R12=0x148E set@000157AA
000157C6 DA01A8C3 <- R12=0x0E70 set@000157C2
000157F6 DA01A8C3 <- R12=0x18FC set@000157F2
00015804 DA01A8C3 <- R12=0x1902 set@00015800
0001582E DA01A8C3 <- R12=0x101E set@0001582A
00015874 DA01A8C3 <- R12=0x0E4C set@00015870
00015882 DA01A8C3 <- R12=0x0CF8 set@0001587E
0001588E DA01A8C3 <- R12=0x0CF0 set@0001588A
000158BE DA01A8C3 <- R12=0x0DB9 set@000158BA
00015972 DA01A8C3 <- R12=0x0D65 set@0001596E
```

**lookup1d16 (0xC3C4)**

```text
000043C2 DA01C4C3 <- R12=0x1E9C set@000043BE
00005128 DA01C4C3 <- R12=0x1B42 set@00005124
00006510 DA01C4C3 <- R12=0x1E3C set@0000650C
0000665E DA01C4C3 <- R12=0x1E4C set@0000665A
00006696 DA01C4C3 <- R12=0x1E4C set@00006692
00006780 DA01C4C3 <- R12=0x23E8 set@0000677C
000067AA DA01C4C3 <- R12=0x23E8 set@000067A6
000067CA DA01C4C3 <- R12=0x23D8 set@000067C6
00006ADC DA01C4C3 <- R12=0x23D8 set@00006AD8
00006AF4 DA01C4C3 <- R12=0x23D8 set@00006AF0
00007C88 DA01C4C3 <- R12=0x1D98 set@00007C84
00007CA4 DA01C4C3 <- R12=0x1D88 set@00007CA0
00007D06 DA01C4C3 <- R12=0x1E8C set@00007D02
00008AA4 DA01C4C3 <- R12=0x1B02 set@00008AA0
00009524 DA01C4C3 <- R12=0x1E5C set@00009520
00009D3E DA01C4C3 <- R12=0x2570 set@00009D3A
00009D6A DA01C4C3 <- R12=0x2560 set@00009D66
0000D16C DA01C4C3 <- R12=0x2488 set@0000D168
0000D18C DA01C4C3 <- R12=0x2478 set@0000D188
000155B0 DA01C4C3 <- R12=0x1B1A set@000155AC
00015624 DA01C4C3 <- R12=0x2580 set@00015620
00015760 DA01C4C3 <- R12=0x1E24 set@0001575C
0001576C DA01C4C3 <- R12=0x1B36 set@00015768
00015778 DA01C4C3 <- R12=0x1E30 set@00015774
00015784 DA01C4C3 <- R12=0x1B2A set@00015780
000157D6 DA01C4C3 <- R12=0x1DE0 set@000157D2
000157E6 DA01C4C3 <- R12=0x1DEC set@000157E2
```

**lookup2d8 (0xC3DE)**

```text
00004168 DA01DEC3 <- R12=0x14D4 set@00004164
00004218 DA01DEC3 <- R12=0x0FBE set@00004214
0000423C DA01DEC3 <- R12=0x0FB6 set@00004238
00004260 DA01DEC3 <- R12=0x11BA set@0000425C
00004524 DA01DEC3 <- R12=0x1448 set@00004520
00004796 DA01DEC3 <- R12=0x100E set@00004792
000047EE DA01DEC3 <- R12=0x1026 set@000047EA
00004C98 DA01DEC3 <- R12=0x1072 set@00004C94
00004CC2 DA01DEC3 <- R12=0x1072 set@00004CBE
00004D28 DA01DEC3 <- R12=0x12C2 set@00004D24
00004D44 DA01DEC3 <- R12=0x10B2 set@00004D40
00004D64 DA01DEC3 <- R12=0x12C2 set@00004D60
00004D80 DA01DEC3 <- R12=0x10B2 set@00004D7C
00006162 DA01DEC3 <- R12=0x1342 set@0000615E
0000653E DA01DEC3 <- R12=0x130A set@0000653A
00007424 DA01DEC3 <- R12=0x0D00 set@00007420
000083EC DA01DEC3 <- R12=0x1494 set@000083E8
000084DA DA01DEC3 <- R12=0x13C6 set@000084D6
000085C0 DA01DEC3 <- R12=0x191C set@000085BC
000086FE DA01DEC3 <- R12=0x1570 set@000086FA
000091DE DA01DEC3 <- R12=0x1598 set@000091DA
0000929C DA01DEC3 <- R12=0x1580 set@00009298
00009364 DA01DEC3 <- R12=0x15A8 set@00009360
0000940C DA01DEC3 <- R12=0x0D35 set@00009408
0000A3DE DA01DEC3 <- R12=0x137A set@0000A3DA
0000AA28 DA01DEC3 <- R12=0x139A set@0000AA24
0000BC82 DA01DEC3 <- R12=0x1870 set@0000BC7E
0000BC94 DA01DEC3 <- R12=0x1870 set@0000BC90
0000BCD4 DA01DEC3 <- R12=0x17F0 set@0000BCD0
0000BCF4 DA01DEC3 <- R12=0x18B0 set@0000BCF0
0000BD06 DA01DEC3 <- R12=0x18B0 set@0000BD02
0000BD46 DA01DEC3 <- R12=0x1830 set@0000BD42
0000C6CE DA01DEC3 <- R12=0x0F68 set@0000C6CA
0000CD18 DA01DEC3 <- R12=0x15B8 set@0000CD14
00015240 DA01DEC3 <- R12=0x1A40 set@0001523C
00015274 DA01DEC3 <- R12=0x1A64 set@00015270
000156B4 DA01DEC3 <- R12=0x0CA0 set@000156B0
000156D8 DA01DEC3 <- R12=0x0C60 set@000156D4
00015846 DA01DEC3 <- R12=0x0D00 set@00015842
00015918 DA01DEC3 <- R12=0x0D87 set@00015914
00015930 DA01DEC3 <- R12=0x0DA0 set@0001592C
0001595A DA01DEC3 <- R12=0x1A88 set@00015956
00016A3C DA01DEC3 <- R12=0x0F14 set@00016A38
00016A48 DA01DEC3 <- R12=0x0F38 set@00016A44
```

**lookup2d16 (0xC42C)**

```text
000041D4 DA012CC4 <- R12=0x1EAC set@000041D0
0000446E DA012CC4 <- R12=0x2498 set@0000446A
00004BAE DA012CC4 <- R12=0x20AC set@00004BAA
00004DE6 DA012CC4 <- R12=0x21D8 set@00004DE2
00006232 DA012CC4 <- R12=0x23F8 set@0000622E
0000680A DA012CC4 <- R12=0x23F8 set@00006806
000152B6 DA012CC4 <- R12=0x1E6C set@000152B2
000158A6 DA012CC4 <- R12=0x214C set@000158A2
```

### Rozdíly přesných call bajtů: vlastní 4326 proti AC4329

Výskyty těchto čtyřbajtových sekvencí jsou v osobním 4326 oproti AC4329 navíc na těchto AC-only offsetech (ve vlastním obrazu jsou tam FF nebo jiné bajty): axis16 `0x04204`, `0x04228`, `0x04C04`; axis8 `0x04210`, `0x04234`, `0x0451C`, `0x04D10`; lookup1d8 `0x0453C`, `0x04C0C`; lookup2d8 `0x04218`, `0x0423C`, `0x04524`, `0x04D28`. Lookup1d16 a lookup2d16 mají v přímém byte scan stejné počty a offsety v těchto dvou souborech. Tyto raw occurrence listy nejsou CFG validace; katalog Ghidra rozhodne, které jsou dosažitelný kód.

## Co statika ještě neprokazuje

- Fyzikální převod zatížení `E258/E01B` a jednotky osy 28–208.
- Jednotku hodnot `u16` na `0x11EAC` a přesný význam její korekce přes `E291`.
- Funkční jméno `0x111BA` (předstih zůstává kandidát) a stupnici jeho výstupu `E2C4`.
- Přesnou vazbu timer SFR `T3`, `E2C4/E1E4` na vstřikovací impulz nebo zapalovací cívku a stav reálného ECU běhu.
- Dosažitelnost každého kandidátního call-site v řízení toku a úplnost vlastního dumpu přes FF bloky.

Pro fyzikální jednotky je potřeba nejméně potvrzená kalibrace vstupu/load RAM, sledovat finální RAM výsledek až k compare/reload registru a výstupnímu pinu podle konkrétního C167/ECU schématu. Reálné AFR, předstih a výkon jsou měřicí otázky; z kalibrační tabulky samotné se nedají dopočítat.
