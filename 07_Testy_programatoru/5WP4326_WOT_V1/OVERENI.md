# 5WP4326 WOT Fuel V1

5. 12. 2026. **[Zkušební BIN pro brzdu](5WP4326_WOT_FUEL_V1_TEST_BRZDA.BIN)** má 131 072 B. Jde o jeden celý raw obraz pro AM27C010 v pouzdře PLCC32, od offsetu 0. [Datasheet AMD](https://www.ardent-tool.com/datasheets/AMD_Am27C010.pdf#page=1)

## Základ obrazu

Použil jsem úplný [OK4326](../../02_Stazene_podklady/OKSkodn___S.4326) s identifikací 5WP4326, SIMOS 2P, 7014 a 047906030N. Tvoje poslední čtení bez klimatizace má stejný SHA-256 jako původní uložené čtení. Horních 64 KiB včetně celé kalibrace je mezi ním a OK4326 shodných. Zbývajících 2037 rozdílů leží výhradně v 32 blocích `FF` vlastního čtení. Kód těchto míst v kandidátu pochází z úplné reference. Kompatibilita reference s tvojí jednotkou při provozu zatím nemá živé ověření. [Audit opakovaného čtení](../../03_Analyzy/RE_2026-10-23/DRUHE_CTENI_4326.md)

## Změna a kontrola

Z 50.TUN jsem použil polovinu jeho navýšení `10C50`, zaokrouhlenou dolů po jednotlivých buňkách. V osmi uzlech od 2528 do 5856 ot/min se hodnoty mění z 23 na **24, 24, 25, 25, 26, 26, 27, 27**. Ve zbytku mapy zůstává hodnota 23. Křivka navyšuje palivový násobitel po doběhu rampy při aktivní plné zátěži a `FD2E.1=0`. Změna dosahuje nejvýše **+1,5625 procentního bodu do násobitele dávky**. V modelu při 4000 ot/min a 92 kPa jde povel F742 z 2127 na 2148 počtů T1 při stejných ostatních vstupech. [Rozbor 50.TUN](../../03_Analyzy/RE_2026-11-05/50TUN_rozbor.md) · [Podmínky modelu](../../03_Analyzy/RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md)

Proti OK4326 se liší přesně deset bajtů. Osm buněk leží na `10C58–10C5F`. Dva další bajty jsou CRC `0xCC37` na `125EA–125EB`, ověřené dvěma výpočty a po zpětném načtení uloženého souboru. Celý rozsah 65 536 vstupních hodnot otáček prošel kontrolou interpolace. Originální soubory mají původní hashe.

```text
SHA-256  143740ba4f152e9d7343da6f125b71bcaf03d0a3db2239237e28cb41b80ed729
```

Tento soubor je kandidát pro kontrolovaný test. Výsledek `Verify` programátoru ověřuje přenos bajtů. Pro první srovnání na brzdě použij jako A úplnou sériovou referenci a jako B Fuel V1 při stejném palivu a podmínkách. Běh motoru, skutečná lambda a výkon varianty B zatím změřené nejsou. [Postup měření na brzdě](../../03_Analyzy/RE_2026-12-04/podklad_pro_brzdu_4326.md) · [Reprodukční skript](../../04_Skripty/build_5wp4326_wot_fuel_v1.py)

## Zápis na SST27SF010

5. 12. 2026. XGPro 13.16 s T48 ověřil kontakty, ID `BF A5` a prázdnou paměť `SST27SF010@PLCC32`. Programování rozsahu `000000–01FFFF` trvalo 47 265 ms a automatické Verify 828 ms. Obojí programátor označil jako úspěšné. Po samostatném čtení v XGPro souhlasilo všech 131 072 B i celý SHA-256 s výše uvedeným BINem. [Datasheet SST](https://www.batronix.com/pdf/SST27SF.pdf)
