# Felicia 136M / AMH · hledání společného záznamu G28 a tlaku ve válci

18. 12. 2026 · [Předchozí přiřazení výřezů](../RE_2026-12-17/G28_dvojice.md) · [Odečet publikovaného signálu](../RE_2026-12-17/oscilogram_2008.md) · [Poloha rysek a odečty multimetru](../RE_2026-12-17/rysky_a_casovani_JMJM.md)

**V prověřených veřejných zdrojích jsem nenašel společný záznam G28 a tlaku konkrétního válce s doloženým motorem 136M nebo AMH.** Mechanická reference zůstává otevřená. Závěr se týká přístupných podkladů, nikoli všech existujících záznamů.

## Nejbližší nálezy

| Zdroj | Co se skutečně měřilo | Proč neudává hledaný úhel |
|---|---|---|
| [USB Autoscope, Felicia 1.3 z roku 1999](https://forum.injectorservice.com.ua/viewtopic.php?p=88386) | Autor uvádí test Px a samostatný záznam zapalování. Odkazuje na soubory ve formátu MWF. | Hned v úvodu výslovně identifikuje karburátorový motor. Rok ani objem nestačí k přiřazení 136M. Přílohy jsem nepoužil. |
| [VUT, snímek diagnostiky 6U](https://www.vut.cz/www_base/zav_prace_soubor_verejne.php?file_id=18935#page=18) | Shodné označení 047 906 030 N a SIMOS 2P 7014. Ve výpisu VAG-COM figurují G28 a kód 00513. | Je to výpis závad. Neobsahuje časovou stopu G28 s tlakovým kanálem. |
| [LANDI, 781.136M, 50 kW](https://www.drypa.com/files/Schematy%20do%20konkretnych%20modeli%20samochodow/LANDI/LIS%205.0%20PRO/felicia_13_98_5wp4_g_002.pdf) | Dokument uvádí správný kód motoru a Siemens 5WP4. Část o tlaku popisuje připojení k sacímu potrubí a regulátoru tlaku paliva. | Jde o montážní schéma. Údaj MAP je absolutní tlak v sání. |
| [Combustion Engines 1/2008, obr. 1, 4 a 5](https://www.combustion-engines.eu/pdf-117280-46474?filename=Computerized-diagnostic-f.pdf#page=3) | Na Felicii 1.3 MPI se Simosem 2P je zachycen signál otáček. Tlakové obrázky 4 a 5 ukazují MAP. | Jde o oddělené grafy a odlišnou veličinu. Obr. 1 je označen jako poruchový. Předchozí odečet rozestupu hran zůstává orientační. |
| [Felicia Combi GLX, studie startovacího proudu, tab. I](https://pdfs.semanticscholar.org/c9fd/a0dbd9b2c9668bed5c67de26d8cf49691891.pdf#page=2) | Felicia 1.3, výkon 50 kW, posuzování komprese podle odběru startéru. | Tabulka motoru uvádí SPI Bosch Mono-Motronic. Navíc proud startéru nedává přímo tlak konkrétního válce. |
| [Poradnik Serwisowy, obr. 127 a 128](https://www.scribd.com/document/554567133/Oscyloskop-cz1#page=56) | Dříve prověřený signál Hallova snímače při 800 ot/min a nákres kola. | Bez tlakové stopy a mechanické značky. Na stránce chybí kód motoru. |

## Databáze a meze pokrytí

- [ROTKEE, značka Škoda](https://rotkee.com/en/waveform-library?brand=198). V rozhraní bylo při kontrole u značky uvedeno 64 záznamů. Seznam modelů obsahoval Fabii, Octavii, Rapid, Roomster, Superb a Yeti. Felicia chyběla. V samostatné nabídce motorů nebylo AMH ani 136M. Kontrola proběhla i bez omezení na typ signálu.
- [FCD](https://www.fcd.eu/home) a [veřejný blog](https://www.fcd.eu/blog). Ve veřejně dohledatelných výsledcích se párový záznam neobjevil. Obsah účtů a neveřejné případy nejsou pokryty.
- [PicoScope Waveform Library](https://www.picoauto.com/library/picoscope-automotive-training/knowledge-base/reference-waveform-library). Výrobce pro plný přístup uvádí PicoScope 7 Automotive, připojený automobilový osciloskop a přihlašovací údaje k fóru. Interní obsah knihovny jsem neověřil.

Hledání zahrnulo označení 136M, 781.136M, AMH, 5WP4326, 047906030N, Simos 2P a jejich kombinace s G28, CKP, Px, WPS500X, TDC, HÚ, ДПКВ, ДД, ВМТ, GMP a PMS. Prošel jsem technické články, školy, fóra, katalogy záznamů i obrázkové výsledky. Záznamy jiných motorizací, měření tlaku paliva a pouhé testy relativní komprese se pro výpočet nepoužily.

## Jak posoudit případný budoucí nález

1. Identifikace konkrétního motoru a snímaného válce. Pro první a čtvrtý válec je v dosavadní větvi programu relevantní souvislý výřez, pro druhý a třetí výřez se zubem.
2. Společný časový základ pro oba kanály, čitelná časová stupnice, identifikovatelná polarita a dostatek hran pro rozpoznání výřezu. Dva samostatné obrázky bez známého společného spouštění nelze časově spojit.
3. Doložený způsob stanovení mechanické HÚ a režim měření. Při protáčení bez spalování může tlak dosáhnout vrcholu před geometrickou HÚ vlivem tepelných ztrát a dějů ve štěrbinách. [Linköping University, oddíl o určení úhlového posunu](https://www.vehicular.isy.liu.se/en/Publications/Lic/04_LIC_1104_MK.pdf#page=38) a [Internal Combustion Engine Indicating Measurements, obr. 9](https://www.repositorio.ufc.br/bitstream/riufc/61292/1/2012_capliv_avbueno.pdf#page=15) vysvětlují rozdíl. Nelze použít pevnou univerzální opravu. Při nerovnoměrném protáčení nelze automaticky převádět čas na úhel podle průměrných otáček.

**Dopad na inventář.** U tabulky `111BA` se nemění stav. Šířka výřezu kolem 48° zůstává oddělená od úhlu konkrétní hrany vůči HÚ. Předchozí dva příklady natočení byly matematickým důkazem nejednoznačnosti. Nepředstavují dvě jediné možné polohy motoru. [Inventář](../RE_2026-12-03/prehled_inventury.md) nadále uvádí 172 plně doložených softwarových funkcí a 12 částečně podložených z 184 identifikovaných adres.
