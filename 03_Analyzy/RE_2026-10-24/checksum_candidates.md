# Ověření checksumu 5WP4326 / AC4329 — statický nález

Datum: 24. 10. 2026. Provedeno pouze offline z lokálních binárních obrazů a raw výpisů C166; žádný hardware nebyl připojen ani ovládán. Originální BIN soubory, skripty a starší reporty zůstaly beze změny. Rozdíl hodnot na `0x125EA` sám o sobě nebyl považován za důkaz; níže je doložen odpovídající kód, rozsah, seed i výsledek výpočtu.

## Závěr

Kód v segmentu `1` počítá inkrementální CRC-16 s reflektovaným polynomem `0xA001` nad oblastí `1:0000–1:25E9` včetně a porovnává výsledek s wordem uloženým na `1:25EA` (souborový offset `0x125EA`). Počáteční CRC čte z `1:0044`, kde je ve všech čtyřech kontrolovaných obrazech hodnota `0x3038`. To potvrzují instrukce v `1:6A5A–1:6CA6` a přesné nezávislé přepočítání raw bajtů. Jde pouze o kontrolu rozsahu `0x10000–0x125E9` (9 706 B), který zahrnuje kalibrační data; není to checksum celé EPROM a neověřuje první 64 KiB ani zbytek obrazu od `0x125EC` do konce.

| Obraz | SHA-256 | Seed z `0x10044` | Uložené LE word `0x125EA–EB` | Výpočet přes `0x10000–0x125E9` | Shoda |
|---|---|---:|---:|---:|---|
| own 5WP4326 | `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06` | `0x3038` | `CB A3` → `0xA3CB` | `0xA3CB` | ano |
| OK4326 | `C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7` | `0x3038` | `CB A3` → `0xA3CB` | `0xA3CB` | ano |
| vlastní AC4329 | `5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056` | `0x3038` | `06 60` → `0x6006` | `0x6006` | ano |
| archivně ověřený `50.TUN` | `268FF44E09C289ED3A6F39BA6A553B568F96AEF7EBBEE24053702D86D609B762` | `0x3038` | `4B D5` → `0xD54B` | `0xD54B` | ano |

Hlavní tabulka `0x11EAC–0x120AB` leží uvnitř kontrolovaného rozsahu. Při její změně se proto změní výsledek této CRC funkce. Nález **neurčuje**, zda ECU při neshodě blokuje start, přejde do nouzového režimu, nebo pouze nastaví diagnostický stav. U own4326 je blok `0x04100–0x0413F` celý `FF`, ale leží mimo CRC rozsah; jeho obsah tedy neovlivňuje doložený výpočet. To vysvětluje, proč může být tento CRC validní současně s těmito FF bajty.

## Instrukční důkaz a rozsah

Všechny tři obrazy mají shodný kód `0x16A5A–0x16CA7` a shodnou tabulku `0x18168–0x1817B`. Startup nastavuje `DPP2=6`; kód používá logické adresy tabulky `0x8168–0x817A`, které proto v obrazu odpovídají fyzickým offsetům `0x18168–0x1817A`. Raw položky jsou far pointery (offset, segment):

| Offset tabulky | Raw data | Význam doložený čtením v rutině |
|---|---|---|
| `0x18168` (`0x8168`) | `E9 25 01 00` | konec datové oblasti `1:25E9` |
| `0x1816C` (`0x816C`) | `00 00 01 00` | počáteční adresa `1:0000` |
| `0x18170` (`0x8170`) | `EA 25 01 00` | adresa uloženého checkwordu `1:25EA` |
| `0x18174` (`0x8174`) | `4C 00 01 00` | další pointer použitý související větví na `0x16BCE+` |
| `0x18178` (`0x8178`) | `44 00 01 00` | adresa počátečního CRC stavu `1:0044` |

Klíčová cesta v raw disassembly z BIN:

```text
071B4  F2F434E2  MOV R4,0xE234
071B8  66F4C600  AND R4,#0x00C6
071BC  2D35      JMPR Z,0x7228
071BE  DA015A6A  CALLS 1:6A5A

16BD6  F2F46C81  MOV R4,0x816C      ; offset počátku 1:0000
16BDA  F2F56E81  MOV R5,0x816E      ; segment 1
16BDE  F6F420E4  MOV 0xE420,R4      ; průběžný offset
16BE2  F6F522E4  MOV 0xE422,R5      ; průběžný segment
16BE6  F2F47881  MOV R4,0x8178      ; far pointer 1:0044
16BEA  F2F57A81  MOV R5,0x817A
16BEE  DC05      EXTS R5,#1        ; encoded instruction-range field is 0
16BF0  A824      MOV R2,[R4]        ; seed načtený z 1:0044
16BF2  F6F238E2  MOV 0xE238,R2      ; stav CRC

16C14  F2F46881  MOV R4,0x8168      ; far pointer 1:25E9
16C18  F2F56A81  MOV R5,0x816A
16C1C  F2FA20E4  MOV R10,0xE420     ; aktuální adresa
16C20  F2FB22E4  MOV R11,0xE422
16C24  20A4      SUB R10,R4
16C26  30B5      SUBC R11,R5
16C28  ED0D      JMPR UGT,0x16C44   ; nad koncem: porovnat checkword
16C2A  F2FC20E4  MOV R12,0xE420
16C2E  F2FD22E4  MOV R13,0xE422
16C32  E6FE38E2  MOV R14,#0xE238
16C36  DA01766C  CALLS 1:6C76       ; zpracovat jeden byte
16C3A  248F20E4  SUB 0xE420,ONES    ; posun adresy o +1
16C3E  348F22E4  SUBC 0xE422,ONES
16C42  DB00      RETS

16C44  F2F47081  MOV R4,0x8170      ; far pointer 1:25EA
16C48  F2F57281  MOV R5,0x8172
16C4C  DC05      EXTS R5,#1        ; encoded instruction-range field is 0
16C4E  A824      MOV R2,[R4]        ; word z 1:25EA
16C50  42F238E2  CMP R2,0xE238     ; proti vypočtenému CRC
16C54  3D09      JMPR NZ,0x16C66
16C56  E6F2FDFF  MOV R2,#0xFFFD
16C5A  64F234E2  AND 0xE234,R2
16C5E  E092      MOV R2,#9
16C60  74F234E2  OR 0xE234,R2
16C64  DB00      RETS
16C66  E6F4FCFF  MOV R4,#0xFFFC
16C6A  64F434E2  AND 0xE234,R4
16C6E  E084      MOV R4,#8
16C70  74F434E2  OR 0xE234,R4
16C74  DB00      RETS
```

Samotná větev je podmíněná. Přímý caller na `0x071B4` kontroluje `E234 & 0x00C6`; při nule skočí pryč a při nenulovém výsledku volá `1:6A5A`. Uvnitř adresního scan bloku je další gate:

```text
16BC2  6844       AND R4,#4
16BC4  2D23       JMPR Z,16C0C
...
16C0C  F2F434E2   MOV R4,0xE234
16C10  6842       AND R4,#2
16C12  2D30       JMPR Z,16C74
```

Takže CRC update pokračuje jen přes příslušné stavy v `E234`; tato statická cesta sama neprokazuje aktivaci při každém startu.

Celý raw helper `1:6C76` (bajty a lokální c166 výklad; nízké bitové popisky nejsou použité):

```text
16C76  8890       PUSH R9
16C78  DC0D       EXTS R13,#1      ; encoded instruction-range field is 0
16C7A  A98C       MOVB RL4,[R12]
16C7C  C089       MOVBZ R9,RL4
16C7E  E00F       MOV R15,#0
16C80  A84E       MOV R4,[R14]
16C82  5049       XOR R4,R9
16C84  6841       AND R4,#1
16C86  2D06       JMPR Z,16C94
16C88  A84E       MOV R4,[R14]
16C8A  7C14       SHR R4,#1
16C8C  56F401A0   XOR R4,#0xA001
16C90  B84E       MOV [R14],R4
16C92  0D03       JMPR UC,16C9A
16C94  A84E       MOV R4,[R14]
16C96  7C14       SHR R4,#1
16C98  B84E       MOV [R14],R4
16C9A  BC19       ASHR R9,#1
16C9C  08F1       ADD R15,#1
16C9E  46FF0800   CMP R15,#8
16CA2  8DEE       JMPR C,16C80
16CA4  9890       MOV R9,[R0+]
16CA6  DB00       RETS
```

**Errata disassembleru:** lokální Perl výpis tiskne u `DC 05` a `DC 0D` `EXTS ...,#0`. Infineon C166 Instruction Set Manual stanoví pro EXTS počty 1–4; instalovaný keyhana SLEIGH dekodér převádí dvoubitové `irang2` na délku sekvence jako `irang2 + 1` (`c166.sinc`, `SetAtomic`). Raw range field `0` tedy znamená `EXTS ...,#1`. Po této jedné následující instrukci se přístup vrací ke standardnímu DPP mapování. Proto následující `MOV` skutečně čte byte/word v segmentu R13/R5. Kód XORuje dolní bit CRC stavu s dalším bitem byte, posouvá CRC doprava a při feedback=1 aplikuje `0xA001`; opakuje přesně osm bitů. To odpovídá reflektovanému CRC-16 update, nikoli programátorskému byte-součtu. Syntaxi a chování relevantních instrukcí `EXTS`, `SHR` a `XOR` popisuje [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf), tiskové strany 82, 121 a 130. Rovná a nerovná větev pak zapisují různé stavové masky do `E234`; konkrétní reakce motorového řízení na tyto bity není z tohoto kódu samotného určena.

Ekvivalentní reprodukovatelný postup je:

```text
crc = LE16(image[0x10044:0x10046])
for byte in image[0x10000:0x125EA]:
    for bit in 0..7:
        feedback = (crc XOR byte) AND 1
        crc = crc >> 1
        if feedback: crc = crc XOR 0xA001
        byte = byte >> 1
assert crc == LE16(image[0x125EA:0x125EC])
```

Funkce aktualizuje CRC po jednom byte a uloží posunutý pointer, pak se vrací. V `0x16C14–0x16C28` se aktuální 32bit far pointer porovnává s koncem `1:25E9`: když je ještě v rozsahu, byte se zpracuje, adresa se posune o jednu a funkce se vrátí; když už je za koncem, přejde na porovnání checkwordu. V `0x16C44–0x16C74` načte word na `1:25EA` přes jednu instrukci `EXTS`, porovná ho s CRC stavem `E238` a podle shody nastaví odlišné masky v `E234`.

Volající `0x071B4` nejprve provede `E234 AND 0x00C6` a při nule skočí pryč; jen při nenulovém výsledku volá `1:6A5A`. Uvnitř funkce větev na `0x16C0C` pokračuje ve scan části pouze při nenulovém `E234 AND 0x0002`; `0x16BC2` také větví podle `E234 AND 0x0004`. Bez živé RAM trace nelze potvrdit, kdy se větev aktivuje ani zda se scan vždy dokončí. Není tím prokázáno, co motorová řídicí logika provede při nesouladu CRC.

Stejný byte-update helper má druhé volání na `0x16B34`, s CRC stavem `E236` a pointerem `E41A/E41C`. Jeho dynamické počáteční a koncové hodnoty pocházejí z oblasti `0x8148–0x814E`; bez runtime stavu je nelze označit za tutéž kontrolu obrazu ani za mapový rozsah. Konkrétní navazující adresy pro případné pokračování jsou `0x071B4–0x07228`, `0x16A5A–0x16C74` a příprava druhého akumulátoru `0x16AA8–0x16B96`.

## Kandidáti, které nelze zaměňovat

- Historická hypotéza `0x125EA–0x125EB` je nyní kódovým čtením a shodným výpočtem potvrzená jako checkword uvedeného CRC. Původní poznámky jsem neměnil.
- `0x025EA` (offset 0x25EA, segment 0) je jiná oblast; její raw bajty `0D 09` tvoří větev `JMPR`. Checkword leží na offsetu `0x125EA`, tedy v segmentu 1.
- XGPro údaj `0x0125EEF6` odpovídá prostému součtu bajtů celého own BIN; neodpovídá tomuto firmware CRC. Úspěšný XGPro Verify porovnává čip s bufferem programátoru, neprovádí tuto kontrolu firmware uvnitř ECU.
- Archivní CRC32 `C853522E` pro soubor `50.TUN` je CRC položky archivu, ne algoritmus ECU; archivní původ souboru je ověřen v [předchozím auditu archivu](../RE_2026-10-22/binary/report.md).
- V aligned raw disassembly own/OK/AC je `XOR ...,#0xA001` v `0x16C8C`; nebyl nalezen odpovídající XOR immediate `0x1021`. To nevylučuje případnou další ochranu realizovanou tabulkou nebo jiným periferním mechanismem, ale tento konkrétní kontrolní word vysvětluje CRC-16/A001 kód.

Raw výstupy byly nově čtené z BIN přes lokální `c166-dis.pl` s `PERLIO=:raw`; uložený starý textový disassembly nebyl pro ověření potřeba. Own4326, OK4326 a AC4329 mají stejný raw kód helperu a stejnou pointer tabulku; odlišnost výsledného checkwordu přesně odpovídá odlišným datům v kontrolovaném rozsahu. Archivně ověřený 50.TUN je doplňkový test algoritmu pro jiný software/hardware, ne doporučení přenášet jeho data do 5WP4326. Výpočet lze zopakovat skriptem [verify_c166_crc_2026_10_24.py](../../04_Skripty/verify_c166_crc_2026_10_24.py); jeho strojový výstup je [checksum_verification.json](checksum_verification.json). Skript čte pouze vstupy a tiskne JSON; nic do BIN nezapisuje. Žádný upravený BIN nebyl vytvořen ani zapsán.
