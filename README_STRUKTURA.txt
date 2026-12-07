SKODA FELICIA ECU DUMP - STRUKTURA SLOZEK
=========================================

01_Originalni_dumpy
  Vlastni prectene EPROM a EEPROM dumpy. Tyto soubory neupravovat.

02_Stazene_podklady
  Soubory z internetu, dokumentace, archivy a porovnavaci mapy.

03_Analyzy
  Vygenerovane CSV a textove reporty rozdelene podle tematu.

04_Skripty
  Python skripty pro analyzu C167 a vytvoreni 3D mapy.

05_Vizualizace_3D
  Interaktivni HTML mapa, obrazek a knihovny Three.js.

06_Poznamky
  Souhrnne poznamky k jednotkam, mapam, pametem a testum.

07_Testy_programatoru
  Pokusy s W49F002, obrazy po zapisu/startu a log programatoru.

08_Nastroje
  Pomocne programy, disassembler C166/C167 a disassembly vystupy.

99_Archiv
  Docasne nebo automaticky vytvorene soubory, ktere nebyly smazany.

Spusteni analyz z korenove slozky:
  python 04_Skripty\analyza_c167_50tun.py
  python 04_Skripty\analyza_c167_5wp4329.py
  python 04_Skripty\make_felicia_map_3d.py
