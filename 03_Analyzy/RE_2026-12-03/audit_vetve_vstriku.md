# Otáčkový a teplotní člen vedlejšího výpočtu vstřiku

Rozměr čítače E0F4, výběr a výslednou roli matice `12498` uzavírá [navazující audit](../RE_2026-12-04/audit_navrat_plneho_zatizeni_a_davka.md).

Větev od 444E používá matici 12498 spolu s křivkami **11302** a **11590**. Značka \`FD12.1\` musí být nastavená. Při nulovém bitu skáče program na 4508 a počítá větev s 11448 a 112BA. Na \`4476–448A\` bere 11302 podle E24E a ukládá výsledek do E286. Osa 10837 má uzly **160, 256, 320, 352, 448, 544, 640 a 800 ot/min** na škále E24E ×32. Ve všech čtyřech obrazech má křivka osm hodnot \`255 255 255 245 218 189 163 128\`.

Na \`448E–44AC\` čte program teplotní křivku 11590 při FD36.5=1. Její osa 10661 má osm bodů chladicí kapaliny a všech osm výsledků je **154**. Když je FD36.5=0, použije se do E285 pevná hodnota **255**. Pro starší Perl výpis platí, že bitový operand 1B u těchto instrukcí odpovídá RAM slovu FD36. Popisek PW3.5 by zaměnil interní stav s registrem PWM. [Infineon C166 Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

Na \`44B0–44EE\` platí po helperu C0BC horní slovo bez zaokrouhlení. Pak se výsledek škáluje F69C přes C0DE, přičte se základ 2048 a pomocí C160 se vypočítá E0E6. Označíme-li výsledky lookupů \`m = E0F8\`, \`r = E286\`, \`t = E285\` a \`g = F69C\`, má tato cesta přesně následující mezikroky.

\`\`\`text
h = floor(m*r*t / 65536)
c = min(65535, floor(h*g / 128))
G = min(65535, 2048+c)
E0E6 = min(65535, floor(E0F0*G / 2048))
\`\`\`

Rutina `4354` rovněž obsahuje instrukci čtení `11590`, ale při nastaveném FD36.5 se z běžného vstupu vrátí už na `4396`. Doložený přímý průchod do `439C` používá E285=255 z `43BA`. Teplotní základ `11E9C` se pak škáluje a napěťový člen se přičte do F73E. [Brány první dávky a přesné časování](../RE_2026-12-04/audit_start_a_zahrivani.md)

V další příbuzné fázové větvi je první lookup na \`15670\` z 10D75 do E2C7. Hned za ním \`1567C\` čte čtyřbodovou 10D71 do E2CD se stejnou osou 1067E a E253. 10D71 má v sérii čtyři hodnoty 63. Mezi lookupy je pouze uložení výstupu a nový pointer. Některé přípravné rutiny znovu používají už nastavenou osu, a proto samotné hledání čerstvého volání osy před každou tabulkou nestačí.

\`11598\` a \`115A8\` jsou dvě samostatné matice. První je na \`91C2–91EA\` skutečně načtena z pointeru 1598, s osami E272 a teploty sání E254. Čtyři řádky jsou shodné \`22 18 15 12\`. Výstup ×256 jde do cíle E080, který může kód přiblížit rampou. Předchozí přiřazení **115A8 → E0A4** dál platí pro jinou větev. [Původní audit E0A4](../RE_2026-11-05/aux_throttle_tables.md)

Přímý zápis E0E6 na 44EE, instrukce přípravy faktorů a všechna zde citovaná tabulková data jsou přímo ve vlastním obrazu. Pro zápis zvýšeného čítače E0F4 na 4500 se používají úplné reference, protože zde má vlastní 4326 blok FF. [Inventář s bajty čtyř obrazů a instrukcemi za voláním](inventar_kalibraci.json) · [Dřívější důkaz vazby na časování vstřiku](../RE_2026-11-04/injection_timer_domain.md)
