# Co spouští 125A6 a kam se ukládá adaptace klepání

15. 12. 2026 · Felicia 1.3 MPI, Siemens 5WP4326

**`125A6` je tlaková korekce společná pro čtyři výpočetní sloty zážehu.** Dvě tabulky skoků shodně určují, které varianty ji povolí. V běžném startovacím modelu se všemi třemi lokálními výpisy EEPROM vychází vypnutá. Ve stejném výpočtu se používá ještě naučené pole 16×4, které má vlastní osy a ukládá se do EEPROM. Vypnutí `125A6` samo o sobě nevyřazuje regulaci klepání.

[Výsledky, meze a kontrolní součty](volba_a_adaptace.json) · [Ověřovací skript](../../04_Skripty/verify_knock_storage_2026_12_15.py) · [Navazující záznamy klapky a paliva](neprima_cteni_a_korekce.md) · [Přehled zbývajících adres](audit_zbyvajicich_adres.md) · [Předchozí doklady regulace klepání](../RE_2026-12-04/audit_klepani_ustalene_zatizeni.md)

## 1. Volba ze dvou nezávisle uložených seznamů cílů

Dřívější výklad založený pouze na ROM[`1004F`] = 0x08 byl neúplný. Na `5E7E–5E86` je `0x08 & 0x37 = 0`. Skok na `5F62` **přeskočí jak nastavení, tak mazání** FD28.4 i zápisy E212 z této části kódu. O výsledku pak rozhoduje další cesta.

1. Na běžné startovací cestě `17C6A–17CF2` pokrývá test paměti oblast E000 až E7FE včetně E212. Úspěšný druhý průchod zapíše postupně 0x5555, 0xAAAA a po přičtení 0x5556 nulu v 16 bitech. Chybová větev na `17CE4` má vlastní nulování. Z toho vychází počáteční E212 = 0.
2. `17D7A → 8E10`, `8E18 → D528` načte pracovní obraz od E584. `8E34/8E38` testuje výsledek `5D74` před voláním `5DD6`, `D696` a `D894`. Srovnávaná šestice ROM[`10008–1000D`] a ROM[`18034–18039`] je shodná ve všech čtyřech obrazech. Zde sledujeme řádný průchod přes `8E3C`.
3. `D69A–D6D8` porovnává u16 na E596, E598 a E59A. Odpovídají offsetům `12`, `14` a `16` v lokálním souboru M93C56 v uspořádání x16. Shodná nenulová dvojice nahradí E212. **Shodná nula ponechá původní hodnotu.** Tři různé hodnoty vedou na chybovou větev. U všech tří dostupných souborů jsou všechna tři slova nulová. Výsledek E212 = 0 platí za uvedeného startovního předpokladu. Při opakovaném volání s dříve nenulovým E212 by nuly samy o sobě nulu nezaručily.
4. `D700–D712` pro E212 ≤ 10 přečte 16bitový cíl na `1820C + 2×E212`. Druhá cesta `1930A–1933C` má meze z `10083/10085`, tedy 10 a 0. Používá `184E8 + 2×R7`. `193C0` uloží R7 do E212 a `DC80` zkopíruje slovo do všech tří pracovních pozic. Pro hodnoty mimo rozsah z těchto tabulek nic neodvozujeme.

| Index | Cíl od `1820C` | Cíl od `184E8` | FD28.4 pro `125A6` | FD28.6 |
|---:|---|---|---|---|
| 0 | D714 | 1933E | 0 | 0 |
| 1 | D720 | 1934A | 0 | 1 |
| 2 | D72C | 19356 | 1 | 0 |
| 3 | D738 | 19362 | 0 | 0 |
| 4 | D744 | 1936E | 0 | 0 |
| 5 | D750 | 1937A | 1 | 1 |
| 6 | D75C | 19386 | 1 | 0 |
| 7 | D768 | 19392 | 1 | 0 |
| 8 | D774 | 1939E | 0 | 0 |
| 9 | D780 | 193AA | 1 | 0 |
| 10 | D78C | 193B6 | 1 | 0 |

Skript načte všech 22 cílů a dekóduje vždy pět instrukcí BSET/BCLR. Obě větve se pro každý index shodnou ve všech bitech masky 0x005B. Význam výbavy nebo názvy verzí odpovídající těmto číslům nejsou zjištěné. Tato podmínka je doložená funkce programu. Skutečná volba běžící ECU při jízdě se neměřila.

## 2. Převod `125A6` až do povelu

- `87E2 → A352` potřebuje FD28.12. `5E3A–5E44` ho povoluje bitem 7 z `1004D`. E2E1 a E2E2 jsou držené hodnoty otáček a tlaku. `A366–A3BE` je obnovuje nezávisle při absolutní změně alespoň 2 kroků otáček (64 ot/min) a 6 kroků tlaku (3 kPa).
- `A3C2–A424` nastaví FD1C.2, když E2E2 dosáhne výstupu `1137A` a FD12.0 i FD12.1 jsou nulové. `1137A` má ve všech obrazech osm shodných řádků `F0 74 74 74`. Závislost na E24E zde početně mizí. Při E253 ≤ 97 je práh 240 (120 kPa), při E253 ≥ 111 je 116 (58 kPa). Mezi nimi vychází `240 − floor(124 × (E253−97) / 14)`. E253 je v krocích 0,75 °C s posunem −48 °C. Snímač a tlaková náhrada jsou popsané v [rozboru E258](../RE_2026-12-04/audit_castecne_zatizeni.md).
- `AC0E–AC16` vyžaduje FD1C.2 = 1 a FD4A.3 = 0. Při FD28.6 = 1 upraví `AC1A–AC36` místní hodnoty slotů 0 a 2 o signed ROM[`101EF`] = −14 se saturací. Sloty 1 a 3 zůstávají na svých místních hodnotách. `AC6C` pak pro `125A6` vyžaduje ještě FD28.4 = 1. Pokud selže některá z prvních dvou bran, `ACD6–ACF2` použije přímo F698 až F69B.
- `AC70–AC80` čte osu `10995`, čtyři uzly u8 E2E2 = 112, 136, 160, 184, tedy **56, 68, 80, 92 kPa absolutně**. Hodnoty `125A6–125A9` jsou `F7 F7 F2 F2`. První výpočet je interpolace u8 s ořezem na krajích. Až výsledek se interpretuje jako signed byte.
- Pro všech 256 možných vstupů p = E2E2 dává přímo provedený kód `1C264/1C3A8/1C476` výraz `−9 − floor(5 × clamp(p−136,0,24) / 24)`. Například p = 148 (74 kPa) dává **−11 interních kroků**. Jde o výpočet při povolené větvi. V dostupných souborech po popsané inicializaci přispívá `125A6` nulou.

| E2E2 včetně mezí | 0–140 | 141–145 | 146–150 | 151–155 | 156–159 | 160–255 |
|---|---:|---:|---:|---:|---:|---:|
| Podmíněný příspěvek | −9 | −10 | −11 | −12 | −13 | −14 |

`AC90/ACA4/ACB8/ACCC` přičtou výsledek ke každé místní složce přes `1BEAE` se saturací −128 až 127. Pro slot s = 0 až 3 označme výsledný místní příspěvek L. `ACF6–AD9C` provede ve dvou samostatných krocích `u = clamp(E2C5 + (E2E9[s]−128), 0, 255)` a `w = clamp(u + L, 0, 255)`. Po CPL uloží `255−w` do F872+s a F6A6+s. Převod na absolutní stupně vůči mechanické HÚ zůstává otevřený.

## 3. Naučené pole mimo EPROM

`A6FE–A716` vyžaduje FD1C.2 a nulové FD4A.3 i FD4A.6. `A71E` a `A72A` použijí diskrétní výběr na osách `10948` a `10959`. `A72E–A738` uloží index `j = 4 × řádek + sloupec` do E2E4 dříve, než další příprava os přepíše pracovní registry. Indexy jsou číslované od nuly.

| Osa | Rozměr a převod | Výběr |
|---|---|---|
| `10948` | 16×u8, E2E1 ×32 ot/min | 16, 26, 36, 56, 88, 113, 131, 147, 163, 173, 250, 250, 250, 250, 250, 250 |
| `10959` | 4×u8, E2E2 ×0,5 kPa | 112, 136, 160, 184 |

Čtení se vrací od konce k poslednímu uzlu ≤ vstupu. Pod první mezí vybere index 0. Při 249 je řádek 9, od 250 rovnou 15. Řádky **10 až 14**, tedy indexy **40 až 59**, tímto výběrem nelze zvolit. Vyzkoušení celého rozsahu obou bajtů dává **44 z 64** kombinací ještě před ostatními podmínkami. Hodnota 250 odpovídá 8 000 ot/min v interní škále. Dosažení takových otáček na motoru z výsledku neplyne.

- Aktivní adresa je `E2F6 + 64×s + j`. Čtyři pracovní oblasti začínají `E2F6`, `E336`, `E376` a `E3B6`. `A426` přebírá F680. Vazbu stavů 0/1/2/3 na sloty 2/3/0/1 ukazuje `18128`. Pořadí fyzických válců z toho samotného určit nelze.
- Při E2DD ≠ 0 jde kód přes `A922–A948`. Při změně indexu a E2DD = 0 jde přes `A870–A894`. Obě místa čtou uložený bajt a násobí 256. Při změně indexu `A89C–A918` ještě omezuje krok vůči dosavadnímu stavu. `A976–A986` zahrne E2DE, následují další meze a teprve poté zápis E2E9[s]. Ustálený stejný index má vlastní výpočet.
- Při splnění podmínek učení a vypršení čítačů upravují `AB50–AB86` a `ABA4–ABDA` uložené buňky po jednom směrem k E2E9[s]. `AC0A` aktualizuje další kopii. [Čítače, tlakové brány a omezení](../RE_2026-12-04/audit_klepani_ustalene_zatizeni.md)

### Vazba na lokální soubory M93C56

`D52C–D538` předává E584, počáteční slovní index 0 a délku 0x65 slov do `DF28`. `DF3A–DF54` volá `170E4`, převezme slovo přes F738, posune číslo slova o 1 a adresu v paměti o 2. Pro použité rozsahy tedy platí `offset souboru = adresa bufferu − E584`. Výklad odpovídá uložené orientaci x16 a kontrolním slovům v pořadí little endian.

| Offset souboru | Buffer | Význam |
|---|---|---|
| `2A–69` | E5AE–E5ED | 64 bajtů společného výchozího pole |
| `6A` | E5EE | Globální složka E2DE |
| `6B` | E5EF | Součást součtu, další význam neprokázán |
| `6C–6D` | E5F0–E5F1 | u16 LE, `(1 + součet bajtů 2A až 6B) mod 65536` |

`D894–D96A` volá součet `DF6A` nad 66 bajty. Při shodě a ROM[`10149`] ≠ 1 načte každou buňku do všech čtyř slotů a omezí ji shora na 128. Stejnou horní mez má E2DE. Při selhání nebo volbě výchozích hodnot dostane pole i E2DE hodnotu 128. Ve všech čtyřech obrazech je `10149` nula.

`DD00–DD76` při FD28.12 ukládá do pracovního bufferu pro každou pozici `min(128, floor((s0+s1+s2+s3)/4) + b)`. Při FD22.10 je b = ROM[`1012E`] = 2, jinak 0. Následuje E2DE a nový součet. Volání `1BA52/1BB32/1BC02` mají následnou přípravu rozsahu od E58A na `1BA66/1BB46/1BC16` a volání `DE90`. **Z jediného uloženého průměru nelze zrekonstruovat původní čtyři různé hodnoty.**

| Lokální vzorek | Součet v souboru i výpočtu | Buněk pod 128 | Minimum a index | E2DE |
|---|---|---:|---|---:|
| `M93C56(x16).BIN` bez dalšího popisu | 1F59 | 27 | 102 při j=7 | 128 |
| Označený 5WP4329 s klimatizací | 2042 | 12 | 114 při j=10 | 128 |
| Označený „po startu“ | 1F59 | 27 | 102 při j=7 | 128 |

V prvním vzorku je minimum na souborovém offsetu `31`, řádek 1, sloupec 3. Odpovídá drženým otáčkám v intervalu [832, 1 152) ot/min a drženému tlaku od 92 kPa. Po inicializaci je na E2FD, E33D, E37D a E3BD. Z hodnoty 102 nelze určit počet událostí klepání ani úhel jiskry.

První a třetí vzorek mají identický zkoumaný 68bajtový blok. Prostřední se liší v **29 ze 64 buněk**. Všech 20 přeskočených buněk má ve všech vzorcích hodnotu 128. Název souboru bez dalšího popisu nepotvrzuje původ v konkrétní jednotce. Porovnání nedokládá příčinu rozdílů ani dobu mezi čteními.

## Reprodukce a hranice důkazů

Oba nové skripty čtou obrazy pouze ke kontrole. V kořeni projektu lze spustit `python -B 04_Skripty/verify_lookup_coverage_2026_12_15.py` a `python -B 04_Skripty/verify_knock_storage_2026_12_15.py`. Druhý vyžaduje tři lokální soubory M93C56. Čte pouze `12–17` a `2A–6D`. Rekonstrukce se stejnými počátečními sloty a b = 0 vrátila shodných 68 bajtů pro každý vzorek. Odmítnutí chybného součtu se zkouší pouze v paměti skriptu.

Vlastní 4326 obsahuje přímo tabulky, rozhodnutí `D696`, oba seznamy cílů, výpočet i čtení a skládání pracovního pole. Skript porovnává 58 vyznačených rozsahů napříč čtyřmi obrazy. **Příjem slova na `39F0` je pouze z referencí** OK4326, AC4329 a 5WP4352, protože vlastní 4326 má v `39F0–39FF` výplň FF. Veškeré výsledky popisují dostupný firmware a soubory, bez připojení k ECU.
