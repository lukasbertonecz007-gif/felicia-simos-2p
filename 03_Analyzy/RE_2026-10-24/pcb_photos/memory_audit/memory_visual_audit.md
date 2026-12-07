# Vizuální audit pamětí na fotografiích AC ECU

Datum: 24. 10. 2026. Rozsah: osm dodaných fotografií desky AC ECU a nové přesné výřezy pro kontrolu čitelných pouzder a označení. Originální fotografie zůstaly pouze ke čtení; výřezy jsou nové PNG vytvořené oříznutím bez otočení, zvětšení, úprav barev nebo dokreslování. Nebyla provedena žádná operace s hardwarem.

## Závěr

Na několika snímcích je čitelný procesor **Infineon SAK-C167SR-LM**. Oficiální datasheet C167CR/SR uvádí pro tento přesný typ „Program ROM Size –“ a v popisu pinu EA říká, že ROMless verze spouštějí kód z externí paměti. To podporuje závěr, že tato varianta sama nemá programovou ROM a potřebuje externí zdroj programu; fotografie ale **neukazují, kde přesně tento externí zdroj na desce leží**. [Infineon C167CR/C167SR datasheet, tabulka 1 a popis pinu EA](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf)

Je vidět jeden malý osmivývodový čip s označením `93C56 6` a logem ST. Označení odpovídá rodině ST M93C56: 2-Kbitová sériová EEPROM MICROWIRE s organizací x8 nebo x16. Její kapacita není úměrná 128-KiB obrazu AM27C010; fotografie však neprokazují, k čemu EEPROM ECU používá. [ST M93C56-W](https://www.st.com/en/memories/m93c56-w.html)

V žádném z osmi záběrů není jasně vidět vyjímatelné PLCC32/DIP pouzdro ani patice označená AM27C010/27C010. Záběry pokrývají hlavně jednu stranu desky a nejsou úplným průzkumem obou stran, takže z nich nelze prohlásit, že taková paměť na celé sestavě není. Deska na fotografiích je AC ECU; její osazení nelze automaticky přenést na vlastní ECU či jinou revizi.

## Přímé důkazy a interpretace

| Pozorování na fotografii | Co lze bezpečně vyvodit | Co zůstává neprokázané |
|---|---|---|
| Velký QFP čip nese text `Infineon`, `SAK-C167SR-LM`, `GA-T`, `© SIEMENS '95`, `0424`. | Označení hlavního procesoru je čitelné; `0424` je pouze další viditelný čipový text. | `0424` samo neidentifikuje revizi desky ani datum její výroby. |
| Datasheet přiřazuje `SAK-C167SR-LM` nulovou velikost interní program ROM; ROMless varianty mají vykonávat program z externí paměti. | Pokud je čipové označení přečteno správně, běžící program musí pocházet z externího zdroje. | Fotografie neurčují, zda je zdrojem samostatná EPROM/Flash, nepřístupné pouzdro, druhá strana nebo jiná část sestavy. |
| Osmivývodový čip nese `93C56 6` a logo ST; další řádek je rozmazaný, vypadá přibližně jako `K4L0F`. | Je vidět malá sériová paměť z rodiny 93C56; oficiální ST podklady pro M93C56 uvádějí 2 Kbit a MICROWIRE x8/x16. | Nelze potvrdit celý objednací kód, napájecí variantu, zapojení vodičů ani účel dat v ECU. Neoznačuji ji za „immo“, kódovací EEPROM ani kalibrační paměť. |
| Vedle procesoru jsou i jiné čipy, např. s čitelným označením `HIP9010AB P0144AADB` a `Infineon TLE 4226G VC538510N05 0540`. | Jsou to fyzicky samostatné integrované obvody; jejich viditelné nápisy nejsou označením 27C010. | Z těchto fotografií jim nepřiřazuji funkci dekodéru adres, ROM nebo bankovací logiky. Další částečně čitelný nápis `DPS 326718 / R7014A / L0206CNXX / F30V6 / KG030` není dostatečný k identifikaci funkce. |
| V záběrech jsou vidět husté spoje od procesoru a kontaktní/testovací plošky. | Deska má složitou routáž a přístupové plošky. | Bez schématu, netlistu, fotografie druhé strany nebo měření nelze určit, které spoje jsou adresová/data sběrnice, čip-select, dekódování bank či paměťové okno. |
| Na okraji desky jsou neúplné nebo poškozené znaky; žádný úplný štítek ECU/VW ani spolehlivé číslo revize není čitelný. | Čipové označení MCU je použitelné, ale identifikace desky zůstává neúplná. | Desku nelze podle těchto snímků přiřadit ke konkrétnímu own dumpu nebo revizi ECU. |

## Vztah k rozporu s oblastmi FF

Fotografie nemohou rozhodnout, zda souborový rozsah plný `FF` odpovídá neosazené vnější paměti, nepokrytému adresnímu rozsahu, mapování sběrnice, způsobu čtení programátorem nebo jiné příčině. Zjištění ROMless procesoru zvyšuje důležitost identifikace externí programové paměti, ale sama o sobě nedokazuje, že konkrétní 128-KiB BIN pochází z konkrétního viditelného nebo neviditelného pouzdra. Není zde důkaz pro přiřazení offsetu souboru k patici, fyzickému čipu ani logickému banku.

## Fotografie a výřezy

Souřadnice jsou `(x0, y0, x1, y1)` v pixelech původního JPEG 4608×2016; počátek je vlevo nahoře, pravý a dolní okraj jsou exkluzivní. Původní soubory nebyly upravovány.

| Původní fotografie | Použití při prohlídce | Výřez a souřadnice |
|---|---|---|
| `IMG_20261024_123632_467.jpg` | Procesor a blízké čipy. | `crops/01_mcu_and_adjacent_chips.png` `(900,180,4608,1950)`; `crops/02_top_right_package.png` `(3280,0,4608,720)`. |
| `IMG_20261024_123635_283.jpg` | Další pohled na stejnou stranu desky, kontaktní oblast a osazené pouzdra. | Prohlédnuta celá fotografie; samostatný výřez nevytvořen. |
| `IMG_20261024_123638_835.jpg` | Pohled na MCU a horní okraj desky. | `crops/05_board_edge_markings.png` `(0,0,2700,950)`; detail okrajového tisku `crops/07_top_edge_text_close.png` `(700,340,2400,760)`. Značky zůstávají nečitelné. |
| `IMG_20261024_123643_109.jpg` | Širší, mírně rozostřený pohled na část PCB. | Prohlédnuta celá fotografie; samostatný výřez nevytvořen. |
| `IMG_20261024_123649_900.jpg` | Pohled na MCU a další osazené čipy na stejné straně. | Prohlédnuta celá fotografie; samostatný výřez nevytvořen. |
| `IMG_20261024_123702_298.jpg` | Detail osmivývodového čipu s označením `93C56 6`. | `crops/03_serial_memory_93c56.png` `(1650,650,2600,1420)`; kontext `crops/04_serial_memory_context.png` `(1100,220,3100,1520)`. |
| `IMG_20261024_123712_950.jpg` | Nízký boční pohled na součástky; pro tento audit nepřidal čitelné paměťové označení. | Prohlédnuta celá fotografie; samostatný výřez nevytvořen. |
| `IMG_20261024_123721_301.jpg` | Širší pohled na oblast desky, čipy a hranu PCB. | Celý záběr uložen jako `crops/06_board_area_and_no_socket_view.png` `(0,0,4608,2016)`; okrajový text `crops/08_left_edge_silkscreen.png` `(0,1050,950,2016)`, který neposkytuje spolehlivé číslo revize. |

## Souhrn hranic

Přímo viditelný externí paměťový prvek je malá 93C56 EEPROM. Hlavní procesor je označen jako ROMless SAK-C167SR-LM. V dodaných pohledech není jednoznačně vidět samostatná 128-KiB EPROM ani její patice; umístění externí programové paměti zůstává otevřené. Z těchto fotek samotných nelze vyřešit fyzické mapování vlastního dumpu ani vysvětlit jeho oblasti `FF`.
