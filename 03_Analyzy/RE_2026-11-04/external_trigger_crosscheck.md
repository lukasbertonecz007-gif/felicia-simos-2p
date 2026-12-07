# Doplňující kontrola popisu setrvačníku a taktu

4. 11. 2026. Vedle tovární příručky byly přečtené původní autorovy záznamy na JMJM.CZ. Jde o osobní dokumentaci práce na konkrétním autě, nikoli o výkres výrobce nebo měření na této ECU.

Autor v článku [Spojka a setrvačník](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-spojka-setrvacnik.php) popisuje na MPI setrvačníku dva výřezy, jeden se zubem a druhý bez něj, a jejich montážní vztah k pátému otvoru klikové hřídele. To kvalitativně podporuje zachytávání nestejných částí vzoru. Pokud by obyčejný výřez dával dvě hrany a výřez se zubem čtyři, vzniklo by šest hran. Tato poslední věta je inference, nikoli doložený naměřený průběh signálu ani přesná geometrie konkrétního setrvačníku.

Článek [Simos2P](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-siemens-simos2p.php) má část založenou na rozebrání starší jednotky5WP4208 a uvádí také20 MHz u C167SR-LM. Nepředkládá přečtený CLKCFG ani průběh hodin, který by tento údaj přiřadil zde analyzované4326. Proto tento údaj není důkazem skutečného taktu této desky. Zdejší nominální16 MHz vychází z jiného, výslovně podmíněného řetězce: T1/64, diagnostického převodu a RPM recipročního koeficientu. [Kódový důkaz a jeho meze](capture_state_chain.md).

Tyto externí záznamy nepřidaly číselný úhel hrany vůči HÚ. Pro montážní vztah135M/136M je samostatně uložená a vizuálně zkontrolovaná [tovární příručka](primary_flywheel_geometry_135M_136M.md). Do definice111BA nebyl přenesen úhel odhadnutý z fotografie ani údaj jiného motoru.
