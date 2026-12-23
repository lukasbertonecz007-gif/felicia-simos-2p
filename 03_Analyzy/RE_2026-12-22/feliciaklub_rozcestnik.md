# Feliciaklub · co pomáhá pro 136M, rok 2000

22. 12. 2026 · [Zadaný rozcestník](https://www.feliciaklub.cz/?id=typy) · [Přehled motorů 1,3](https://www.feliciaklub.cz/typy-motory-13.html) · [Výsledek kontroly v obrazech](feliciaklub_098.json) · [Ověřovací skript](../../04_Skripty/feliciaklub_stav_098.py)

## Kterou verzi programu porovnávat

[Klubový příspěvek o verzích z roku 2000](https://www.feliciaklub.cz/forum/viewtopic.php?p=607811#p607811) zmiňuje jednotku 5WP4329 pro 50 kW. [Jiný veřejný výpis diagnostiky](https://www.feliciaklub.cz/forum/viewtopic.php?p=419448#p419448) ukazuje dvojici 047 906 030 N a SIMOS 2P 7016. Nejde o jeden vůz se současně doloženým štítkem i čtením čipu. Rozlišení doplňuje [tabulka na JMJM](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-siemens-simos2p.php), která pro 136M řadí 4326/7014 do konce roku 1999 a 4329/7016 orientačně od ledna 2000. Sám autor upozorňuje na překryvy a význam štítku.

**Pro model auta hlásícího 7016 má přednost 4329/7016.** Označení AC4329 v archivu popisuje původ konkrétního souboru. Číslo 7016 samo neurčuje výbavu. Z rozdílů 4326/4329 nelze izolovat následky samotné klimatizace. [Shoda s novým čtením](../RE_2026-10-23/NOVE_CTENI_VYSLEDEK.md) · [Rozdíly kalibrací](adaptace_7014_7016.md)

- Ve všech místních obrazech je na `18014` řetězec 047906030N. Text na `18000` rozlišuje 5WP a `1007F` číslo programu. 50.TUN má kombinaci 4352/7014. JMJM u 4352 uvádí 7012, [starší servisní přehled](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf) u raného 030 N uvádí 7006 bez přiřazení konkrétního 5WP. Identifikátory upraveného souboru samy nedokládají původní sériovou kombinaci.
- [135M](https://www.feliciaklub.cz/typy-motory-13-135m.html) je příbuzná MPI 40 kW. Má odlišný kompresní poměr i časování rozvodu oproti [136M](https://www.feliciaklub.cz/typy-motory-13-136m.html). Jako další srovnávací obraz pro hledání různých prahů je vodítkem 047 906 030 M / 5WP4327 / 7015. Nelze předem slíbit shodu adres ani aktivaci nepoužívaných větví. Starší 136B 50 kW je podle klubového přehledu BMM.

## Skupina 098 a význam 0100

[Klubový návod pro klapku](https://www.feliciaklub.cz/navody/nastaveni-skrtich-klapek.html) spojuje odchylku od 4,29 a 3,98 V se znečištěním. [Dílenská příručka Simos 2P, str. 48 PDF](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf#page=48) uvádí tyto hodnoty jako příklad displeje, požaduje pohyb obou údajů během přizpůsobení a po dokončení stav 0100 / 00. [Význam bitů, str. 31 PDF](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf#page=31). Z rozdílu jedné setiny voltu nelze vyvodit stav klapky.

Skript kontroluje následující místa ve vlastním čtení 4326, OK4326, AC4329, 50.TUN i místní V3. Všechny uvedené instrukční kotvy i hlavička 18499 souhlasí. Jde o výpočet nad uloženými daty, bez provedení základního nastavení.

| Pole | Co posílá 7016 podle kódu |
|---|---|
| 098.1 a 098.2 | `19930–19948` použije spodních 10 bitů F7AC a F7A4 a každý posune doprava o dva. Výstupem jsou dva samostatné bajty. |
| 098.3 | `1994C` volá `1A7BE`. Bity od nejnižšího vyjadřují negaci FD34.0, FD00.12, nulové E044 a FD1A.4. Stejnou funkci volají i 009.2 a 021.1. |
| 098.4 | `19954–19970` tvoří bit 0 negací FD02.8 a bit 1 z FD1A.4. |
| 007.4 | `19C44` volá jinou rutinu `1A796`. Hodnota 0100 zde znamená volnoběh. Nedokládá výsledek přizpůsobení. |

Pro 098.3 = 0100 a 098.4 = 00 vyšla z 32 kombinací přesně jedna. FD34.0 = 1, FD00.12 = 0, E044 = 0, FD1A.4 = 0, FD02.8 = 1. Jde o význam hodnot při daném čtení. Samotné nulové hlášení průběhu ještě nedokazuje, že právě proběhla adaptace.

V [místním modelu české 409.1](../RE_2026-12-16/VAG_4091_Simos.md) má typ 85h a parametr 5 krok 5/256 V. Při zobrazení na dvě desetinná místa je 204 → 3,98 V, 219 → 4,28 V a 220 → 4,30 V. Ze všech 256 vstupů se v tomto konkrétním převodu ani jednou neobjeví 4,29 V. Přístroj V.A.G 1552 v příručce může používat jiné zobrazení. Ověření nevyžaduje zápis, reset ani zásah do auta.

## Co doplňuje katalog a fórum

- [G28 047 907 319 A](https://www.feliciaklub.cz/autodily/dil-047907319A) je v klubovém katalogu společný pro obě 1,3 MPI. [Řemenice 047 105 253 D](https://www.feliciaklub.cz/autodily/dil-047105253D) je vedená od 8/97 a [skříň spojky 002 301 073 D](https://www.feliciaklub.cz/autodily/dil-002301073D) od 7/97. Jsou to identifikátory pro případné hledání výkresu a ověření konkrétních dílů. Katalog vytvářejí členové klubu. Nejde o měření dílů v autě.
- Pro rozlišení dalších podkladů katalog uvádí [modul zapalování 047 905 104](https://www.feliciaklub.cz/autodily/dil-047905104), [vstřikovací ventil 047 906 031](https://www.feliciaklub.cz/autodily/dil-047906031) a [snímač klepání 047 905 377](https://www.feliciaklub.cz/autodily/dil-047905377). Čísla neurčují zpoždění jiskry, průtok nebo kalibraci prahu.
- [Návod pro palubní počítač](https://www.feliciaklub.cz/navody/palubni-pocitac-2.html) a [vlákno TC-6](https://www.feliciaklub.cz/forum/viewtopic.php?t=921) popisují přidané čidlo u tachometru. To nedokládá propojení s motorovou jednotkou, spuštění 16998 ani čtenáře F690 po 10D24.
- [Vlákno o volnoběhu](https://www.feliciaklub.cz/forum/viewtopic.php?t=16076) zmiňuje T52/18 u J301 a T52/10 u J229. Dvojice odpovídá [dříve prověřeným schématům](../RE_2026-12-16/prirucky_a_rychlost.md). V diskusi se rozcházejí tvrzení o zapojení. Nepřevádím je na návod ani jednoznačné přiřazení bitu FD18.15.

V prověřených veřejných podkladech jsem nenašel společný oscilogram s mechanickou HÚ ani kótování mezi klikou a elektrickou hranou G28 pro 136M. [Časování ventilů](feliciaklub_136M.md) tuto vazbu nedodává. **Inventář zůstává na 172/184 adresách 4326.**

Kontrolu lze zopakovat z kořene projektu příkazem `python -B -X utf8 04_Skripty/feliciaklub_stav_098.py --check`.
