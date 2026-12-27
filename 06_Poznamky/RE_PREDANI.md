# Škoda Felicia Simos 2P, stav rozboru

[27. 12. 2026 · Simos 2P Map Editor 1.1](../10_Simos2P_Map_Editor/README.md) · [12 otevřených adres](../docs/otevrene-adresy.md). Rozlišení chybějící mechanické reference, následného účinku, aktivace a alternativní konfigurace. Stav 172/184 pro 4326 beze změny. Uživatelská reference jen pro čtení se připojuje z počítače. Distribuce obsahuje stejných pět obrazů jako 1.0, jejich kontrolní otisky ověřuje sestavení. Testy používají pro místní profil pouze vestavěný obraz.

[23. 12. 2026 · Simos 2P Map Editor 1.0](../10_Simos2P_Map_Editor/README.md). Offline Windows EXE, pět referencí, 184 tabulek včetně 12 částečně podložených. Edituje pouze hodnoty a ukládá kopii s CRC a historií. Překryv jízdy 7016 načítá z projektu nebo přes ZIP/CSV. Prošlo 920 zkoušek jednotlivých tabulek, rekonstrukce V5 po bajtech, návrat historie na sérii, 4 795 bodů a nezávislé načtení pěti XML definic XDF. Import v samotném TunerPro nepotvrzen. Soukromé obrazy jsou v lokálním EXE, jízda zůstává samostatně. Bez programování hardwaru.

[23. 12. 2026 · MAP95 V5 pro starší 5WP4326 / 7014](../07_Testy_programatoru/5WP4326_V5_MAP95/OVERENI.md) · [Kontrola identity souboru a graf](../07_Testy_programatoru/5WP4326_V5_MAP95/Kontrola.html). Jediný testovací obraz ze stejné sériové reference jako V3. V 11EAC je devět hodnot z 50.TUN, 10C50, zapalování, klepání a limity jsou sériové. Místní přehrání série 7016 pod `09_Diagnostika_C3/Zaznamy/V5_MAP95` porovnává výběr buněk. Neprokazuje kompatibilitu náhradní jednotky, AFR, účinek filtru ani výkon. Starší kus dosud neidentifikován, bez programování. Předchozí V4 zůstává samostatný virtuální pokus.

[22. 12. 2026 · Simulace regulace klepání, série 7016, V3 a 50.TUN](../04_Skripty/simulace_klepani_7016.py). V místní složce `09_Diagnostika_C3/Zaznamy/Klepani_7016_V3_50TUN` jsou `Porovnani.html`, `Rozbor.md`, tři CSV a `Overeni.json`. Kontrola pomocí `--check --brute` s NumPy. Výpočet podle odečtu omezuje poslední krok při společném výchozím stavu. Samostatný vložený impulz ukazuje citlivost a návrat. Obě úlohy používají relativní změnu povelu, pro sérii referenci 4329/7016. Skutečný signál klepání, jiné jízdy a mechanická nula zůstávají nedoložené. Inventura beze změny.

[22. 12. 2026 · Úplný účet pozorovaných rozdílů 50.TUN proti OK4326, AC4329 a V3](../03_Analyzy/RE_2026-12-22/50TUN_souhrn.md). Použít kopii z _7z. 76 buněk sedmi tabulek a tři prahy se liší od obou sérií. U 10153 přehráno 1 024 převodů ADC na obraz a 256 stavů počáteční vody. V TUN se známým převodem neprojde brána po roztočení. Původ změn bez přesné předlohy 4352/7014 nelze určit.

[22. 12. 2026 · Přepočet 111BA při 0° a 6°](../04_Skripty/porovnat_predstih_7016.py). Při konstantní šířce souvislého úseku 48° zvedne hypotéza δ = 6° před HÚ úhel modelu D i interval odvozený z 018.4 o stejných 6°. Mezi nimi se jízda nerozhodne. Nenastavovat tuto hodnotu jako ověřenou mechanickou nulu. Lokální výsledek v `09_Diagnostika_C3/Zaznamy/Predstih_7016_0_6/Porovnani.html` a `Rozbor.md`, mimo Git. Inventura 172/184.

[22. 12. 2026 · Perspektiva 070 a kontrola na 8622, 8633–8636](../03_Analyzy/RE_2026-12-22/JRD_perspektiva.md). Pro stopu na 070 vychází geometricky blíž 6° než 0° za předpokladu správného dílku a značky. Na 071 o 35 s později není doložen stejný úhel kliky ani elektrický přechod. Pro G28 a absolutní zážeh se offset nemění. Místní porovnání v albu JRD pod názvem perspektiva_070.html.

[22. 12. 2026 · Odečet stupnice 070 a hrany v otvoru 071](../03_Analyzy/RE_2026-12-22/JRD_odecet_070_071.md). Pravděpodobná nula je na pravém kraji řady žeber. Tmavá stopa na řemenici je v obraze o 67 px vlevo. Na 071 je hrana asi 8 px vlevo od středu průmětu otvoru. Neočekávat přímý převod těchto vzdáleností na stupně. Chybí důkaz současné HÚ a záznam přechodu G28.

[22. 12. 2026 · Kontrola všech 136 fotek alba JRD](../03_Analyzy/RE_2026-12-22/JRD_album_136.md). Vyřešen dřívější problém s dostupností. Fotky 69 a 71 ukazují rozhraní v otvoru, 70 stupnici řemenice. Mezi 70 a 71 je v EXIF 35 sekund. Souběh s přesnou HÚ ani přepnutí G28 nejsou doložené. Šablona nezjištěna s jistotou. Místní galerie v `02_Stazene_podklady/JRD_Rapid_136_MPI_2008/index.html` mimo Git.

[22. 12. 2026 · Robert 106, JRD McLAREN a podklady k poloze G28](../03_Analyzy/RE_2026-12-22/robert106_jrd_g28.md). Číslo 5° se týká přestavby, obrázek s 24,5° odpovídá VW SSP 203 pro AHT a kóty v mm jinému provedení BMM. Index alba Rapid 136 MPI má 136 položek bez popisu, přítomnost výkresu neověřena. V 480 testech 11EAC se potvrdil přímý i alternativní tlakový vstup. Mechanický úhel stále otevřený.

[22. 12. 2026 · Darklord, Simos 2P a tři tabulky 16 × 16](../03_Analyzy/RE_2026-12-22/darklord_simos.md). TechWeb uvádí zkušenost s úpravou map, neprokazuje konkrétní kalibraci 7016. Na 111BA, 11EAC i 121D8 vyšly všechny čtyři testované body od 5 856 ot/min na posledním řádku pro všech 256 vstupů druhé osy. Zmínka o 5° na Škoda‑Virt pochází od jiného autora a nemá doloženou referenci HÚ.

[22. 12. 2026 · Fórum, orientace setrvačníku a návrat k volnoběhu](../03_Analyzy/RE_2026-12-22/forum_136M.md). Klubový popis orientace zubu odpovídá příručce. Úhel hrany tím určený není. Opraven izolovaný test F76E na skutečnou první pozici F873 pro R6/CC5, 1 024 číselných řádků beze změny. Porovnáno 200 případů dílčích větví klapky a zážehu. 018.3 čte stejnou pozici jako 015.3, další tři korekce dávají 015.4 a 016.3/4. Stav 172/184.

[22. 12. 2026 · Feliciaklub, identita 7016 a skupina 098](../03_Analyzy/RE_2026-12-22/feliciaklub_rozcestnik.md). Pro vůz hlásící 7016 je nejbližší místní reference 4329/7016. Označení AC vyjadřuje původ výpisu. Z verze nelze určit výbavu ani obsah celé paměti. 007.4 a 098.3 mají různé zdroje, i když obě pole zobrazí 0100. V místním převodu 409.1 CZ se u 098.1 nezobrazí přesně 4,29 V. Skutečné přizpůsobení se neprovádělo.

[22. 12. 2026 · Kontrola výkladu dvanácti adres a oprava 169F0](../03_Analyzy/RE_2026-12-22/kontrola_vykladu_12.md). JNB na 169F0 vybírá při nenulových E002 a E251 výpočet 10E45 pro FD18.15=0, při jedničce nulu rovnou. Obě větve končí E3F7=0. Potvrzeno dvojí převrácení povelu pro CC5 a rozdíly 125DA proti sesterským tabulkám podle teploty. 172/184 beze změny. Fyzická nula G28 chybí.

[22. 12. 2026 · Meze adaptací 7014 a 7016, V3 a 50.TUN](../03_Analyzy/RE_2026-12-22/adaptace_7014_7016.md) · [184 tabulek](../03_Analyzy/RE_2026-12-22/tabulky_184.csv) · [Reprodukce](../04_Skripty/overit_adaptace_7016.py). U porovnávané 4329/7016 mají E0AC/E0AE/E0B0 dolní mez o 768 kroků níž, horní se nemění. Jiný je i odpočet a prahy předání E0AA. Meze E13A/E142 jsou shodné. Pole 011.2 je po převodu nulové u všech 189 povolených stavů E13A. Šesté pole zvláštní skupiny 000 může dát velikost po dvou krocích bez znaménka. Ověřit pouze z případné skutečné odpovědi. Inventář 4326 zůstává 172/184, absolutní úhel k HÚ otevřený. Identifikační text sám nedokazuje shodu s celým obrazem. Soukromé výsledky jsou oddělené lokálně v `09_Diagnostika_C3/Zaznamy/Adaptace_20261222/Rozbor.md`, mimo Git.

[20. 12. 2026 · Automatické měření v programu FeliciaDiag-Sber.exe](../09_Diagnostika_C3/SBER.md). Používá stávající firmware C3 bez nového nahrávání. Při převzetí ZIPu na hlavním počítači začni kontrolou přes [check_trip.py](../09_Diagnostika_C3/pc/check_trip.py). Odděl ukázku DEMO od dat AUTO, zkontroluj výsledek, časy, identitu jednotky, závady a skutečné pokrytí skupin. Výsledky auta se na GitHub neposílají.

[20. 12. 2026 · Felicia Log C3 1.0 nahrán na ESP32-C3](../09_Diagnostika_C3/OVERENI.md). COM10, úplná záloha, shodné zpětné čtení aplikace, tři potvrzení READY po restartu. Auto dosud nezkoušeno. Příště ověřit aktuální port a začít pouze identifikací motorové ECU. [Postup měření](Prvni_zaznam_K_line_4326.md)

[19. 12. 2026 · Felicia Log C3](../09_Diagnostika_C3/README.md) · [Testy](../09_Diagnostika_C3/OVERENI.md) · [První měření](Prvni_zaznam_K_line_4326.md). Lokální měřicí verze pro stávající převodník TX 4 a RX 5, USB CDC 115200 a KW1281 9600. Zpracovává 02 + F4 a standardní E7, ukládá původní data i CSV. Ověřen překlad, simulace a přehrání 280 vzorků. Nebyl otevřen COM ani zapsána deska. Při dalším kroku nejdřív ověřit konkrétní převodník a uchovat původní firmware před případným nahráním. Identifikace musí předcházet sběru dat.

[19. 12. 2026 · Další kontrola V4](../03_Analyzy/RE_2026-12-19/virtualni_V4/V4.md#dodatečná-kontrola-pro-rozhodnutí-o-v4). Při 2 600 a 5 000 ot/min a 80–104 kPa se ve všech 98 simulacích shodl povel zážehu i vstřiku V3 a V4. Ve všech 41 změněných bodech z předchozího průchodu zůstal posun zážehu i pod prahem plné zátěže. Závěr platí pro model a jeho podmínky, bez měření výkonu. V4 zůstává virtuální.

[19. 12. 2026 · Virtuální V4 proti sérii a V3](../03_Analyzy/RE_2026-12-19/virtualni_V4/V4.md) · [Interaktivní porovnání](../docs/v4-4326.html). Zkouška 111BA a přechodové korekce 1191C pouze v simulátoru. Při 4 000 ot/min a 92 kPa model CC5 posunul konec pulzu o 0,288° dříve, palivo shodné s V3. Základní změna působí i těsně pod plnou zátěží. Ověřeno 170 bodů, 7 kontrol a 688 kroků v 11 průbězích. Žádný BIN V4, měření momentu ani potvrzení absolutního předstihu.

[19. 12. 2026 · Autor opravy rusEFI, motor a kontrola HÚ](../03_Analyzy/RE_2026-12-19/G28_rusEFI_motor_a_HU.md). Přes dva odkazy z fóra jsou k opravě 7023 přiřazeny starší logy a uživatelsky zvolený soubor 1709. XML uvádí 136B, název Felicia 1.3 MPI a posun 30° se starší konfigurací. Kód bloku a setrvačník z listopadové zkoušky, konečný posun i metoda určení mechanické HÚ zůstávají neověřené. Žádné potvrzení 0° pro 136M.

[19. 12. 2026 · Která hrana G28 odpovídá HÚ](../03_Analyzy/RE_2026-12-19/G28_5V_HU.md). Opravený dekodér rusEFI č. 7023 při nulovém dodatečném posunu dává pro jednoduchý výřez vzestup v HÚ a pro dělený dva vzestupy 3° před a 3° po HÚ. Z průběhů MaxxECU a studie 2008 lze odhadnout rozestup těchto dvou vzestupů na 6,3° a 6,8°. Absolutní nula konkrétní 136M tím není potvrzená. Všechny tři vzory přijímá simulace CC15, 576 zkoušek. Stav 172/184.

[19. 12. 2026 · G28, první hrana a relé čerpadla J17](../03_Analyzy/RE_2026-12-19/G28_J17.md). Lukáš potvrdil, že klíček zůstal zapnutý a při ručním otáčení opakovaně slyšel čerpadlo při přechodu na 5 V. Ve stavu čekání mohou obě hrany G28 vyvolat povel P4.2 před synchronizací. Čekací limity T6 dávají v přepočtu na půlotáčku poměr 48° ku 132°. Není doložené rozpoznání zubu po zapnutí bez pohybu ani poloha vůči HÚ. Stav 172/184.

[19. 12. 2026 · Výrobce G28, BRISK S33 a rozpoznání zubu při zapnutí](../03_Analyzy/RE_2026-12-19/G28_vyrobce_S33.md). BRISK od roku 1996 dodával snímače otáček do prvovýroby Škody. Provedení S33 odpovídá fotkám dílu 047 907 319 A. Přímé přiřazení a typ čipu chybí. S33 je dynamický diferenciální snímač od 60 ot/min bez uvedené funkce TPO. Zpoždění +3° a +2° jsou maxima vůči hranám zubu. Statická napětí nepoužívat jako důkaz polohy při zapnutí. Inventář 172/184.

[19. 12. 2026 · G28 po zastavení a po novém zapnutí](../03_Analyzy/RE_2026-12-19/G28_v_klidu.md). Rozpoznání zubu bez pohybu po zapnutí není pro konkrétní 047 907 319 A doložené. V modelu se synchronizuje i čidlo s pevnou počáteční úrovní. Obsluha CC15 vyhodnocuje rozestupy hran, maska 4700h na 17322 a 1735E vylučuje P2.15. Samotné statické odečty nezakládají mechanickou referenci HÚ.

[18. 12. 2026 · Všechny přípustné polohy G28 podle dvou statických odečtů](../03_Analyzy/RE_2026-12-18/G28_intervaly.md). Ani při přesné výchozí nule odečty neupřednostňují 0°. Při běžné modelované polaritě vyhovují například konce 1°, 10° i 20° po HÚ. Není prokázána správná statická indikace konkrétního G28 po obnovení napájení. Výkresy převodovky chybějící kótu nedoplňují.

[18. 12. 2026 · Je koncová hrana G28 v HÚ?](../03_Analyzy/RE_2026-12-18/G28_start_overeni_HU.md) Údaj 6° před HÚ by při správné výchozí značce předpovídal stejnou logickou úroveň při obou odečtech. Rozdílná napětí této kombinaci odporují. Shoda s HÚ zůstává možná, pro 136M není prokázaná. Údaj o startovacím předstihu 136M se nepodařilo doložit.

[18. 12. 2026 · Startovací větev G28 a výstupy CC4/CC5](../03_Analyzy/RE_2026-12-18/G28_start.md). Při 16 500 ≤ D < 62 500 v ustálené pomalé větvi se prozatímní termín 65 000 T1 při konci výřezu nahradí nulovým posunem od zachycené hrany. Pro 4 000 ot/min, 92 kPa, povel 173 a P = 500 končí modelový pulz CC5 o 196 T1 před koncovou hranou. Nezaměnit nulu posunu s mechanickou HÚ.

[18. 12. 2026 · G28 a tlak ve válci 136M / AMH](../03_Analyzy/RE_2026-12-18/G28_tlak_136M.md). Veřejně dostupný záznam Px pro Felicii 1.3 z roku 1999 je z karburátorové verze. Studie Simos 2P měří tlak v sání. Ve filtru ROTKEE chybí Felicia i oba hledané kódy motoru. Společný záznam s doloženou HÚ se nenašel, stav 172/184.

[Kontrola obr. 127 a 128 na tištěné straně 58](../03_Analyzy/RE_2026-12-17/G28_dvojice.md#kontrola-polského-oscilogramu-obr-127-a-128). Veřejný náhled ukazuje signál Felicie 1.3 MPI při 800 ot/min a schéma snímače s kotoučem. Ani jeden obrázek neoznačuje HÚ. Kód motoru a číslo ECU u obrázků chybí. Inventář 172/184 zůstává beze změny.

[Přiřazení obou výřezů k dvojicím válců](../03_Analyzy/RE_2026-12-17/G28_dvojice.md). V ustálené větvi vede souvislý úsek přes CC4 na korekce 1/4, přerušený přes CC5 na 2/3. Ověřeno přes 015/016 a rotaci ukazatele F872–F875. U 017 nelze bez další kontroly převzít pořadí posledních dvou polí. Poloha 210° neurčuje hranu ani při hypoteticky přesném zastavení. Mechanická nula stále chybí.

[Fotky modrých rysek, G28 a kontrola časování podle JMJM](../03_Analyzy/RE_2026-12-17/rysky_a_casovani_JMJM.md). Přibližně 210° je koncová poloha při odečtu. V kontrolovaných modelech leží mezi oběma odečty více přechodů. Střed 39° střihu ventilů vychází 2,5° před HÚ při jmenovitém časování 136M. Nedává posun vůči G28. Úhel hrany i absolutní zážeh zůstávají otevřené.

[Publikovaný oscilogram Felicie 1.3 MPI](../03_Analyzy/RE_2026-12-17/oscilogram_2008.md). Obrázek 1 z Combustion Engines 1/2008 podporuje šířku kolem 48°. Odečet při rovnoměrném otáčení dává 47,67° a 46,89°. Autoři popisují poruchový signál bez značky HÚ. Přesná varianta ECU a motoru na snímku není uvedena. Ověření přes CC15 neuzavírá absolutní předstih.

[48° nebo 54° a vazba na HÚ 136M](../03_Analyzy/RE_2026-12-17/hrany_a_horni_uvrat_136M.md). Oba syntetické vzory projdou i po akvizici. Prahy 4 400 a 16 500 T1, počáteční odhad 33/45 a přechod obou minim při doplňku 136 podporují jmenovitou šířku P odpovídající 48° při D = 180°. Poloha vůči HÚ zůstává nedoložená. Ustálený výběr hran pro CC25 v modelu čítá 1, 2, 3 a 6.

[Přehrát průjezd 1 500–6 000 ot/min](../docs/prujezd-4326.html) · [Výpočet, zdroje a kontrola hran G28](../03_Analyzy/RE_2026-12-17/prujezd.md). Tři tlaky, čtyři verze 4326 a dvě volitelné reference. Úsek 051A–0687 přijme oba zkoušené poměry odpovídající 48° i 54° při D = 180°. Absolutní reference HÚ u 136M zůstává otevřená.

[Série, V1, V2 a V3 při stejných vstupech](../03_Analyzy/RE_2026-12-17/srovnani_4326.md) · 208 bodů, přechod přes práh a návrat, vliv předchozího tlaku. Při 4 000 ot/min a 92 kPa je s neutrální adaptací v plné zátěži modelový povel série 2 033 T1 a V3 2 133 T1. Starších 2 230 T1 pro V3 odpovídá E144 = 4 224 a E13E = 32. Bez měření směsi a výkonu.

[Virtuální ECU](../docs/virtualni-ecu.html) · [Důkaz pro 111BA a testy aktivace](../03_Analyzy/RE_2026-12-16/virtualni_ecu/rozbor.md). Při E2C5 = 173 dává korekce prvního slotu o −4 kroky jiný posun při stejném 018.4. Model poskytuje relativní časy. Údaj 48° z dokumentace motoru AHT nemá pro 136M potvrzenou referenci.

Aktualizováno 17. 12. 2026. Cíl je doložit mapy standardního vlastního 5WP4326 pro ladění. Klimatizační 5WP4329 a archivní 5WP4352 slouží ke srovnání. Výzkum probíhá offline z dumpů. Kódové role, referenční výpočty a stav živého měření se evidují odděleně.

- [Ověření diagnostického převodu 018.4 a volby v 019](../03_Analyzy/RE_2026-12-16/VAG_4091_Simos.md) · [Převodník ze záznamu F4](../docs/diagnostika-4091.html). Použit je samostatný český soubor 409.1. Převod amerického sestavení vyžaduje samostatný důkaz.
- [Rychlost jízdy, příručky a skupiny 007, 013, 014, 018 a 019](../03_Analyzy/RE_2026-12-16/prirucky_a_rychlost.md) · [Seznam 17 příruček](../03_Analyzy/RE_2026-12-16/prirucky_17.csv). Oprava skoku CAC2 → CB60 → CB68. Vzorek klapky se porovnává i při FD34.0=1. KAT-Dumps obsahuje přesnou kopii OK4326.

- [Zkušební 5WP4326 High Load Fuel V3 a srovnání s V1](../07_Testy_programatoru/5WP4326_WOT_V3/OVERENI.md)
- [Zkušební 5WP4326 WOT Fuel V2 a porovnání s V1](../07_Testy_programatoru/5WP4326_WOT_V2/OVERENI.md)
- [Zkušební 5WP4326 WOT Fuel V1 a kontrola rozdílů](../07_Testy_programatoru/5WP4326_WOT_V1/OVERENI.md)
- [Podklad pro výkonovou kalibraci a měření na brzdě](../03_Analyzy/RE_2026-12-04/podklad_pro_brzdu_4326.md)
- [Prověřené hranice čtení u 10D2D, 10D79 a 11DC8](../03_Analyzy/RE_2026-12-04/audit_neprirazenych_cteni_4326.md)
- [Ustálená plná zátěž od 11EAC a 10C50 až k časovači vstřiku](../03_Analyzy/RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md)
- [Selektory 10D24/10D29, časovač 10D31 a hranice zbývajícího pokrytí](../03_Analyzy/RE_2026-12-04/audit_zbyvajici_cteni.md)
- [Připravenost lambdy, časovač odvětrání a monitor P8.4](../03_Analyzy/RE_2026-12-04/audit_lambda_odvetrani_casovani.md)
- [Náhradní úhel 115B8, požadavek klapky a výstupní PWM](../03_Analyzy/RE_2026-12-04/audit_rizeni_klapky.md)
- [Spoušť FD54.14 a časový práh opakovaného přechodu 11538](../03_Analyzy/RE_2026-12-04/audit_casovani_11538.md)
- [Zbývající kalibrace a základní zážeh při roztáčení a volnoběhu](../03_Analyzy/RE_2026-12-04/audit_zbyvajici_kalibrace.md)
- [Klepání za ustáleného zatížení, HIP9010 a návrat fázové korekce](../03_Analyzy/RE_2026-12-04/audit_klepani_ustalene_zatizeni.md)
- [Krátkodobá reakce zážehu na pohyb škrticí klapky](../03_Analyzy/RE_2026-12-04/audit_kratkodoba_reakce_klapky.md)
- [Klimatizace, požadavek klapky a korekce zážehu při změně zatížení](../03_Analyzy/RE_2026-12-04/audit_volnobeh_zatez.md)
- [Tlaková osa a podmíněné korekce při částečném zatížení](../03_Analyzy/RE_2026-12-04/audit_castecne_zatizeni.md)
- [Odpojení paliva, návrat vstřiku a předání volnoběhu](../03_Analyzy/RE_2026-12-04/audit_odpojeni_a_navrat_vstriku.md)
- [První dávka, stav po roztočení a zahřátý volnoběh](../03_Analyzy/RE_2026-12-04/audit_start_a_zahrivani.md)
- [Zážeh od mapy k výstupům CC4/CC5 a meze reference HÚ](../03_Analyzy/RE_2026-12-04/audit_zazeh_od_mapy_k_compare.md)
- [Návrat z plného zatížení, časovače a limity dávky](../03_Analyzy/RE_2026-12-04/audit_navrat_plneho_zatizeni_a_davka.md)
- [Plné zatížení, lambda regulace a dávka ve čtyřech obrazech](../03_Analyzy/RE_2026-12-04/audit_plne_zatizeni_lambda.md)
- [Přechodový výpočet 121D8/E102 a palivová historie E0F2](../03_Analyzy/RE_2026-12-04/audit_121d8_a_historie.md)
- [Audit nepřímých čtení, 125DA a palivových funkcí E100/E291](../03_Analyzy/RE_2026-12-04/audit_kalibraci.md)
- [Inventura 184 adres a kritéria ověření](../03_Analyzy/RE_2026-12-03/prehled_inventury.md)
- [Kontrola čtení 184 tabulek a důvody u 12 otevřených adres](../03_Analyzy/RE_2026-12-15/audit_zbyvajicich_adres.md)
- [Další ověření dvanácti adres a prahů ve všech čtyřech ROM](../03_Analyzy/RE_2026-12-15/dalsi_overeni_12.md)
- [WinOLS, ECU Connections a hlavičky diagnostických skupin](../03_Analyzy/RE_2026-12-15/overeni_fora_a_winols.md)
- [Podmínky 125A6 a naučené pole v EEPROM](../03_Analyzy/RE_2026-12-15/volba_125A6_a_adaptace.md)
- [Nepřímé čtení mezer a hodnoty E13A/E142 z lokálních výpisů](../03_Analyzy/RE_2026-12-15/neprima_cteni_a_korekce.md)
- [E10C, návrat vstřiku a tlakové reference](../03_Analyzy/RE_2026-12-03/audit_e10c_tlak.md)
- [Zapalovací výstupy, reference HÚ a zpracování oscilogramu](../03_Analyzy/RE_2026-12-03/absolutni_predstih.md)
- [Aktuální výsledky](../03_Analyzy/RE_2026-11-05/VYSLEDEK_5_11.md)
- [Katalog adres, os, formátů a jednotek](../03_Analyzy/RE_2026-11-04/combined_lookup_objects.json)
- [Index důkazů a cílených výpisů](../03_Analyzy/RE_2026-11-04/EVIDENCE_INDEX.md)
- [Úplný účet rozdílů 4326 a 4329](../03_Analyzy/RE_2026-11-05/ac_lookup_paths.md)
- [Úplný třícestný rozbor 50.TUN](../03_Analyzy/RE_2026-11-05/50TUN_rozbor.md)

**Ověřený stav k 15. 12. 2026.** Aktuální inventura má 172 plně ověřených a 12 částečně podložených ze 184 identifikovaných adres. Původní katalog 67 objektů pokrývá 1487 buněk, 53 interpolujících a 14 diskrétních objektů. Kompletně přiřazeno 383 rozdílných adres 4326/4329 a 487 adres ve srovnání 4326/4329/5WP4352. Ve vlastním 4326 je horních 64 KiB shodných s OK4326. Chybějící FF bloky v dolní části vyžadují u postižených instrukcí výslovnou oporu v úplných referencích. Samotné tabulky se ověřují přímo z vlastního dumpu.

**Důležité hranice.** Normální firmware inicializuje DPP0=4. Perl výpis může zaměnit názvy interních bitů za SFR a Ghidra může platnou instrukci zobrazit jako data. Rozhodují bajty, kontext a [primární ISA](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf). U `11EAC` je výstup T1 počtů doložen v neutrálním referenčním stavu. U časovačů jsou milisekundy nominální při 4 µs za krok. 50.TUN se identifikuje jako 5WP4352. Výsledky porovnání popisují program a data, účinek na AFR a výkon vyžaduje provozní údaje.

**Otevřené body.** U zážehu zůstává otevřená fyzická poloha snímané hrany vůči HÚ. Skupina 018 kvantuje čtvrté pole na 4–64 a nedává fyzickou úhlovou referenci. Ustálená regulace klepání má doložené digitální prahy a relativní cestu E1F8 → E2E9–E2EC → fázový povel. U 125A6 je ověřený výběr přes 1820C/184E8. Ve třech dostupných výpisech EEPROM vychází při běžné inicializaci vypnutá. Stav běžící ECU měřený nebyl. Samostatnou adaptaci 10948 × 10959 s uloženými hodnotami mimo EPROM do 184 adres nepočítáme.

**Reprodukce posledního průchodu.** V uvedeném pořadí se spouští kontrola nových tabulek, katalog, rozpis sériových obrazů, třícestné porovnání a kontrola odkazů.

1. [verify_tun_knock_paths_2026_11_05.py](../04_Skripty/verify_tun_knock_paths_2026_11_05.py)
2. [combine_lookup_objects_2026_11_04.py](../04_Skripty/combine_lookup_objects_2026_11_04.py)
3. [verify_ac_residual_2026_11_05.py](../04_Skripty/verify_ac_residual_2026_11_05.py)
4. [compare_tun_lookup_objects_2026_11_04.py](../04_Skripty/compare_tun_lookup_objects_2026_11_04.py)
5. [verify_current_report_links_2026_11_04.py](../04_Skripty/verify_current_report_links_2026_11_04.py)
6. [verify_full_load_lambda_2026_12_04.py](../04_Skripty/verify_full_load_lambda_2026_12_04.py)
7. [inventory_calibration_2026_12_03.py](../04_Skripty/inventory_calibration_2026_12_03.py)
8. [verify_full_load_exit_fuel_2026_12_04.py](../04_Skripty/verify_full_load_exit_fuel_2026_12_04.py)
9. [verify_spark_command_chain_2026_12_04.py](../04_Skripty/verify_spark_command_chain_2026_12_04.py)
10. [verify_cranking_and_warmup_2026_12_04.py](../04_Skripty/verify_cranking_and_warmup_2026_12_04.py)
11. [verify_deceleration_cutoff_2026_12_04.py](../04_Skripty/verify_deceleration_cutoff_2026_12_04.py)
12. [verify_part_load_pressure_2026_12_04.py](../04_Skripty/verify_part_load_pressure_2026_12_04.py)
13. [verify_idle_load_2026_12_04.py](../04_Skripty/verify_idle_load_2026_12_04.py)
14. [verify_throttle_transients_2026_12_04.py](../04_Skripty/verify_throttle_transients_2026_12_04.py)
15. [verify_steady_knock_2026_12_04.py](../04_Skripty/verify_steady_knock_2026_12_04.py)
16. [verify_phase_alternatives_2026_12_04.py](../04_Skripty/verify_phase_alternatives_2026_12_04.py)
17. [verify_11538_dispatch_2026_12_04.py](../04_Skripty/verify_11538_dispatch_2026_12_04.py)
18. [verify_throttle_calibrations_2026_12_04.py](../04_Skripty/verify_throttle_calibrations_2026_12_04.py)
19. [verify_lambda_purge_timing_2026_12_05.py](../04_Skripty/verify_lambda_purge_timing_2026_12_05.py)
20. [verify_lookup_coverage_2026_12_15.py](../04_Skripty/verify_lookup_coverage_2026_12_15.py)
21. [verify_knock_storage_2026_12_15.py](../04_Skripty/verify_knock_storage_2026_12_15.py) vyžaduje místní soubory M93C56.
22. [verify_engine_records_2026_12_15.py](../04_Skripty/verify_engine_records_2026_12_15.py) ověřuje druhé dva záznamy M93C56 a meze vybraných nepřímých čtení.
23. [verify_forum_4326_2026_12_15.py](../04_Skripty/verify_forum_4326_2026_12_15.py) ověřuje tipy z obou příloh a čtení diagnostických hlaviček. Výstup winols_16.csv používá přehled map.
24. [verify_open_paths_4326_2026_12_15.py](../04_Skripty/verify_open_paths_4326_2026_12_15.py) prochází 12 otevřených adres a porovnává časovač 10D31 ve všech obrazech.
25. [verify_vag4091_simos_2026_12_16.py](../04_Skripty/verify_vag4091_simos_2026_12_16.py) obnoví profil pro 24 skupin z lokálních podkladů. [simos_4091_decode.py](../04_Skripty/simos_4091_decode.py) používá jen profil a standardní knihovnu Pythonu. [build_simos_4091_view.py](../04_Skripty/build_simos_4091_view.py) vloží vypočtené hodnoty do stránky.
26. [verify_felicia_speed_2026_12_16.py](../04_Skripty/verify_felicia_speed_2026_12_16.py) porovnává kód, varianty a uložené adaptace. [index_felicia_manuals_2026_12_16.py](../04_Skripty/index_felicia_manuals_2026_12_16.py) ověřuje sadu PDF a sestavuje index stran.
27. [virtual_4326.py](../04_Skripty/virtual_4326.py) provádí vybrané úseky programu. [test_virtual_4326.py](../04_Skripty/test_virtual_4326.py) vytváří scénáře a [build_virtual_4326.py](../04_Skripty/build_virtual_4326.py) obnoví lokální stránku.
