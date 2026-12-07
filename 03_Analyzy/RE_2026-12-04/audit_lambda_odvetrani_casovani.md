# Připravenost lambda sondy, odvětrání a měřicí větev P8.4

5. 12. 2026. **171 ze 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové funkce.** Přibyly tři aktivně čtené kalibrace `10DE1`, `11E3C` a `11A10`. Ve všech porovnaných větvích je doložené, co firmware počítá, kdy výsledek spotřebuje a za jakých podmínek ho přepíše. [Aktuální inventura](../RE_2026-12-03/prehled_inventury.md) · [Raw kontroly, osy, buňky a příklady](lambda_odvetrani_casovani_raw.json)

## Společná časová základna

`3A44` posouvá compare CC26 o 250 počtů T8. Každé páté přerušení nastaví FD4C.5 na `3AAA`. `179C8` jej vymaže a `179CA` zavolá obsluhu čítačů. Jeden obsloužený základní krok odpovídá **1250 počtům T8**. Dělič 2 na `17830–17840` dává 2500 počtů T8, dělič 20 na `17882–17890` dává 25000. Při nominálním kroku T8=4 µs je to **5 / 10 / 100 ms**. Příznak se může při zpoždění plánovače slít s dalším, události může zpozdit i fronta. Níže uvedené časy jsou proto výpočtem pro pravidelně obslouženou cestu. [Doklad konfigurace T8 a čítačů](../RE_2026-11-04/software_timers.md) · [Infineon CAPCOM](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf)

## 10DE1, napěťový odpočet připravenosti

**10DE1** je **8×u8 interpolovaná** křivka na E252. Osa `105EC` má uzly 4,9 / 6,3 / 7,7 / 9,2 / 10,7 / 12,2 / 13,8 / 15,3 V. Buňky jsou **[1,1,1,1,16,32,64,80]**. `B330/B354` použije v jako počet odečtený z čítače na jeden způsobilý průchod. Při E120>73 a E24E>250 z přímého ROM operandu `101DC` přičte `F740>>8` k odečtu. V této větvi je první vyhovující otáčkový bin 8032 ot/min ve škále E24E. Samotné odečtení na `B346/B35E` saturuje na nulu.

`17840` volá `174AE` jednou za dva základní kroky. Po průchodu bránou FD22.3 na `1751A` zapíše `17584–17598` hodnotu `F682=(F7AA & 0x03FF)>>2` a vloží událost `0E` do fronty. FD22.3 nastaví `8E04` v inicializaci. Událost skrz `1869E` přejde na `B09C`. V běžné konfiguraci `5E50–5E56` nastaví FD28.15 a E1B4=1. `B0B2` střídá FD3C.10. Při E1B4=1 větev s právě nastaveným FD3C.10 přeskočí odpočet na `B0C2`. Při nulovém bitu předá do `B246` objekt E12A. Odpočet E13C, word na E12A+0x12, je tak v pravidelném sledu **jednou za dva průchody událostí 0E**, nominálně za 20 ms, pokud jej ostatní brány dovolí. `B100–B10E` jej v této cestě přeskočí při FD12.0 nebo FD48.12.

`B09C→BA26` připraví E154 z F682. Následující hodnoty jsou ve vnitřních počtech E154. `B246` přejde na 10DE1 jen při zhasnutém FD0E.5, **E154 od 68 do 104 včetně** a nenulovém E13C:

- Při E154≤67 se E13C na `B368` znovu nastaví na **65000**.
- Při vynulovaném E13C a E154<97 v daném pásmu nastaví až další způsobilé vyhodnocení na `B2F8–B2FC` FD0E.5 a FD0E.9.
- Při vynulovaném E13C a E154≥97 ve stejném pásmu `B302` čítač znovu naplní. Při E154>104 existuje samostatná větev připravenosti bez odečtu tabulky, s vlastními diagnostickými a zatěžovacími branami.

Příklad 13,8 V, E13C=65000, stabilní E154=80 a základní odečet 64. K nule dojde po **1016 způsobilých odečtech**. V pravidelném sledu je to 20,32 s, a další vyhodnocení připravenosti je po dalším kroku. Čas přechodu skutečné sondy závisí na tom, kdy její signál vstoupí do příslušného pásma. FD0E.5 následně přímo testuje `B6BE` mezi podmínkami povolení živé regulace. Tabulka tedy ovlivňuje **okamžik softwarového povolení**, přičemž další podmínky regulátoru zůstávají samostatné. [Původ E154 a živý regulační krok](audit_plne_zatizeni_lambda.md)

## 11E3C, opakované okno odvětrání

**11E3C** je **8×u16 LE interpolovaná** křivka. Vstupem je horní byte E1B0, vnitřní stav odvětrání s neutrálem 128. Osa `10747` má raw uzly **64 / 72 / 77 / 90 / 102 / 115 / 128 / 136** a všechny buňky jsou **3000**. `6510–6514` zapíše výsledný počet do F6FE. Dříve nalezený zápis E1DA je snímek tohoto čítače. Jeho funkční spotřebitel leží v nepřímo indexované bance.

F6FE je **index 4** banky od F6F6. `1789C–178D4` snižuje nenulový word jednou za **25000 počtů T8**. Při přechodu na nulu čte pointer `18606→00:64DA`. Běžný přechod po roztáčení s povoleným FD28.10 načte F6FE=700 a nastaví FD38.7 a FD38.13 na `7AC6–7ACC`. Poté v callbacku nastane jeden ze dvou kroků:

| Stav při doběhu | Akce |
|---|---|
| FD38.7=1 | `64DE–64F0` založí další odpočet z `10276` pro FD12.2=1 nebo z `10232` v opačném případě. Oba zdroje dávají 400. `64F4` vymaže FD38.7, `64F6` vymaže FD3A.1 a `64F8` nastaví E2BC=255. |
| FD38.7=0 | `6502–6514` načte **11E3C** a uloží 3000. `6518–651C` nastaví FD38.7 a FD38.13 a vynuluje E2B6. |

Při nominálním T8=4 µs jsou tři výchozí počty **70 s / 40 s / 300 s**. První pochází ze startu, druhý z pevného mezilehlého okna a třetí z 11E3C. Nulování F6FE a stavů FD38 při zastavení nebo jiném přechodu mění posloupnost. V normálním aktuálním obrazu hodnota 3000 na zvoleném uzlu nezávisí.

Událost `0F` přes `186A2→6102` používá ve výpočtu odvětrání FD38.7. Na `616A` nulový bit vede přes `6922` do omezené větve. Jednička povolí další testy, mezi nimi FD38.13, stav lambdy a podmínky odvětrání. Při jejich průchodu se přes `62A6→65EC` může aktualizovat korekce E1B2, která se v `B1C4–B1D0` kombinuje s E130 pro výsledný násobitel vstřiku. **11E3C tedy určuje dostupnost časového okna**. Velikost palivové korekce vzniká z dalších hodnot. [Výpočet E1B2 a jeho spotřebitel](audit_castecne_zatizeni.md)

## 11A10, výběr měřicí větve a jeho navazující účinek

**11A10** je **6×6 u8 diskrétní** matice. První osa E24E na `1095E` má uzly 992 / 2016 / 3008 / 4000 / 4992 / 6016 ot/min. Druhá osa E258 na `10965` má 20 / 40 / 50 / 60 / 80 / 100 kPa absolutně. Pomocníky C4BA/C4E0 volí dolní biny. Všech 36 buněk je 255, proto požadavek při každém vykonaném lookupu projde testem `v≠0`. Výstup má jednotku **volby větve**.

`C488` čte F79A, maskuje desetibitový ADC vzorek a posune jej o dva bity vpravo. Běžný sestupný scan ukládaný od F794 odpovídá pro F79A kanálu AN12. Fyzický vstup tohoto kanálu se na desce neproměřoval. Událost `07→C488` se vloží už při vstupu do roztáčení na `73CA`. `73F4` současně založí F6F8=1. Pointer `185FA→C452` při doběhu vloží další událost 07 a znovu založí F6F8=1. To je jeden krok stamilisekundové banky pro normální opakování. V události 07 čte kód `11A10`, když je FD12.0=0, E253>77 (9,75 °C), E252<157 (15,7 V) a změna vůči uložené dvojici přesáhla 6 raw RPM kroků nebo 40 raw MAP kroků. To odpovídá rozdílu nad 192 ot/min nebo nad 20 kPa. Rovnost u obou mezí dovolí držet předchozí stav.

- Při nenulovém výsledku a P8.4=0 ukládá `C524` vzorek do F692, nastaví P8.4 a E294=255. Při již nastaveném P8.4 ukládá `C530` vzorek do F691. Pokud se lookup podle předchozího rozdílu teď nevykoná, `C536` vzorkuje podle dosavadního P8.4. Větev `C554–C568` při zastavení nebo nesplněné teplotní či napěťové bráně ruší P8.4 a E294.
- `C544–C550` při FD00.2=0 spustí F70C=100 a nastaví FD00.2. F70C je index 11 stamilisekundové banky s pointerem `18622→B4B2`. Po nominálně 10 s nastaví FD00.1. Ten povolí zpracování obou vzorků v `6F8E`, volaném přes `7E34` v události `09`, pokud projdou její hlavní stavové brány.
- `6FAC–6FB8` při P8.4=0 vytvoří třídu 6 pro F692<26. `6FE4–6FF0` při P8.4=1 vytvoří třídu 1 pro F691>52. Pomocník `7F26` přebírá E4E0, krok **2** a potvrzovací hranici **200**. U nepřerušené stejné třídy může z nuly potvrdit stav po 100 kontrolách. Kód `6FD0/7008` kopíruje potvrzení FD2A.6 do **FD48.13**. Změny třídy, předchozí stav a zdravé kontroly mají vlastní větve pomocníka. [Schéma pomocníka a potvrzovacího počítadla](audit_rizeni_klapky.md)

**Konkrétní koncový účinek.** `B27C` při FD48.13 přeskočí klasifikaci lambda stavu E261=4 v dané diagnostické větvi. `B526–B532` při FD3C.10=0 a FD48.13=1 s E120≤73 odešle lambda regulátor do větve pozastavení na `B53C`. `AB08` tentýž příznak používá jako jednu z bran blokujících zápis do naučené buňky klepání. To dokládá řízení stavu softwarem. Přiřazení zátěže na pinu a diagnostický fyzikální převod zůstávají otevřené. [Stavový účinek v regulaci klepání](audit_klepani_ustalene_zatizeni.md)

## Přímé důkazy a zbývající položky

**Vlastní 5WP4326** přímo obsahuje data, osy, tři čtecí větve, oba použité odvozené takty, pointery čítačů F6FE/F70C a uvedené spotřebitele. OK4326, AC4329 a 5WP4352 potvrzují totožnost porovnaných úseků, buněk a deskriptorů. Reprodukční skript ověřuje časové výpočty a hraniční podmínky připravenosti proti přímým bajtovým kotvám. Absolutní čas v provozu a živé potvrzení připravenosti zůstávají bez měření. [Reprodukční skript](../../04_Skripty/verify_lambda_purge_timing_2026_12_05.py)

Zbývá **13 částečných adres**.

| Skupina | Nejbližší potřebný důkaz |
|---|---|
| 3 s konkrétním offline krokem | U `10D24` a `10D29` cíleně sledovat vypočtené ukazatele na F690/E2CE. U `10D31` doložit čtenáře FD30.0 mimo blokaci opakovaného založení stejného čítače. |
| 9 mimo doloženou sériovou cestu | `10D71/125DA` potřebují další aktivační zápis FD1A.2. Přímé bajtové prahy blokují `10FA8/11406`. U `125A6` chybí doložená běžná aktivace FD28.4. Nulové `10E76/11488/11514/118F0` se čtou v alternativě FD18.15=1, kterou běžný loader nevolí. |
| 1 s chybějícím fyzickým podkladem | U hlavní mapy `111BA` k absolutnímu převodu chybí vztah zachycené hrany k HÚ a skutečný okamžik jiskry. |

[Podrobné třídění a stavové důkazy](audit_zbyvajici_kalibrace.md)
