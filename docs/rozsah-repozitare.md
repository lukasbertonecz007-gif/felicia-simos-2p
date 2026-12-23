# Rozsah repozitáře

Součástí repozitáře je virtuální V4, srovnání průběhů, podklady k ověření G28 a [Felicia Log C3](../09_Diagnostika_C3/README.md) včetně [balíčku pro Windows](../09_Diagnostika_C3/FeliciaLog-C3.zip). Složka `.codex-attachments` obsahuje devět fotografií motoru a značek pro rozbor. Záloha celé flash převodníku, místní záznamy a sestavovací adresáře zůstávají mimo Git.

Repozitář ukládá zdrojové EPROM, referenční podklady, analýzy, skripty, vizualizace a kalibrační pokusy V1 až V5. V4 je pouze simulace. [Editor](../10_Simos2P_Map_Editor/README.md) obsahuje pět referenčních obrazů. Pro práci s vlastními jízdami vyberte místní soubor. Soubory zůstávají ve svých pracovních složkách, aby šly znovu spustit kontroly, které ověřují jejich konkrétní bajty a hashe.

Lokálně jsou uložené stažené instalátory a rozbalené kopie Ghidry, JDK a Rizinu, jejich uživatelské profily a cache. Samostatně jsou lokálně uložené identifikační EEPROM, jejich porovnání, související historické poznámky a výpis BIOSu staré základní desky.

Verze, odkazy ke stažení a kontrolní součty nástrojů uvádí [manifest](../08_Nastroje/RE_2026-10-22/manifest.json). [Poznámky k lokálnímu headless běhu](../08_Nastroje/RE_2026-10-22/README_HEADLESS.txt) uvádějí očekávané názvy adresářů. Běžné ověření binárních obrazů používá přímo Python. Ghidra s rozšířením C166 slouží pro nové disassemblace.

Původní `c166-dis` je připojen jako submodul s připnutým commitem. Po naklonování ho obnoví `git submodule update --init`. Pracovní kopie pomocného disassembleru pro binární načítání je součástí tohoto repozitáře.

Přehled map bere hodnoty ze [strojového inventáře](../03_Analyzy/RE_2026-12-03/inventar_kalibraci.json). Po aktualizaci inventáře jej lze obnovit pomocí `python 04_Skripty/build_project_dashboard.py`. Výstupem je interaktivní dokument [prehled-map.html](prehled-map.html) a náhled pro README. Pro vygenerování náhledu je potřeba Pillow.
