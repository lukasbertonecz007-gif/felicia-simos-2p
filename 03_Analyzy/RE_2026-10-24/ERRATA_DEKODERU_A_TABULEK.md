# Opravy dekódování a referenčních tabulek

24. 10. 2026. Originální BIN ani instalované dekodéry nebyly těmito poznámkami upraveny. Raw bajty mají přednost před chybným automatickým popiskem; výklad musí zahrnout stav EXTR/EXTS.

## BFLDL má jiné pořadí polí než BFLDH

[Infineon C166 Instruction Set Manual V2.0](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf), tištěná strana 37: `##` označuje data8, `@@` mask8. Strana 52 uvádí BFLDH `1A QQ ## @@`; strana 53 BFLDL `0A QQ @@ ##`. Strana 53 byla také [vizuálně zkontrolována](BFLDL_manual_p53.png).

| Instrukce z BIN | Správné AND-clear / OR-set pole | Důsledek |
|---|---|---|
| `0x1746A: 1A A8 43 4F` | BFLDH mask=`4F`, data=`43` | T01CON: T1R=1, T1M=0, T1I=3 |
| `0x02100: 1A A9 D0 F0` | BFLDH mask=`F0`, data=`D0` | CCM0 horní nibble D: CC3 přiřazeno T1, compare mode 1 |
| `0x0233E: 0A A9 0F 0D` | BFLDL mask=`0F`, data=`0D` | CCM0 dolní nibble D: CC0 přiřazeno T1, compare mode 1 |
| `0x17AAE: 0A 89 FF 04` | BFLDL mask=`FF`, data=`04` | SYSCON dolní byte 04; CLKEN.7 je nulový |

Operace je `(původní_byte AND NOT mask) OR data`. OR maska může nastavovat i bity mimo AND masku, pokud registr nemá zvláštní ochranu bitů; nejde obecně o přepsání pouze vybraných bitů.

Instalovaný keyhana `c166.sinc` používá u BFLDH i BFLDL stejný konstruktor `DataImmB & mask8`, kde data bere z třetího a masku ze čtvrtého bajtu. BFLDL tedy v této verzi neodpovídá výše uvedenému primárnímu formátu. Shoda tohoto nástroje s Perl výpisem zde není nezávislým potvrzením významu polí. Současné reporty používají ruční výklad podle primární dokumentace.

Doplňková kontrola lokálním Rizin 0.9.1 `rz-asm -a c166 -b 16 -d 0aa90f0d` vypisuje `bfldl 0xff52, #0x0f, #0x0d`, tedy pořadí maska/data shodné s manuálem. Pro `0a89ff04` vypisuje masku FF a data 04; pro `1aa8434f` masku 4F a data 43. To potvrzuje tyto konkrétní operandy; jiné dříve odhalené chyby Rizin tím nejsou odvolané.

## EXTR a ESFR přístup na 0x17466

`0x17464: D1 80` je `EXTR #1`. Následující `0x17466: E6 BE 75 00` proto používá rozšířenou oblast registrů: `F000 + 2×BE = F17C`, tj. **T8IC** podle [C167CR User's Manual V3.1](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf), tištěných stran 22-11 a 22-13. Bez EXTR by short adresa BE byla FF7C/CC2IC; tento popisek je v uvedeném místě chybný.

Datasheet C167CR/SR V3.3 má u T7IC/T8IC ve sloupci 8bitových adres BE/BF, zatímco fyzické adresy uvádí F17A/F17C. To odporuje adresovací rovnici ISA i konzistentní tabulce User's Manual (BD/BE). Zde používáme fyzickou adresu odvozenou z instrukce a konzistentní UM. Nejde o důkaz odlišného periferního mapování SAK-C167SR-LM.

## Rozsah EXTS

Raw `DC 05` a `DC 0D` mají zakódovaný rozsah 0, který znamená **jednu** následující instrukci. Starý Perl tiskne `EXTS ..., #0`; správný počet je `#1`. Ghidra tento konkrétní operand převádí správně. Rozbor CRC už používá opravený počet.
