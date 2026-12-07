# Statická cesta k volání 00:4110 v osobním 5WP4326

Datum: 23. 10. 2026. Analýza je offline a read-only; neproběhlo připojení ECU, měření sběrnice ani zásah do EPROM. Tento report doplňuje starší `architecture_sources.md`: jeho závěr „raw pattern, executed call unconfirmed“ je překonán níže uvedeným nepřímým dispatch řetězcem. Ten potvrzuje statickou dosažitelnost za uvedených podmínek, ne živé provedení při konkrétním startu.

## Vstup a spolehlivost dekódování

Vlastní obraz `01_Originalni_dumpy/AM27C010@PLCC32(0).BIN` má 131 072 B, SHA-256 `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06`. Tři čtení uložená v `xgpro_live` mají stejný hash; dvě Verify prošla. Šlo však o stejnou čtecí cestu T48/XGPro, takže to samo nevylučuje společnou chybu nástroje. Uživatel potvrdil, že vůz s tímto konkrétním čipem běžel; motor se při tomto auditu netestoval. Podrobnosti jsou v [živém auditu XGPro](../xgpro_live/VYSLEDEK_XGPRO_LIVE.md).

Raw výpisy níže byly získány z lokální kopie `08_Nastroje/RE_2026-10-22/c166-dis-binary/c166-dis.pl` s `PERLIO=:raw`; hash kopie disassembleru je `B6FC5E282ED16835E493F92B16D28E43BD2053C34C77065C15E30BC6D8FDFCC5`. Rozhodující jsou bajty ověřené přímo v BIN. Popisky nízkých `bitoff` operandů ani některé další operandy z tohoto Perl disassembleru nepřebírám jako autoritu; viz [ERRATA_BIT_ADRESY.md](ERRATA_BIT_ADRESY.md). Ghidra export `ghidra_consumers_v2` zpracovává **OK4326**, nikoli own0, a má seed na `1:5160`. Oblast `0x15160–0x15217` je ale v own0 a OK4326 byte-for-byte shodná; export potvrzuje dekódování volání v této společné oblasti, nikoli sám o sobě její dosažitelnost.

## Co ukazují bajty

Reset v own0 začíná `FA 01 98 7A` na offsetu 0, tedy `JMPS 01:7A98`. Startup v `0x17A9E–0x17AA6` nastavuje `DPP0=4`, `DPP1=5`, `DPP2=6`. Poté pokračuje inicializace sběrnice; `ADDRSEL1=0x0205`. Potvrzený procesor `SAK-C167SR-LM` je podle [Infineon datasheetu](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf) ROMless, takže interní ROM tohoto čipu nemůže vytvořit skrytý alias programu na `00:4110`. `CALLS` používá výslovné CSP:IP; `CALLS 00:4110` míří na kódový segment 0, offset `0x4110`, bez vlivu DPP. Zda CPU adresa `0x004110` odpovídá témuž offsetu v EPROM souboru, stále závisí na zapojení a dekódování externí paměti; CPU manuál to za ECU schéma nerozhodne. Podrobnější podklady jsou v [architecture_sources.md](architecture_sources.md) a primární [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf) (CALLS, tisková strana 62).

Z resetovací cesty vede k bootstrapu tento raw úsek:

```text
17D42  FA 00 88 DF     JMPS 00:DF88
DF88   E0 0C           MOV R12,#0
DF8A   DA 00 90 DF     CALLS 00:DF90
DF90   D4 4C 6E 85     MOV R4,[R12+#856E]
DF94   08 C2           ADD R12,#2
DF96   D4 5C 6E 85     MOV R5,[R12+#856E]
DF9A   EC F5           PUSH R5
DF9C   EC F4           PUSH R4
DF9E   DB 00           RETS
```

`DPP2=6` převádí použitý datový rozsah `0x856E` na fyzické offsety `0x1856E+`. Bajty `0x1856E` jsou `48 7D 01 00`, far pointer `01:7D48`; trampolína tedy přenese řízení do inicializační rutiny `1:7D48`. Ta na `0x17DF4` volá `CALLS 01:79C0`. Rutina `1:79C0` začíná na `0x179C0` a obsahuje oba následující dispatch mechanismy.

První mechanismus vybírá callback z tabulky na logickém `0x8572/0x8574` podle runtime stavu v RAM `0xFD54`; callback předává stejnému far trampolínovému tvaru. Položka 0 této tabulky je na fyzickém `0x18572`: `00 50 01 00`, tedy far pointer `1:5000`. To dokládá podmíněnou cestu k rutině `1:5000`, pokud výběr scheduleru zvolí položku 0. Kód na `0x15000` v této rutině ukládá byte `0x11` do první fronty na `0xF82F` (hlava `0xF82A`):

```text
15038  E7 F8 11 00     MOVB RL4,#0x11
1503C  C2 F5 2A F8     MOVBZ R5,0xF82A
15040  E4 85 2F F8     MOVB [R5+#0xF82F],RL4
```

Druhý mechanismus v `1:79C0` obsluhuje tři fronty. První má indexy hlavy/ocasu `0xF829/0xF82A` a data `0xF82F`; při čekajícím eventu čte jeho byte, násobí ho čtyřmi a načítá 4B far pointer z tabulky `0x8666/0x8668`. Stejná sekvence se opakuje pro fronty `0xF83F` a `0xF84F` na adresách `0x17A52/0x17A56` a `0x17A82/0x17A86`.

```text
17A16  C0 C4           MOVBZ R4,RL6            ; pozice v první frontě
17A18  F4 A4 2F F8     MOVB RL5,[R4+#0xF82F]  ; event byte
17A1C  C0 A4           MOVBZ R4,RL5
17A1E  5C 24           SHL R4,#2
17A22  D4 4A 66 86     MOV R4,[R10+#0x8666]  ; offset callbacku
17A26  D4 5A 68 86     MOV R5,[R10+#0x8668]  ; segment callbacku
17A2A  DA 01 EC 7F     CALLS 01:7FEC
```

Na `0x17FEC` jsou bajty `EC F5 EC F4 DB 00` (`PUSH R5; PUSH R4; RETS`): jde o far-return trampoline, který předá řízení pointeru načtenému v R4/R5. S `DPP2=6` se logický začátek tabulky `0x8666` nachází na offsetu `0x18666`. Event `0x11` je index 17, tedy položka na `0x18666 + 17×4 = 0x186AA`; její bajty jsou `60 51 01 00`, far pointer `1:5160`.

Handler `1:5160` je v own0 byte-for-byte totožný s OK4326 v rozsahu `0x15160–0x15217`. Obě větve kódu se před `0x151E2` spojí; následující čtyři volání jsou sekvenční:

```text
151E2  DA 00 96 C6     CALLS 00:C696
151E6  DA 00 74 C5     CALLS 00:C574
151EA  DA 00 10 41     CALLS 00:4110
151EE  DA 00 2C 48     CALLS 00:482C
```

Ghidra seeded listing pro referenční OK4326 dekóduje `0x151EA` jako `calls 0x004110`; stejný čtyřbajtový kód je v own0. Starý Ghidra listing own0 označil oblast jako `.byte`. Vzhledem k doloženému tabulkovému dispatchi to není důkaz nedosažitelnosti.

## Závěr a hranice důkazu

Je doložená **staticky dosažitelná podmíněná cesta**:

```text
reset → 1:7D48 → CALLS 1:79C0
      → pokud scheduler vybere položku 0 tabulky 0x8572: 1:5000
      → uloží event 0x11 do fronty 0xF82F
      → pokud dispatcher fronty zpracuje tento event: 0x8666[17] = 1:5160
      → CALLS 00:4110
```

Není tím dokázáno, že příslušný task bit nebo event byly nastavené při konkrétním běhu auta; jde o statickou analýzu, ne trace stavu RAM. Je ale vyvrácen závěr, že jediným důkazem pro `0x151EA` je osamocený raw opcode bez volající cesty.

V own0 jsou bajty `0x4110–0x413F` všech 48 bajtů `FF`; OK4326 má ve stejném rozsahu instrukční data. Od `0x4140` se oba obrazy znovu shodují. Proto při přímém lineárním mapování externí ROM by volání vstoupilo do FF oblasti. Potvrzený ROMless procesor vylučuje vysvětlení pomocí jeho interní ROM, ale **nevylučuje** alternativní adresové dekódování, externí overlay/banku nebo jinou adresovou vazbu na desce. Bez ECU schématu či měření externí sběrnice nelze určit, které bajty CPU na adrese `00:4110` skutečně načetlo. Samotný FF blok není důkaz vadného čipu; uživatel navíc potvrdil provoz tohoto konkrétního čipu a opakovaný dump má stabilní hash. Z těchto statických dat nelze uzavřít, zda šlo o neaktivní podmíněnou cestu, jiné mapování externí paměti, nebo chování kódu při přímém FF fetchi.

Surové rozsahy se dají znovu vypsat například příkazem `PERLIO=:raw perl 08_Nastroje/RE_2026-10-22/c166-dis-binary/c166-dis.pl 01_Originalni_dumpy/AM27C010@PLCC32(0).BIN 17A00 98`; vstupní BIN i původní poznámky zůstaly beze změny.
