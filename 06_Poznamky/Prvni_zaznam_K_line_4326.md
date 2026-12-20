# První záznam K-line · Felicia 1.3 MPI, 5WP4326

**[Pro měření jedním tlačítkem použij nový postup FeliciaDiag](../09_Diagnostika_C3/SBER.md).** Níže je starší postup s ruční volbou skupin.

[Felicia Log C3 · postup a zapojení](../09_Diagnostika_C3/README.md) · [Výsledek zkoušek bez auta](../09_Diagnostika_C3/OVERENI.md). Nová aplikace pro živá data očekává vlastní měřicí firmware v převodníku. Samotný režim ukázky jde spustit bez ESP32. Původní diagnostika má odlišné příkazy.

**Cílem první návštěvy je ověřit spojení a uložit čitelný záznam ze zahřátého motoru.** K tomuto kroku stačí stojící auto. V4 zůstává v simulátoru.

## 1. Připravit záznam

- [ ] Na počítači, který bude u auta, ověřit typ adaptéru, ovladač a přiřazený port. Pokud stávající diagnostika umí export, použít nejdřív ji. [Projektový převodník](../docs/diagnostika-4091.html) umí zpracovat uložené bajty. Připojení k autu sám neprovádí.
- [ ] Poznamenat skutečně osazený čip, palivo a provedení sání. Pokud verzi neznáme, označit ji jako neznámou. Poslední [ověřený zápis V3](../07_Testy_programatoru/5WP4326_WOT_V3/OVERENI.md) nedokládá, který čip je dnes v autě.
- [ ] Na adrese 01 přečíst identifikaci motorové jednotky a paměť závad. Uložit původní výpis. Bez mazání chyb, základního nastavení, adaptací nebo testů akčních členů.

## 2. První měření na místě

U bezpečně odstaveného auta venku nechat zahřátý motor na volnoběhu. Jako první krátký test stačí přibližně 30 sekund na skupinu. Délka je návrh pro kontrolu záznamu. Zaznamenat čas a číslo skupiny u každého vzorku, hodnoty i jednotky a při dostupnosti také surové bajty.

| Pořadí | Skupina | Co z ní zjistíme |
|---|---|---|
| 1 | 005 | Napětí a teploty vody a sání. U sportovního filtru nás zajímá zejména teplota sání. |
| 2 | 004 | Otáčky a diagnostická doba vstřiku. Tlak počítat jen při ověřeném převodu. |
| 3 | 007 | Úhel klapky a stav motoru. Při volnoběhu nečekáme příznak plné zátěže. |
| 4 | 011 a 012 | Naučené korekce, aktivita regulace směsi a signál sondy. |

[Přehled Škoda, str. 01-21 až 01-23](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf#page=27) · [Ověřené převody 409.1](../03_Analyzy/RE_2026-12-16/VAG_4091_Simos.md). U původních odpovědí F4 zachovat také hlavičku 02 pro danou skupinu, pokud ji program nabízí. Obecný údaj mg/H ve druhém poli skupiny 004 nezaměňovat za kPa.

## 3. Rozhodnutí podle výsledku

- **Chybí vzorky, nesedí jednotky nebo má motor závadu.** Nejprve vyřešit konkrétní problém. Pokud stávající software neumí uložit použitelné hodnoty, navázat vlastním záznamníkem pro ověřený adaptér.
- **Záznam dává smysl.** Porovnat skutečné otáčky, tlak, úhel klapky, teploty a adaptace s podmínkami simulace. Pro další záznam při běžné jízdě použít 004 a 007, zvlášť pak 015 a 016 pro zásahy regulace klepání. Ovládání počítače svěřit spolujezdci. [Ross-Tech o četnosti vzorkování](https://www.register.ross-tech.com/vcds/tour/m-blocks.php) a [ukládání CSV](https://register.ross-tech.com/vcds-lite/manual/datalogging.html).
- **Vyhodnocení V3.** Srovnávat se sérií jen při známých verzích, obdobných otáčkách, tlaku, palivu a teplotách. Jediný záznam poslouží jako výchozí stav. Pro přesné ověření směsi při plné zátěži je potřeba [širokopásmové měření](https://support.haltech.com/portal/en/kb/articles/wideband-o2-sensors-explained). Pro posouzení změny zážehu chybí nezávislá reference HÚ, kontrola klepání a opakovatelné měření momentu.

[Výsledky V4 a omezení diagnostické skupiny 018](../03_Analyzy/RE_2026-12-19/virtualni_V4/V4.md)
