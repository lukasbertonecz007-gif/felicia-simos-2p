# Mapa 0x111BA: surový tok dat a hranice interpretace

Datum: 23. 10. 2026. Rozbor je statický. Vůči vlastnímu 5WP4326 používám jako křížovou kontrolu 5WP4329 AC a stažený OK4326; nic se nezapisovalo do ECU.

## Závěr

Oblast 0x111BA–0x112B9 je 256bajtová tabulka 16×16 u8. Osa wordů začíná hlavičkou na 0x10AF6, osa bajtů na 0x1081D; obě mají počítadlo 16 a přísně rostoucí uzly. Hodnoty mapy jsou surové bajty 104–239. Celá mapa i obě osy jsou byte-for-byte shodné ve vlastním 5WP4326, AC4329 a OK4326. SHA-256 samotných 256 bajtů mapy je 457270AB60BEF4C9991FD8F08B5A6F0D37616EA60D95E4624119DA80CA407D56.

V referenčním OK4326 a AC4329 Ghidra rozpoznává funkci od 0x004110. Její větev pro ostatní hodnoty FD16 & 7 čte obě osy, zavolá byte lookup na 0x11BA a omezí výsledek na 0–255 do E2C4. Nově ověřená fronta událostí propojuje callback události 0x11 s funkcí 0x15160, která volá 0x004110, a následný callback události 0x12 s konzumentem 0x08390, který čte E2C4. Tato statická cesta je doložena pro OK4326/AC4329, pokud producer události vloží do fronty a scheduler ji obslouží.

Ve vlastním 5WP4326 začíná 0x04110 bajty FF a Ghidra tam funkci nerozpoznává. Raw bajty DA 00 10 41 na 0x151EA jsou voláním 00:4110 v AC/OK; v Ghidra listing vlastního dumpu jsou ale .byte a bez code reference. Podle přímého mapování souboru tedy vlastní 4326 nemá doložený stejný zdroj E2C4, přestože tabulka, callbackové bajty a dispatch tabulka jsou v těchto obrazech shodné. ROMless SAK-C167SR-LM a neověřené vnější adresování čipu nedovolují z těchto BIN souborů samotných rozhodnout, zda CPU skutečně fetchuje přesně tento offset. Adresování 0x11BA → 0x111BA navíc předpokládá DPP0=4 v okamžiku lookupu.

I u AC/OK je nutné odlišit tabulku od jejího fyzikálního jména. Kód podporuje tabulkový lookup a předání výsledku do E2C4, ale **neprokazuje předstih, stupně klikové hřídele ani jinou fyzikální jednotku**. Zejména staré popisky T3.9/T3.10 v lineárním výpisu byly chybně dekódované bitové adresy; navazující cesta se tím neuzavírá k timeru ani k zapalovací periferii.

## Bajty a datový tok

| Offset | Raw bajty | Co dokládají |
|---|---|---|
| 0x04244 | E6 FC F6 0A | Nastaví argument osy 0x0AF6; následující instrukce předají E002 lookupu osy wordů. |
| 0x04250 | E6 FC 1D 08 | Nastaví argument druhé osy 0x081D; následuje vstup E258 do byte-axis helperu. |
| 0x0425C | E6 FC BA 11 | Nastaví argument tabulky 0x11BA. |
| 0x04260 | DA 01 DE C3 | CALLS 01:C3DE, byte 2D lookup helper. Při DPP0=4 odpovídá operand 0x11BA ROM offsetu 0x111BA. |
| 0x042D8, 0x042E4, 0x042EA | F7 8E C4 E2, F7 8F C4 E2, F7 FC C4 E2 | Po lookupu zapisují výsledek/clamp do E2C4. |
| 0x0839A | C2 F6 C4 E2 | Callback FUN_008390 načte E2C4 do R6. Ghidra consumer probe v2 tuto funkci seeduje; relevantní raw bajty jsou stejné ve všech třech obrazech. |
| 0x087D6–0x087DE | F0 46 5C 84 F6 F4 E4 E1 DA 00 36 88 | V callbacku 0x08390 vytvoří R4 = R6 << 8, uloží E1E4 a přímo zavolá 00:8836. Statický dispatch do callbacku je doložen níže. |
| 0x0884E–0x08858 | F2 F4 E4 E1 42 F4 E8 E1 … 9A 21 0B 50 | Ghidra funkce FUN_008836 porovnává E1E4 s E1E8 a testuje softwarový bit FD42.5. |
| 0x08860–0x0886A | 1A 21 00 01 0A 21 58 00 BE 0B F7 8E 8D F6 | Modifikuje RAM word FD42 a zapisuje nulu na F68D; nejde o přístup k T3/T3CON. |
| 0x08C28–0x08C7C | v Ghidra listing E2C4, E1EA, E1E8 | Další výpočty čtou E2C4, tvoří mezihodnotu E1EA a ukládají vypočtené slovo do E1E8. Jednotku ani akční výstup tím neidentifikují. |

## Statický dispatch přes fronty událostí

Nové surové bajty uzavírají dříve neznámou výběrovou část pro callback 0x08390:

| Krok | Offsety a bajty | Závěr |
|---|---|---|
| Producer | 0x15038: E7 F8 11 00 … E4 85 2F F8; 0x15068: E7 F8 12 00 … E4 85 2F F8 | Když producer blok běží, zapisuje event ID 0x11 a následně 0x12 do stejného FIFO na F82F s producer indexem F82A. |
| Queue reader | 0x17A00–0x17A20: čte F829/F82A, položku z F82F, násobí ID čtyřmi | Reader odebere hlavu této fronty a vypočte index pointer tabulky z event ID. Kód také kontroluje dvě další fronty F83F a F84F. |
| Tabulka callbacků | 0x17A22: D4 4A 66 86; 0x17A26: D4 5A 68 86 | Načte dvě word hodnoty z 0x8666+4×ID a 0x8668+4×ID jako offset a segment callbacku. Startup na 0x17AA6 obsahuje E6 02 06 00 (DPP2=6); pokud se DPP2 nezměnil, 0x8666 mapuje na 0x18666. |
| Indirect far call | 0x17A2A: DA 01 EC 7F; 0x17FEC–0x17FF0: EC F5, EC F4, DB 00 | Dispatcher volá stub 01:7FEC. Stub vloží R5 a R4 na stack a provede RETS; podle CALLS/RETS pravidel C166 se tím provede far call na načtený segment:offset a zachová se návrat do readeru. |
| ID 0x11 | 0x186AA: 60 51 01 00 | Offset 0x5160, segment 1 → callback 01:5160 / souborový offset 0x15160. FUN_015160 přímo volá 00:4110 na 0x151EA. |
| ID 0x12 | 0x186AE: 90 83 00 00 | Offset 0x8390, segment 0 → callback 00:8390. FUN_008390 čte E2C4 a navazuje přes 0x87DE na FUN_008836. |

Ghidra consumer probe v2 z OK4326 nalezl/seedoval FUN_015160, FUN_004110 a FUN_008390; dekompilovaný text je označen UNVERIFIED. Raw bytes queue produceru, readeru, stubu, tabulky a relevantních callback bloků jsou byte-for-byte stejné ve vlastním 5WP4326, AC4329 a OK4326. Ve referenčním OK4326/AC4329 je tak staticky doložena podmíněná cesta: pokud producer vloží obě položky a scheduler tuto frontu obslouží, FIFO nejprve zavolá event 0x11 → 0x15160 → 0x4110 → lookup 0x111BA → clamp E2C4, a následně event 0x12 → 0x8390 → čtení E2C4. Vstup do nadřazené scheduler smyčky a její provozní frekvence nebyly z BIN samotných ověřeny.

Pro vlastní 5WP4326 zůstává mezera na 0x04110: callback 0x15160 je v obrazu přítomen, ale jeho CALLS 00:4110 cílí podle přímého mapování na samé FF. Callback 0x08390 i dispatch tabulka jsou přítomné, avšak z vlastního BIN nelze potvrdit, že E2C4 pro tuto událost pochází z mapy 0x111BA. Jiný způsob mapování vnější ROM čipu zůstává otevřený.

## Oprava bitových operandů: T3 byl chybný symbol

Infineon C166 Instruction Set Manual rozlišuje reg od bitoff: bitové offsety 0x00–0x7F mapuje na RAM word adresu 0xFD00 + 2 × bitoff, zatímco 0x80–0xEF patří do bitově adresovatelné oblasti SFR/ESFR. U instrukce JNB je bit operand složen z word offsetu a pozice bitu.

Například 9E 21 je BCLR bitoff.9: 0xFD00 + 2 × 0x21 = 0xFD42, tedy BCLR FD42.9. AF 21 je BSET FD42.10; 8A 21 14 90 je JB FD42.9; 8A 21 14 A0 je JB FD42.10; 9A 21 0B 50 je JNB FD42.5. Ghidra raw listing u těchto bajtů hlásí READ_WRITE@00fd42 / READ@00fd42, což souhlasí s manuálovým výpočtem.

To vyvrací starý popisek T3.9/T3.10. C167 derivatives manual uvádí timerový čítač T3 na FE42H a říká, že timerové registry jsou v nebitově adresovatelné SFR oblasti. Jeho řídicí registr je bitově adresovatelný T3CON na FF42H / A1H; bity 9 a 10 zde znamenají T3OE a T3OTL. Raw kód ale používá bit offset 0x21, který patří do IRAM na FD42, nikoli T3 (FE42) ani T3CON (FF42/A1). Ve funkci FUN_008836 jsou přímé Ghidra reference k RAM FD42, E1E4, E1E8, E1EA a F68D; v tomto výpisu není přímý read/write na FE42 ani FF42.

Perl helper tuto záměnu vysvětluje: cbitaddr() v c166-dis.pl volá cregw() nad polem bit offsetu, který se pak hledá v tabulce c166_sfr.txt; ta pro 0x21 vrátí jméno T3. Tato lookup tabulka je zde použitá pro jiný adresovací režim. Stejným způsobem jsou v tomto bloku podezřelé staré názvy SP, DPP2, T6, PW1, STKUN a ADDRSEL při bitoff < 0x80; raw C166 vzorec i Ghidra je mapují do IRAM.

## Co to znamená pro „předstih“ a úhly

V doloženém kódu jsou konkrétní surové operace: 2D lookup u8, maskování/clamp do E2C4, posun výsledku o 8 bitů do E1E4, porovnání mezihodnot a stavové bity v IRAM. Nebyl nalezen převod na stupně, časovou jednotku, compare/reload hodnotu timeru T3, zápis do T3CON, ani prokázaná cesta na pin T3OUT či zapalovací cívku. Posun << 8 pouze dokládá binární škálování hodnoty v této mezivýpočtové cestě; sám neurčuje stupně nebo mikrosekundy.

Nejpřesnější současný popis je: **16×16 raw u8 kalibrační kandidát; statický dispatch v OK4326/AC4329 propojuje event 0x11 s lookupem 0x111BA a event 0x12 s callbackem zpracovávajícím E2C4. Přesná fyzikální funkce zůstává neprokázaná.** U vlastního 5WP4326 dispatch tabulka i callbacky existují, ale přímý cíl mapového volání 00:4110 je pod přímým mapováním vyplněný FF, takže zdroj E2C4 z mapy 0x111BA není pro tento obraz potvrzen. Označení „předstihová mapa“ a převod hodnot na ° klikové hřídele zůstávají nepodložené.

## Použité důkazy a zdroje

- Binární mapa/osy byly přepočteny přímo ze souborů; own/AC/OK mají pro 0x111BA stejných 256 B. SHA-256 own ROM: 67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06; AC ROM: 5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056; OK4326: C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7.
- Výstup Ghidra consumer probe v2 (ghidra_consumers_v2/selected_listing.tsv) je z OK4326 (SHA před/po stejný), projekt read-only, DPP kontext UNKNOWN; pseudokód decompiled_UNVERIFIED.c.txt je pomocný náhled. Primární jsou raw bajty a decoded listing.
- [Infineon C166 Family Instruction Set Manual, sekce 6.1 a formát JB/JNB](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf) popisuje mapování bitoff a složení bit adresy.
- Tentýž C166 manuál, instrukce CALLS/RETS, popisuje stackový návratový rámec použitý indirect far-call stubem 01:7FEC.
- [Siemens/Infineon C167 Derivatives User's Manual, oddíl GPT1 a registr T3](https://community.infineon.com/gfawx74859/attachments/gfawx74859/LegacyMicrocontrollers/6434/1/2594108.pdf) zahrnuje C167SR; uvádí T3=FE42H, nebitově adresovatelný timer register, T3CON=FF42H/A1H a názvy jeho bitů.
- Relevantní lokální raw výstupy: 03_Analyzy/RE_2026-10-22/ghidra_final/{own_0,AC4329,OK4326}/listing.tsv, 03_Analyzy/RE_2026-10-23/offline_next/ghidra_consumers/selected_listing.tsv, 03_Analyzy/RE_2026-10-22/disassembly/{own_0,AC4329}.disassembly.txt a původní BIN.
