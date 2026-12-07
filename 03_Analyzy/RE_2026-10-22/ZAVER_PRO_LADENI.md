# Felicia SIMOS 2P: ověření podkladů pro ladění

**Doplnění 23. 10. 2026:** nový živý Read/Verify opakuje stejný obraz 4326 a uživatel potvrdil provoz auta s tímto čipem. Nově nalezená chyba bitových popisků Perl disassembleru ruší předběžnou návaznost na T3/timer; viz [oprava bitových adres](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md) a [živá kontrola](../RE_2026-10-23/xgpro_live/VYSLEDEK_XGPRO_LIVE.md). Samotný FF vzor nadále není důkaz vadného čipu.

Datum: 22. 10. 2026. Primární cíl: vlastní standardní 5WP4326; srovnání s 5WP4329 z jednotky s klimatizací. Soubor 50.TUN slouží jen jako další porovnávací obraz.

**Kompletní definice map pro bezpečné ladění zatím není ověřená.** Dnešní práce ověřuje obsah souborů, struktury vybraných tabulek a konkrétní instrukce. Nenahrazuje opakované získání dat z čipu, doložení jednotek, checksum algoritmu a měření skutečné ECU. Nebyl vytvořen upravený obraz pro zápis ani soubor XDF/A2L, který by neověřené názvy vydával za hotové definice.

## Nejdůležitější závěr pro vlastní 5WP4326

Tři vlastní 128KiB soubory `(0)`, `(1)` a `(3)` jsou shodné. SHA-256:

`67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06`

Proti internetové referenci `OKSkodn___S.4326` má vlastní soubor 2 037 odlišných bajtů. Na všech má `FF`. Odchylky tvoří 32 zarovnaných bloků po 64 bajtech: `0x30C0, 0x31C0, …, 0x3FC0` a `0x4000, 0x4100, …, 0x4F00`. Jedenáct bajtů v těchto blocích má `FF` i reference, proto počet odlišných bajtů není přesně 2 048.

V referenci a AC obrazu je na `0x04110` vstup rutiny; existuje i přímé volání `DA 00 10 41` na `0x151EA`. Ve vlastním obrazu leží vstup `0x04110` v bloku `FF`. Chybí také část větví kolem `0x04200–0x0423F`, přestože pozdější části této oblasti obsahují smysluplný kód. To je konkrétní překážka ověření celé cesty z vlastního obrazu. Nejde pouze o rozdílné hodnoty kalibrace.

Data samotná nedokazují příčinu: může jít o získání/uložení obrazu nebo vlastnost skutečného obsahu. Tři shodné soubory nevylučují stejnou systematickou chybu čtení. Stažená reference má neověřený tovární původ; její bajty se nesmějí automaticky doplnit do vlastního obrazu a označit za opravu.

Kalibrační polovina od offsetu `0x10000` je vůči OK4326 shodná. To umožňuje dál rozebírat tabulky, ale nepotvrzuje úplnost celého obrazu pro zápis.

## Co lze znovu zkontrolovat

| Předmět | Doložený výsledek | Co zůstává otevřené |
|---|---|---|
| `0x11EAC–0x120AB` | 16×16 hodnot u16 little-endian; v OK4326/AC4329 větev předává tabulku rutině `01:C42C` a ukládá do `E0EE`, další výpočet do `E0F0`; tyto jednotlivé instrukce se ve vlastním obrazu shodují | Ve vlastním obrazu není kvůli vstupu rutiny v bloku FF potvrzena dosažitelnost celé cesty. Fyzikální jednotka a konečný význam výstupu chybí; název „hlavní palivo/výkon“ není hotový důkaz |
| Osa `0x1099A` | u16 počítadlo 16; vlastní body až od `0x1099C`; vstup z `E002` | Otáčková škála je silně podložená kódem; metrologické ověření signálem ECU chybí |
| Osa `0x107A1` | u8 počítadlo 16; body od `0x107A2`, hodnoty 28–208 | Vstup se větví mezi `E258` a `E01B`; žádná doložená jednotka kPa, mg/zdvih ani procenta |
| `0x111BA` | Aktivní kandidát 16×16 u8, osy `0x10AF6` a `0x1081D`; větev s výsledkem do `E2C4` | Přesný předstih, znaménko, offset a stupně klikové hřídele nejsou potvrzené |
| `0x10D31` | 4 hodnoty u8; osa `0x10652`; lookup a následné násobení čtyřmi | Fyzikální role výstupu není prokázaná; staré CSV není přesná emulace CPU |
| `0x10D35` | Kandidát 3×8 u8; osy `0x109E0` a `0x10661`; doložený lookup a navazující aritmetika | Přímé přiřazení palivu/vzduchu a teplotní převod konkrétní RAM veličiny |
| `0x11570` | Kandidát 4×4 u8; osy `0x10B18` a `0x1065C`; zpracování kolem `0x086FA` | Fyzikální role a jednotka; nelze prostě převzít název ze starých poznámek |
| `0x103CC` | 50 v OK4326, 120 v AC4329; kód má podmíněný přídavek při bitu varianty | Přímá vazba bitu na sepnutí kompresoru není samostatně dokázaná |
| `0x100DB`, `0x100E1` | Skutečné bajty a jejich rozdíly jsou doložené | Přesné chování vypnutí/obnovení v jednotlivých režimech vyžaduje celý řetězec podmínek |
| Kontrolní součet | Žádný ověřený algoritmus pro tuto konkrétní rodinu/SW | Rozsahy, uložení, endianness, výjimky a nezávislý test |

Všechny adresy tabulek jsou offsety v souboru. Převod přímého operandu např. `0x1EAC` na fyzickou adresu `0x11EAC` předpokládá DPP0=4. Zápis DPP0=4/DPP1=5/DPP2=6 ve startupu je přímo doložen; trvalá platnost hodnot ve všech větvích nebyla automaticky předpokládána.

Hlavní tabulka a obě její osy jsou shodné ve vlastním 4326, OK4326 i AC4329. Platný 50.TUN mění 36 buněk, v posledních šesti řádcích a sloupcích. Maximum změny hodnoty je přibližně 12,6522 %. To není měření výkonu ani příslib stejné změny výkonu. Změna sousedního bodu se při interpolaci může projevit i pod otáčkami prvního změněného uzlu.

## Nástroje, které byly skutečně použity

- [Ghidra 12.1.2](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.2_build) s [C166 modulem v1.2.2](https://github.com/keyhana/c166-ghidra-module/releases/tag/v1.2.2), portable Temurin JDK 21. Oficiální archivy byly ověřeny SHA-256. Verze odpovídá distribučnímu balíčku rozšíření. Manifest je v projektové složce `08_Nastroje/RE_2026-10-22/manifest.json`.
- [Ghidra Headless skill](https://github.com/keyhana/c166-ghidra-module/blob/v1.2.2/.agents/skills/ghidra-headless/SKILL.md): použit pro raw import, oddělené projekty a čtení diagnostiky. Nebyl instalován globální skill.
- [c166-dis](https://github.com/jmarcgit/c166-dis): vytvořena samostatná kopie s jedním patchem `binmode(IFILE)`. Výstupy jsou ověřené na každý bajt i offset. To nepotvrzuje správnost všech operandů ani rozlišení kódu a dat.
- [Rizin 0.9.1](https://github.com/rizinorg/rizin/releases/tag/v0.9.1): použit jako další nezávislý dekodér vybraných raw instrukcí. Jeho automatické DPP/EXTP reference nejsou považovány za ověřenou paměťovou mapu této ECU.
- Vlastní nové Python skripty pro binární shody, hashe, export a kontrolu Ghidra výstupů. Původní analytické skripty nebyly spuštěny přes jejich zapisující `main()` ani upravovány.

Ghidra modul nabízí varianty C167CR/CS. Jejich existence neprokazuje přesný typ zde osazeného procesoru ani úplný model periferií C167SR. Import používá `C166:LE:16:default`, `tasking`, bázi 0 jako pracovní interpretaci obrazu. DPP kontext je v projektu úmyslně nevyplněný; pseudokód není přesný simulátor ECU.

Poslední tři headless běhy skončily s návratovým kódem 0 a bez timeoutu. Z každého exportu bylo zpětně složeno všech 131 072 bajtů a porovnáno se vstupem; prošlo také devět konkrétních dekódovacích kontrol na každý obraz. To neznamená kompletní analýzu programu: Ghidra označila jako instrukce 2 934 míst ve vlastním obrazu a 3 060 v každé referenční variantě; zbytek exportuje jako bajty. Tyto počty nejsou celkový počet skutečných instrukcí ECU.

Při startu Ghidra se objevila chyba XML konfigurace Log4j související s cestou s diakritikou. Výstupy proto doprovází zachycený stdout/stderr v `ghidra_final/logs/`; nepředpokládá se bezchybná samostatná konfigurace loggeru. Export, zdrojové hashe a byte/address kontroly přesto prošly. Tento technický výsledek není ověření periferií ani běhu auta.

## Potvrzené chyby starých podkladů a nástrojů

Starý AC disassembly rekonstruuje jen 131 057 bajtů. Je přesně původním obrazem po nahrazení všech 15 dvojic CRLF jediným LF. Od první chyby u `0x0473C` jsou jeho adresní údaje nespolehlivé.

Další chyba je přímo v pomocné funkci `cRw` starého Perl dekodéru: při dvoubitovém kódování nepřímého registru vyjde z `11` registr 12 namísto 3 kvůli pravému doplnění bitů v `pack`. Bajty `48 5B` na `0x1C2CC` znamenají `CMP R5,[R3]`; Ghidra i Rizin tento výsledek potvrzují. Starý text uvádí `[R12]`. Formát `48 n:10ii` potvrzuje i [Infineon Instruction Set Manual, tištěná str. 63](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf). Patch binárního vstupu tuto druhou chybu záměrně neopravuje; zachováváme ji jako doloženou limitaci původního nástroje.

Ani Rizin není bezchybný: u raw `C2 FD 54 E2` na `0x04136` v OK4326 vypisuje cíl `RH6`, zatímco MOVBZ má word cíl `R13`. Rozpor je zaznamenaný v `rizin/RIZIN_CROSSCHECK.md`. Souhlas dvou nástrojů u jednoho opcodu nelze rozšířit na záruku celé instrukční sady.

Jedna kopie 50.TUN je celá nulová. Použitá větev `_7z` má správných 131 072 bajtů a CRC32 `C853522E`, které odpovídá uloženému archivu. To ověřuje shodu s archivem, nikoli vhodnost jeho kalibrace.

Staré výstupy pojmenované „emulace“ jsou matematické výpočty tabulek. Celočíselnou aritmetiku, saturace, příznaky CPU, všechny větve a skutečný časový běh ECU dosud kompletně neemulují. Tvrzení o přesných kW a názvy některých map proto nelze převzít jako ověřené.

## Jak číst nové soubory

- `binary/report.md` a `binary/overeni_re_2026_10_22.json`: nezávislé počty, hashe, kontroly podpisů a zachování vstupů.
- `binary/map_0x11EAC_4way_16x16.csv`: všech 256 buněk čtyř obrazů. Jednotka hodnot zůstává raw.
- `disassembly/disassembly_validation.json`: byte/address kontrola opraveného vstupu Perl nástroje, včetně jeho dalších omezení.
- `ghidra_final/`: aktuální projekty a exporty. `listing.tsv` obsahuje skutečné bajty; nedekódovaná místa mají `.byte`. `decompiled_UNVERIFIED.c.txt` je pomocný pseudokód.
- `ghidra_final/verification.json`: rekonstrukce celého 128KiB exportu proti vstupu a konkrétní kontroly vybraných dekódů.
- `code_evidence.md`, `catalog/` a `rizin/`: doplňkové řetězce, heuristický index lookup volání a nezávislé dekódování. Heuristický kandidát není identifikovaná ladicí mapa.

Katalog obsahuje 286 unikátních offsetů cílených lookup/axis volání v porovnávaných obrazech; 268 má stejné raw volání ve všech třech. Ve vlastním obrazu Ghidra v tomto omezeném průchodu potvrzuje 38 těchto call-site, v každé referenční variantě 49. Nejde o 286 ověřených map: zahrnuty jsou osové pomocné rutiny, opakovaná volání i možné kódově vypadající bajty v datech. Podrobnosti jsou v `catalog/report.md` a CSV.

Složky `ghidra` a `ghidra_v2` zachovávají předběžné pokusy a nejsou výchozími projekty pro další práci. Při kontrole byly opraveny dva ručně zadané počátky uvnitř operandů; v posledním běhu se navíc nepředpokládá vstup referenční funkce tam, kde vlastní obraz obsahuje `FF`. Použít `ghidra_final`.

## Co je potřeba k dokončení definic pro ladění

1. Nezávislé nové přečtení původního EPROM se správným typem čipu, ověřeným adaptérem/kontakty a porovnáním problematických 64B bloků. Ideálně jinou čtecí cestou. Ze stejného souboru tento důkaz nevytvoříme.
2. Pro každou mapu dotáhnout vstupní veličiny, rozsahy a jednotky, režimovou volbu, celočíselnou interpolaci, saturace a výstupní consumer až k potvrzenému hardwarovému nebo diagnostickému signálu. Nezávisle zkontrolovat paměťový model a DPP změny.
3. Najít a ověřit checksum algoritmus přesné verze, včetně rozsahů a kontrolovaných polí. Generic CRC shoda ani rozdíl slova na `0x125EA` nestačí.
4. Teprve s těmito důkazy vytvořit XDF/A2L definice s přesnými jednotkami. Ověření za chodu vyžaduje vhodné signály/logování ECU; vliv změn směsi/předstihu na motor se prokazuje měřením, nikoli procenty rozdílu tabulky.

V tomto běhu se k ECU ani programátoru nepřipojovalo, nic se neflashovalo a původní dumpy zůstaly beze změny. Výsledkem je ověřitelný podklad a konkrétní seznam chybějících důkazů, nikoli potvrzená kalibrace pro zápis.
