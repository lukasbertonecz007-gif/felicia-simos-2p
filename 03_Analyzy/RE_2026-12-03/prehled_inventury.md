# Inventura kalibračních map Felicia Simos 2P

[Virtuální 4326 a kontrola 111BA](../RE_2026-12-16/virtualni_ecu/rozbor.md) doplňuje simulaci aktivace a relativní časování. 172/184 adres má doloženou softwarovou funkci. Absolutní reference 136M je otevřená.

[Rešerše 17 příruček a ověření proti čtyřem ROM](../RE_2026-12-16/prirucky_a_rychlost.md) doplňuje pravděpodobně nevyužitou rychlost jízdy, nulový násobitel spotřeby v 013.4, interpretaci 019.2 a opravu kontroly zavřené klapky na CB68. Stav po kontrole je 172/184.

16. 12. 2026. [Ověření diagnostiky 409.1 CZ](../RE_2026-12-16/VAG_4091_Simos.md) přidalo převod 018.4 a vazbu 019.2 na FD18.6. Sériovou aktivaci alternativní sady ani mechanickou referenci HÚ z nich nelze určit. Stav inventáře zůstává 172/184.

[Druhý průchod 12 otevřenými adresami](../RE_2026-12-15/dalsi_overeni_12.md) · [Ověření obrázku WinOLS a příspěvků ECU Connections](../RE_2026-12-15/overeni_fora_a_winols.md) · [Srovnání časovačů po 256 vstupech](../RE_2026-12-15/10D31_casovac.csv)

15. 12. 2026. **Z 184 identifikovaných tabulkových adres je 172 plně ověřených v popsaných softwarových větvích. U zbývajících 12 je doložený tvar a alespoň část funkce nebo první spotřebitel.** Jmenovatel se týká prohledaného rozsahu a konkrétních lookup pomocníků. Kód může číst další tabulky přes vypočtený ukazatel, vlastní indexování nebo jinou rutinu. [Inventář CSV](inventar_kalibraci.csv) · [Inventář JSON s bajty, osami a instrukcemi](inventar_kalibraci.json) · [220 přímých volání lookupů a samostatná volání přípravy os](volani_lookup.csv)

[Prosincová kontrola zbývajících adres](../RE_2026-12-15/audit_zbyvajicich_adres.md) doložila u `125A6` dvě shodné volby větve pro 11 variant a převod pro všech 256 vstupů. Při běžné inicializaci z dostupných výpisů vychází vypnutá. [Naučená tabulka 16×4 v EEPROM](../RE_2026-12-15/volba_125A6_a_adaptace.md) patří k osám `10948/10959` a je vedená samostatně. Zkouška čtení všech pevných tabulek doložila dosažitelnost 5 614 z 5 620 vymezených bajtů podle indexů. Prvních šest bajtů `10E45` čtecí rutina vždy přeskočí.

[Souhrn výpočtu vstřiku ve 5WP4326 při ustálené plné zátěži](../RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md) sleduje `11EAC` a `10C50` přes teplotní korekce a adaptace až k CC0/CC3. Obsahuje modelový bod 4000 ot/min a 92 kPa a uvádí mezery vlastního obrazu. [Navazující kontrola mezí indexů](../RE_2026-12-04/audit_neprirazenych_cteni_4326.md) ponechává `10D2D`, `10D79` a `11DC8` nepřiřazené.

U `10D24` a `10D29` jsou doloženy osy, buňky a ukládání výsledku do F690/E2CE. Funkční čtenář těchto bytů zůstává otevřený. `10D31` doloženě odměřuje čas do blokace opětovného založení F6E8. Další účinek FD30.0 se nepodařilo doložit. Přezkum devíti podmíněných adres a pěti nepřiřazených úseků neukázal další aktivní tabulku. [Cesty, překryvy a zbývající podklady](../RE_2026-12-04/audit_zbyvajici_cteni.md)

Audit uzavřel napěťový odpočet připravenosti lambdy `10DE1`, časový cyklus odvětrání `11E3C` a větev monitoru `11A10` včetně použití příznaku v regulaci. U `11E3C` našel nepřímý čtenář čítače F6FE v časovačové bance. [Kadence, podmínky, osy a spotřebitelé](../RE_2026-12-04/audit_lambda_odvetrani_casovani.md)

Audit požadavku klapky uzavřel `115B8` včetně potvrzení a zrušení náhrady polohy a šest souvisejících tabulek `10D35`, `10D65`, `10E70`, `115A8`, `11914` a `11E5C`. Zbývají tři otevření kandidáti pro statické doložení mimo tuto skupinu, devět mimo doloženou sériovou cestu a čtyři s chybějícím průkazným podkladem. [Náhrada snímače, cílový úhel a PWM](../RE_2026-12-04/audit_rizeni_klapky.md)

Dohledání obou provozních zápisů FD54.14 uzavřelo `11538` jako časový práh pro opakovaný přechod CC4/CC5. Ze zbývajících 23 je 10 kandidátů pro statické doložení, 9 leží mimo doloženou sériovou cestu a u 4 chybí konkrétní důkaz. [Spoušť, osy a compare](../RE_2026-12-04/audit_casovani_11538.md)

Audit zbývajících kalibrací uzavřel základní fázové povely `10FBE` a `10FB6` pro roztáčení a volnoběh v programové doméně E2C4. Ze zbývajících 24 je 10 kandidátů pro statické doložení, 9 leží mimo doloženou sériovou cestu a u 5 chybí konkrétní důkaz. [Rozdělení a důkazy](../RE_2026-12-04/audit_zbyvajici_kalibrace.md)

Audit regulace klepání za ustáleného zatížení uzavřel 19 tabulek měřicího okna CC12, konfigurace HIP9010, digitálních prahů, odečtu a uvolnění fázové korekce. Oddělil dočasný fázový stav slotu a pomalou změnu uložené buňky podle zatížení. [Okno, práh a korekce klepání](../RE_2026-12-04/audit_klepani_ustalene_zatizeni.md)

Audit krátkodobé reakce klapky uzavřel 13 tabulek pro detekci menšího a rychlého otevření, přechodný zážeh, návrat povelu a bezprostřední změnu filtru klepání. Zážeh je doložený v interních krocích. [Detekce pohybu, časovač a fázový povel](../RE_2026-12-04/audit_kratkodoba_reakce_klapky.md)

Audit volnoběhu při změně zatížení doložil samostatné vstupy A/C, časovaný příspěvek kompresoru, přechod požadavku klapky a dočasnou mez povelu zážehu. Nově ověřil 16 tabulek. Z elektrické větve zůstává dříve nalezené napěťové minimum `11E18` v těchto obrazech blokované nulovým teplotním prahem. [Volnoběh, klimatizace a elektrické zatížení](../RE_2026-12-04/audit_volnobeh_zatez.md)

Audit částečného zatížení doložil původ E258 od AN5 až k osám dávky a zážehu. Nově ověřil matici náhradního tlaku `10F68`, osm tabulek povelu a palivové korekce odvětrání `10C43`, `10E8C`, `1130A`, `11342`, `11E4C`, `123D8`, `123E8`, `123F8` a podmíněnou korekci zážehu `10CA0`/`113C6`. Převod zážehu vůči HÚ zůstává otevřený. [Tlak, odvětrání a korekce zážehu](../RE_2026-12-04/audit_castecne_zatizeni.md)

Rozbor decelerace uzavřel třináct tabulek `10D59`, `10E45`, `10F14`, `10F38`, `110F6`, `110FE`, `11444`, `11568`, `1156C`, `11570`, `11ADC`, `11B12` a `11E6C`. Doložil rozdíl mezi zobrazovanou decelerací, skutečným vypnutím plánování vstřiku a návratem dávky podle klapky a otáček. [Odpojení paliva a návrat](../RE_2026-12-04/audit_odpojeni_a_navrat_vstriku.md)

Audit startu a zahřívání uzavřel deset softwarových funkcí `10E2D`, `1100E`, `1101E`, `11026`, `1141A`, `11A34`, `11B1A`, `12560`, `12570` a `125A0`. Oddělil první dávku F73E od výpočtu po roztočení a od teplotního cíle volnoběhu. [Start, zahřívání a volnoběh](../RE_2026-12-04/audit_start_a_zahrivani.md)

Audit zážehu porovnal volbu `111BA` a alternativ přes stavové korekce až k plánování výstupů CC4/CC5. Uzavřel šest přesných softwarových funkcí `10FCE`, `1137A`, `113BA`, `11A40`, `11A64` a `11A88`. Převod hlavní mapy na mechanickou referenci HÚ zůstává otevřený. [Od mapy k výstupním přechodům](../RE_2026-12-04/audit_zazeh_od_mapy_k_compare.md)

Navazující průchod dovysvětlil zvláštní mazání plného zatížení s ponechaným F726, doběh přídavku a podmíněný návrat lambdy. Uzavřel přesný vliv třinácti tabulek `10CF0`, `10CF8`, `10D00`, `10D6B`, `10E4C`, `11072`, `110B2`, `112C2`, `11AF2`, `1214C`, `12468`, `12498` a `12580` na vstřikovací výpočet a časovače. [Návrat a limity dávky](../RE_2026-12-04/audit_navrat_plneho_zatizeni_a_davka.md)

Předchozí průchod doložil `FD16.10` jako plné zatížení přes diagnostickou skupinu 007 a pozastavení živého kroku lambda regulace při plném zatížení. Uzavřel osm tabulek `10D87`, `10DA0`, `117F0`, `11830`, `11870`, `118B0`, `11908` a `1190E`. [Audit plného zatížení a lambdy](../RE_2026-12-04/audit_plne_zatizeni_lambda.md)

Po první inventuře přibylo pět plně doložených funkcí. **125AA, 125BA a 125CA** mají přesně popsaný výběr při návratu vstřiku a výpočet náběhu a doběhu E10C. U **125DA** je přesná matematika stejná, ale výběr potřebuje FD1A.2. Přímý zapisovač je při sériové konstantě 0x80 mimo dosažitelný rozsah testu. **11448 a 112BA** lze uzavřít po prokázání společné tlakové škály E25A/E258 a přesného Q8 příspěvku. [Audit přechodové dávky a tlakové reference](audit_e10c_tlak.md)

Další průchod doložil funkce **10FAE, 1104A, 114D4, 11182 a 11192**. U 121D8 zpřesnil osu klapky a navazující rozdíl E102. Kontrola nepřímých adres u pěti nenulových úseků nepotvrdila další odlišnou tabulku a kontrola vícebitových zápisů nepřinesla jiný ověřený setter pro výběr 125DA. [Audit 4. 12.](../RE_2026-12-04/audit_kalibraci.md)

Také **10C33, 10E7C a 11AD0** mají nyní uzavřený softwarový teplotní převod v uvedených větvích. U prvních dvou jsou doložené hranice kontroly vzorku, třetí určuje tempo růstu náhradního teplotního bytu. [Validace teplotních vzorků](../RE_2026-12-04/teplotni_prevod.md)

## Společná kritéria

| Oblast | Co je potřeba doložit |
|---|---|
| Adresa a identita | Bajty ve správném obrazu. Logický operand, kontext DPP0 a odpovídající offset v souboru. |
| Rozměr a formát | Každá osa, pořadí os a buněk, šířka a znaménko. Výběr diskrétního binu nebo interpolace. |
| Vstupy | Producent signálu, jednotka a převod osy. Interní čítač lze popsat v krocích, pokud je doložený okamžik jeho aktualizace. |
| Výstup | Doložený spotřebitel a převod z uloženého čísla na programovanou nebo fyzikální jednotku, včetně biasu a saturace. |
| Výběr a korekce | Výběr sériové či stavové větve. Co může výsledek později přepsat, vynulovat nebo omezit. Případná chybějící část vlastního čtení se označí jako důkaz z reference. |

**Plně ověřeno** platí pro přesně uvedený výstup a provozní předpoklady ve firmwaru. Proto lze uzavřít například přírůstek v T1 nebo výstup regulátoru v procentech jeho rozsahu. U **částečně podložené** položky chybí nejméně jeden z požadovaných prvků. **Kandidát k prověření** má přímé vodítko k adrese, ale zatím nemá jeden spolehlivě přiřazený tvar a osy. **Z dumpu neověřitelné** označuje konkrétní požadovaný údaj, například mechanickou nulu HÚ, která v popsaném datovém toku chybí. Tato překážka neruší ověřené části dané mapy.

## Co se podařilo navíc

- **11302 a 11590** jsou otáčkový a teplotní člen vedlejšího výpočtu vstřiku. Kód dokládá oba výběry i jejich přesný celočíselný příspěvek do E0E6. Dále je doložen teplotní základ `11E9C` a jeho větev. [Výpočet vstřikovacích větví](audit_vetve_vstriku.md)
- **120AC** je matice 10 × 8 u16 přes teplotní stav a interní čítač. Spolu s **11AE8** se účastní výpočtu E0F2. [Nové kandidáty](audit_nove_kandidaty.md) · [Bajty a instrukce 120AC](lookup_candidate_120AC.json)
- **125AA, 125BA, 125CA a 125DA** jsou čtyři diskrétní teplotní křivky na konci oblasti CRC. Jejich hodnoty vstupují do E10C nebo pomocného E10E podle stavových bitů. E10C se přes podepsaný součet s E100 na 45F0–4606 přičítá do E0E6. Podmínky použití a místní jednotka jsou blíž k úplnému popisu, úplný provozní význam všech větví ještě chybí. [Palivový audit](audit_palivo.md)
- **11598** je matice cíle E080 a odlišný objekt od 115A8. Dalších osm matic a dvě křivky v regulaci klepání používají sdílené indexy, takže v přísném hledání s novou přípravou osy před každým voláním chyběly. [Sdílené osy](audit_osy_sdilene.md)
- **111BA** je doložena až k relativnímu časování CC4/CC5 a jsou známé výstupy konektoru zapalovací lišty. Statické rozdíly časových značek nemohou dodat mechanický úhel mezi snímanou hranou a HÚ. Stupně před HÚ se proto do převodu nevkládají. [Audit zážehu](audit_zazeh.md) · [Reference HÚ a schéma](absolutni_predstih.md)

## Rozsah a reprodukce

Inventura spojuje původních 67 katalogových objektů s přímými voláními čtrnácti pomocníků v referenčním OK4326. Porovnává instrukce z lineárního výpisu s raw ROM a tam, kde existuje dekódované volání, s Ghidrou. Přímý operand R12 musí ležet v posuzovaném kalibračním rozsahu `10C28–125E9`. Počty kandidátů se slučují podle začátku v souboru. Stejná data se tudíž nepočítají znovu za každý callsite. U položek s vymezeným tvarem se čtou buňky i osy ze čtyř obrazů včetně archivního 5WP4352. U neurčeného tvaru jsou prvních nejvýše osm bajtů jen kontrolou adresy, protože přesná délka ještě chybí.

U všech 184 adres má současný inventář vymezený tvar a osy. Rozměry odpovídají počtu uzlů a žádné dva datové rozsahy se nepřekrývají. U 170 tabulek se hodnoty buněk shodují ve všech čtyřech obrazech. U zbývajících 14 se alespoň jedna tabulková buňka liší. Samostatně zůstává evidována změna osy 10B7C u 12498.

Navazující průchod uzavřel devět lookupů včetně 121D8 v řetězci E102/E100 a pět lookupů palivové historie E0F2. Jednotky a podmínky výpočtu jsou určené po jednotlivých krocích včetně saturace. Úplná větev v místech mezer FF vlastního obrazu je doložená v úplných referencích. [Výpočet, raw model a výsledky](../RE_2026-12-04/audit_121d8_a_historie.md)

V intervalu 10C28–125E9 pokrývají doložené tabulky a osy 5620 bajtů. Z 974 nepřiřazených bajtů je 62 v pěti nenulových úsecích `10C48–10C4F`, `10D2D–10D30`, `10D79–10D86`, `10F5C–10F67` a `11DC8–11DDF`. Jejich hodnoty jsou ve čtyřech obrazech totožné. U všech 416 zaznamenaných přímých volání, z toho 220 čtení hodnot a 196 příprav os, se našla kandidátní adresa z okolních instrukcí. Další doložený nepřímý čtenář v tomto průchodu nepřibyl. Pět úseků zůstává mimo počet map, dokud nebude doložená jejich role a hranice. [Výpis nepřiřazených rozsahů](nepokryte_useky_kalibrace.csv) · [Skript kontroly pokrytí](../../04_Skripty/audit_calibration_coverage_2026_12_03.py)

Průběžný audit předává prvního spotřebitele i u provizorních kandidátů. Lineární výpis může zobrazit nesprávný název bitového operandu nebo nedosažitelnou instrukci. Postup proto brání tomu, aby samotný lineární nález přešel do kategorie plně ověřeno. Vlastní dump má známé FF mezery, přesto umožňuje přímo kontrolovat všechna vymezená data v oblasti kalibrace. [Reprodukční skript](../../04_Skripty/inventory_calibration_2026_12_03.py) · [Ručně posouzené položky](inventar_posouzeni.json) · [Audit klapky a volnoběhu](audit_klapka_volnobeh.md) · [Infineon ISA](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)
