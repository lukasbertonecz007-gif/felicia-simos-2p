# Rozměrový řetězec tabulky 11EAC k diagnostickému E0E8

Datum: 4. 11. 2026. Tento průchod rozlišuje syrový výstup kalibrační tabulky od pozdější interní veličiny a od diagnostické doby vstřiku. Export `ghidra_consumers_v2` pochází z úplné reference **OK4326**, nikoli AC4329. Doplněn je cíleným OK4326 výpisem [unit_limiter_probe](unit_limiter_probe/targeted_listing.tsv). BIN nebyl zapsán ani změněn; přechodné dekódování Ghidry nebylo uloženo do programové databáze. Kontrolní hashe vstupů i programové databáze jsou v [verification.json](unit_limiter_probe/verification.json); podpůrná metadata projektu jsou z této kontroly vyloučena.

## Závěr

ROM tabulka 11EAC vrací u16 hodnotu do E0EE. Kód ji může dále násobit poměrem E291/128, koeficientem E144/4096, E0EC/2048, dalšími offsety a koeficientem F69C/128, poté aplikuje spodní mez z ROM wordu `0x10226` (**288 raw jednotek**) a korekční cestu do E0E8. Buňka tedy není přímo konečnou dobou vstřiku. Samotné bezrozměrné násobitele ale nedokazují, že vstup a výstup mají odlišný fyzikální rozměr; přesný převod raw buňky na základní čas zůstává neprokázaný.

E0E8 je pevně navázáno na diagnostické pole doby vstřiku: skupina 000 posílá jeho horní bajt do pole 9 a skupina 004 volá převodník, který čte E0E8. Manuálové hodnoty 1,02–3,06 ms odpovídají přibližně 1,02 ms na krok **horního bajtu**, tedy asi 3,98 µs na jeden raw krok **plného wordu E0E8**. Po zohlednění zaokrouhlení příručky je to konzistentní s nominálními 4 µs. Skutečný časový krok nebyl změřen.

## Potvrzené násobitele

### Od E0EE k E0F0

Ve větvi 004110 je E0EE výsledkem bilineárního u16 lookupu tabulky 11EAC. Potom se u8 E291 vynásobí dvěma a použije se saturující pomocník C106:

E291 = C11A(A, B), kde A = u8(PTR_DAT_000193) + 0x16C a B = 2 × (E122 + 0x16C)

C11A pro kladný nenulový dělitel vrací min(255, floor(256 × A / B)). V doložené větvi je A=455 a B=2×(E122+364), takže B je kladný; nulový dělitel se pro tuto rovnici nepoužívá. Následný kód:

E0F0 = min(65535, floor(E0EE × E291 / 128))

Tedy E291/128 je Q7 násobitel a jednotkový násobek odpovídá E291=128. E291 se ale v 004110 počítá dynamicky z poměru; v tomto průchodu nebyl nalezen bezpodmínečný inicializační zápis E291=128. Jednota je vztažná hodnota, nikoli prokázaný běžný default.

### Od E0F0 k E0E6

Ve větvi 004442, která používá E0F0, se z R7=0xE12A načte koeficient přes [R7+0x1A] (logický operand E144). Pak následuje:

E0E6_1 = min(65535, floor(E0F0 × E144 / 4096)) — C0CA, Q12

E0E6_2 = BF46(E0E6_1, E13E) — unsigned základ + signed 16bit korekce, omezení 0..65535

E0E6_3 = min(65535, floor(E0E6_2 × E0EC / 2048)) — C160, Q11

Po této operaci kód přidává další podmíněné korekce včetně BEEC(E100,E10C) a následného koeficientu F69C. Faktor E144/4096 je jednotkový při E144=0x1000. Jeho **writer už je dohledaný**: 00B0CA nastaví R9=E12A, zápisy 00B1F8/00B220 pak míří přes [R9+0x1A] na E144. Platí to pro větev s tímto ukazatelem; sousední režim může používat jiný pracovní blok.

Při E253 >= ROM[10116]=157, tedy diagnosticky přibližně 69,75 °C, zapisuje 00B1EA–00B1F8:

`E144 = (u16(E142) >> 4) + (u16(E146) >> 4)`

Při nižší teplotě je první sčítanec upraven koeficientem k=u8(E15F): `h = 32768 + sign(E142−32768)*floor(abs(E142−32768)*k/256)`, poté `E144=(h>>4)+(u16(E146)>>4)`. Jde o přesný signed převod přes C01E a offset 0x8000; žádné zaokrouhlení na nejbližší hodnotu se nepřidává. Kombinace E142=E146=0x8000 dává E144=4096, ale tím není prokázána skutečná výchozí ani běžná hodnota obou zdrojů. Fyzikální význam E142/E146 a jejich úplná historie zápisů zůstávají otevřené.

**Oprava průchodu4.–5.11.:** je nutné rozlišit počáteční E0EC a jeho efektivní hodnotu u dělení2048. Setup00482C nastaví E0EC=4096, pokud FD36.6=0 a FD16.4=0. V cestě FD12.1=0 ale na454E–4552 následuje `MOV R12,E0EC; SHR R12,#1`. Teprve k polovině se přidávají E0F2, tlaková/výšková korekce a podmíněný další člen. Počáteční4096 tak bez přídavků vede na efektivní2048 a faktor **1**, nikoli2. Dřívější výklad dvojnásobku z tohoto setupu vynechal SHR a je opravený. Jiné počáteční větve používají E0FA nebo E10A. [Úplný nový přepočet a dvě korekční tabulky](fuel_factor_paths.md).

Ta větev z10C50 je další korekce: při FD16.10 se přes E002 načte u8 hodnota v, cílem rampy je E0FE=16*v. Při FD2E.1=0 vstupuje E0FE>>1 do efektivního násobitele; po dosažení cíle je příspěvek doG/2048 přesně v/256. Stock má všech16 uzlů23; TUN má vyšší uzly24..31 (hex18..1F), maximum31dvakrát. Původní horní údaj32/0x20 byl opraven přímým čtením BIN. [Steady-state procentní přepočet](10C50_steady_gain_reference.csv) neprokazuje nárůst výkonu ani sám nepojmenovává aktivující bit.

### Koeficient F69C

C0DE násobí E0E6 hodnotou F69C << 8. Podle instrukcí C166 (MULU, MDH/MDL) jde o Q7 škálu s **useknutím zbytku a saturací**, bez round-to-nearest:

E0E6_scaled = min(65535, floor(E0E6 × F69C / 128))

Jednotková škála je F69C=128. Ve třech porovnávaných obrazech je setup pattern na 0x005F7C–0x005F83: načtení ROM byte na logickém 0x009B a zápis do F69C. Při DPP0=4 odpovídá zdroj file offsetu 0x1009B, kde je raw byte 0x80. Zápis je podmíněný FD06.9/FD06.10, takže 0x80 není tvrzenou runtime konstantou. Model ověřil přesnou identitu pro všech 65 536 hodnot E0E6 při F69C=128.

### Od E0E6 k E0E8

Funkce 004442 uchová původní E0E6 v R8, upraví E0E6 a potom provede:

d = BFAA(E0E6_new, E0E6_saved)

c = C01E(d, k << 8), kde k je bajt načtený z logického data address 0x0194

E0E8 = BF46(E0E6_new, c)

BFAA vrací rozdíl dvou unsigned wordů omezený na signed rozsah −32768..32767; C01E vrací `sign(d)*floor(abs(d)*k/256)`; BF46 provede součet unsigned základu se signed korekcí omezený na 0..65535. Tato korekce znamená, že E0E8 nemusí být automaticky totožné s předchozí hodnotou E0E6.

Při normálním DPP0=4 odpovídá logický byte 0x0194 raw file offsetu 0x10194, kde je 0x00 ve všech třech obrazech. Pod tímto kontextem tedy k=0, c=0 a E0E8=E0E6. Neinjektovaný DPP kontext v Ghidře není sám o sobě důkaz neznámého kontextu firmware; explicitní startup a další obnovy DPP0=4 jsou v [dpp_context_audit.md](dpp_context_audit.md). Celoprogramový invariant ani živý stav zde netvrdíme.

Před výpočtem E0E8 se E0E6 porovnává s **obsahem ROM na logické adrese 0x0226**. Instrukce `00461E 42F42602` je `CMP R4,mem[0226]`, nikoli `CMP R4,#0226`; na `004624 F2F52602` se stejný word načte. Při normálním DPP0=4 jde o file offset 0x10226. U všech tří obrazů jsou tam bajty `20 01`, tedy **288 raw jednotek**. Při menší hodnotě se E0E6 nastaví na tuto mez. Dřívější pracovní údaj 550 byl záměnou adresy s hodnotou a je opravený. Spotřebitelské instrukce jsou ověřené v OK/AC; vlastní dump má v 0x4600–0x463F FF blok. Datový parametr je ve vlastním dumpu zachovaný.

Jde o spodní mez v interní raw doméně, nikoli o změřenou dobu v milisekundách. V obou sledovaných větvích se E0EA kopíruje z E0E6 (004776 a 0047BA); samostatný převod, korekci ani jiný fyzikální význam E0EA tento řetězec neprokazuje.

## Přesné helper rovnice

| Helper | Dekódované chování |
|---|---|
| C106(a,b) | min(65535, floor(a×b/256)) |
| C0CA(a,b) | min(65535, floor(a×b/4096)) |
| C160(a,b,d) | min(65535, floor(a×b/d)) |
| C0DE(a,b) | min(65535, floor(a×b/32768)); unsigned vstupy, žádný přídavek pro zaokrouhlení |
| C11A(a,b) | min(255, floor(256×a/b)), pro doložený kladný nenulový dělitel |
| BF46(a,b) | clamp(a+s16(b),0,65535), kde a je unsigned word |
| BFAA(a,b) | clamp(u16(a)−u16(b),−32768,32767) |
| C01E(d,k<<8) | sign(d)×floor(abs(d)×k/256), d je signed word, k unsigned byte |

C0DE vezme horní word produktu, posune jej doleva o jeden bit a přičte bit 15 dolního wordu. Tím sestaví přesně **floor(product/32768)**; onen bit je poslední bit podílu, nikoli zaokrouhlovací přídavek. Hodnoty s horním wordem >=0x8000 saturuje na 0xFFFF. Pro E0E6=1 a F69C=64 vyjde 0; dříve uvedený vzorec s +64 by chybně vracel 1. [Raw kotvy a lokální modely](limiter_unit_checks.json) zahrnují 10 100 Q15 dvojic, 458 752 signed případů a výše uvedených 65 536 kontrol jednoty.

## E0E8 a diagnostická fyzika

**Doplnění druhého průchodu4.11.:** vedle diagnostiky je už doložená i přímá časovačová cesta `E0E8 -> sat(E0E8+F746)=F742 -> T1+F742 -> CC3/CC0`. V otevřené nesaturované větvi se tedy raw krok E0E8 přenáší na jeden počet T1 bez dalšího škálování. [Přesný nový důkaz a napěťová tabulka11052](injection_timer_domain.md). Zdrojům a podmíněným inicializacím E142/E146 se věnuje [nová samostatná sonda](fuel_base_scale_source_probe.md).

Diagnostická cesta ukládá horní bajt E0E8 do pole doby vstřiku skupiny 000 a ve skupině 004 používá pomocník čtoucí E0E8. Manuálová reprezentace 1–3 pro dobu 1,02–3,06 ms dává přibližně 1,02 ms na krok horního bajtu, tedy asi 3,98 µs na raw krok celého E0E8. Zaokrouhlené údaje příručky jsou konzistentní s nominálním krokem 4 µs a T1/64 při 16 MHz; skutečný takt ani délka výstupního pulzu změřené nejsou.

Nový referenční audit už dokládá přesnou identitu E0EE→E0E8 v počtechT1 při explicitně neutrálních koeficientech, včetně půlení počátečního4096. Platí pro všech256 aktuálních buněk11EAC; minimum288 u nich nezasáhne. [Podmínky a CSV reference](fuel_factor_paths.md). To umožňuje referenční zobrazení raw hodnot jako počtůT1, zatímco sekundy zůstávají podmíněné taktem. Dynamické Q škály, offsety, saturace a napěťový přídavek se při konkrétním běhu nadále uplatňují; raw buňka tedy není garantovanou finální dobou pulzu.

## Stupně jistoty a otevřené hodnoty

- Potvrzeno kódem: E0EE je výsledek lookupu 11EAC; E0F0 používá Q7 faktor E291; E0E6 používá Q12 faktor E144 a Q11 faktor E0EC; E0E8 vzniká z E0E6 a korekčního termu; E0EA se v uvedených větvích kopíruje z E0E6.
- Unity hodnoty podle rovnic: E291=128, E144=4096, E0EC=2048, F69C=128. To jsou matematické hodnoty pro faktor 1, nikoli obecně potvrzené runtime defaulty.
- Pozorovaný guarded value: F69C dostává byte 0x80 z ROM 0x009B při své inicializační větvi; při DPP0=4 raw byte 0x1009B=0x80.
- Pozorovaný branch start: E0EC=4096 v konkrétní větvi00482C; v cestěFD12.1=0 se před přídavky půlí, tedy bez dalších členů vznikne efektivní2048 a jednotkový faktor.
- Nově dohledané: writer E144 na 00B1F8/00B220, sčítání dvou word koeficientů a teplotní volba prvního členu. Úplná historie zdrojů E142/E146 a jejich runtime defaulty zůstávají otevřené.
- Neznámé: aktuální E291/E144/E0EC/F69C při běhu, případné jiné DPP režimy; fyzikální jednotka raw 11EAC a změřená časová jednotka E0E6.
- Explicitní clamp: E0E6 má v dané větvi spodní mez u16(ROM[0x10226])=288, při normálním DPP0=4. Logické 0x0226 je adresa, ne immediate hodnota. E0EA je kopie E0E6, nikoli samostatně potvrzená korekční/minimální doba.

## Vstupy

| Vstup | SHA-256 |
|---|---|
| OK4326, skutečný vstup consumer_v2 a nové sondy | c852f0d413a6c8b5bdb2dda33b7c1fd7010ce78a486fbec67e8ca70bec179fa7 |
| AC4329, společný referenční program | 5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056 |
| MPI_Simos_2P.pdf | 70cae5bf68e51c2562995861311d7e7ddae35437515c453ed502388a6464c7ca |

Hlavní podklady: [consumer_v2/selected_listing.tsv](../RE_2026-10-23/offline_next/ghidra_consumers_v2/selected_listing.tsv), [původní scalar audit](../RE_2026-10-23/offline_next/scalar_helper_checks.json), [nové instrukční kotvy](unit_limiter_probe/targeted_listing.tsv), [nové raw/model kontroly](limiter_unit_checks.json) a [diagnostický řetězec](../RE_2026-11-03/diagnostic_value_chain.md). Dekompilovaný soubor UNVERIFIED není autoritou pro rovnice. Vlastní čtení má v oblasti 0x30C0–0x4F3F dříve popsané FF bloky; celý výpočet se proto opírá o úplné reference, nikoli o tvrzení, že vlastní dump zachovává všechny instrukce této funkce.
