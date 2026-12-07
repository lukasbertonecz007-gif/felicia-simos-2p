# Oprava bitových adres ve starém disassembly

23. 10. 2026. Oprava se týká interpretace výpisu; originální BIN soubory nejsou měněné.

**Starý `c166-dis` zaměňuje část bitových operandů v interní RAM za obyčejné adresy registrů.** Jeho funkce `cbitaddr` volá `cregw`, přestože C166 rozlišuje kódování krátkého word registru a bitového offsetu. Pro bitoff 0x00–0x7F je základ 0xFD00, nikoli 0xFE00. Pravidlo uvádí [Infineon C166 Instruction Set Manual, tiskové strany 132–133](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf#page=137).

| Bajty / místo v obrazu | Starý popisek | Správný operand |
|---|---|---|
| `2E 06` / 0x1C2B4 | BCLR MDH.2 | BCLR IRAM 0xFD0C.2 |
| `3E 06` / 0x1C354 | BCLR MDH.3 | BCLR IRAM 0xFD0C.3 |
| `6E 00` / 0x04350 | BCLR DPP0.6 | BCLR IRAM 0xFD00.6 |
| `9A 02 0D 40` / 0x0883E | JNB DPP2.4 | JNB IRAM 0xFD04.4 |
| `8A 09 0B 10` / 0x08842 | JB SP.1 | JB IRAM 0xFD12.1 |
| `8A 21 27 90` / 0x0887C | JB T3.9 | JB IRAM 0xFD42.9 |
| `AF 21` / 0x088B2 | BSET T3.10 | BSET IRAM 0xFD42.10 |

Kontrola novým skriptem `04_Skripty/check_c166_bit_addresses_2026_10_23.py` ověřila devět vybraných raw instrukcí ve všech třech obrazech own4326/OK4326/AC4329: **27 shod a správných přepočtů**. Ghidra u 0x0887C a 0x088B2 nezávisle zobrazuje adresu 0xFD42. Výstupy jsou v `bit_address_checks.json` a `ghidra_consumers_v2/selected_listing.tsv`.

Pro bitoff 0x80–0xEF a GPR je třeba rozlišit případný rozšířený kontext a CP. Tato cílená kontrola neprohlašuje celý disassembler za opravený. Dříve doložená chyba binárního vstupu CRLF i chyba dekódování dvoubitového nepřímého registru jsou další, oddělené problémy.

## Dopad na starší závěry

V `03_Analyzy/RE_2026-10-22/code_evidence.md` se u toku kolem 0x08836 objevuje tvrzení o práci s T3.9/T3.10 a návaznosti na timer-control. **Tuto interpretaci odvoláváme:** doložené bitové instrukce pracují s RAM, nikoli s T3. Stejné upozornění platí pro přebírání popisků DPP/SP/STK*/PW* u nízkých bitoff operandů z tohoto Perl výpisu.

Znamená to, že tabulka 0x111BA ještě není přiřazená zapalovacímu časovači, cívce nebo stupňům klikové hřídele. Neznamená to důkaz jiné konkrétní funkce tabulky. Nadále platí raw struktura 16×16 u8 a zpracování výsledku směrem k E2C4 v referenčním programu. Aktuální podrobnosti jsou v `map_111ba_consumers.md`.

Přímé instrukce MOV do DPP0/1/2 ve startupu používají jiné kódování a tato oprava je nevyvrací. Výpočty fyzických adres přístupů k tabulkám se musí kontrolovat odděleně od bitových operandů a od zapojení externí paměti.

Uživatel zároveň potvrdil procesor **SAK-C167SR-LM**. Primární dokumentace ho uvádí jako ROMless, takže vysvětlení pomocí interní ROM tohoto procesoru není použitelné. Doložené opakované čtení a Verify zatím nerozhodlo příčinu FF vzoru; CPU adresa a offset souboru nemají být směšovány bez ověření externí paměťové mapy. Viz `architecture_sources.md` a `code_mapping.md`.
