# FeliciaKlub · co lze ověřit u 136M

22. 12. 2026 · [Fórum](https://www.feliciaklub.cz/forum/) · [Dřívější rešerše technického rozcestníku](feliciaklub_rozcestnik.md) · [Testy výběru větví](forum_pokles_otacek.csv) · [Test polí diagnostiky](forum_korekce.json) · [Skript](../../04_Skripty/forum_136m_overeni.py)

## Rozsah hledání

Na 44 veřejných stránkách výpisů v sekcích [1,3 MPi](https://www.feliciaklub.cz/forum/viewforum.php?f=21), [diagnostika](https://www.feliciaklub.cz/forum/viewforum.php?f=83), [převodovky](https://www.feliciaklub.cz/forum/viewforum.php?f=24), [agregát](https://www.feliciaklub.cz/forum/viewforum.php?f=19) a [tuning](https://www.feliciaklub.cz/forum/viewforum.php?f=34) vyšlo po odebrání opakovaných ID včetně společných oznámení 1 238 různých témat. Na obsah jsem cíleně prohledal 34 vláken a několik dalších příspěvků z vyhledávání. Hlavní výrazy zahrnovaly 5WP, verze 70xx, G28, snímač otáček, výřezy, setrvačník, úvrať, oscilogram, předstih, volnoběh, klepání a skupiny diagnostiky. Jde o výběr veřejného obsahu. Ne všechny staré přílohy byly dostupné a text ve snímcích tyto filtry nezachytí.

## 1. Kde je rozlišovací zub

V [příspěvku 424032](https://www.feliciaklub.cz/forum/viewtopic.php?p=424032#p424032) je přímo uveden motor 136M. [Odpověď 424033](https://www.feliciaklub.cz/forum/viewtopic.php?p=424033#p424033) potvrzuje při HÚ pístů 1 a 4 orientaci výřezu se zubem k olejové vaně. Dřívější část téhož vlákna odkazuje na dílenskou příručku. Nezapočítávám ji jako druhé nezávislé měření. Podstatný je [tovární obrázek S13-0067 a odlišnost MPI od BMM](../RE_2026-11-04/primary_flywheel_geometry_135M_136M.md). [Diskuse o rozdílech setrvačníků](https://www.feliciaklub.cz/forum/viewtopic.php?t=13989) rovněž rozlišuje drážky.

V [jiném vlákně po generální opravě](https://www.feliciaklub.cz/forum/viewtopic.php?p=588003#p588003) autor popisuje vyřešení problému s nastartováním po opravě montáže otočené o 180°. Je to hlášení uživatele, bez oscilogramu. Popis se týká mechanické montáže. Dřívější hrubý odhad úhlu otočení ráčnou na jiném motoru tím nelze ověřit.

[Program v ustálené větvi](../RE_2026-12-17/G28_dvojice.md) přiřazuje souvislý výřez dvojici 1/4, přerušený dvojici 2/3. Orientace segmentu není úhel elektrické hrany. Z příspěvků nelze odvodit, že přechod na 5 V nastává v HÚ. Údaje 48° a 54° popisují možné šířky sledovaného úseku. V prověřených příspěvcích jsem nenašel nezávislý záznam G28 spolu s fyzickou HÚ pro 136M/AMH.

**Oprava kontroly CC5.** Původní příklad používal F872 jako nosič číselného testu. V ustáleném pořadí jde F872 do R7/CC4. Pro CC5 se R2 po inicializaci zvýší na F873 a hodnota jde do R6. Opravený [test 1 024 případů](kontrola_vykladu_12.md) čte F873 ze správného výpočtu. Všechny číselné řádky zůstaly při stejném povelu a neutrální korekci shodné. Změnila se hlavička CSV. Otisk SHA-256 samotných datových řádků v obou případech je `e53c6d5be326dc6232b933a8e8aaf57d23ed8c3cbcf572b5e730289d9793fd66`.

## 2. Rozdíly při návratu k volnoběhu

[Diskusi začal majitel 50kW MPI z roku 1998](https://www.feliciaklub.cz/forum/viewtopic.php?p=588819#p588819). [Jiný účastník, příspěvek 588826](https://www.feliciaklub.cz/forum/viewtopic.php?p=588826#p588826), uvádí zkušenost s 5WP4326 i 5WP4329. U 4326 popsal klidnější volnoběh po zpomalování a vyšší spotřebu. Nejsou doloženy kontrolované podmínky, přesné verze softwaru, adaptace ani měřicí protokol. Nelze z toho předpovědět spotřebu, určit příčinu kolísání ani garantovat záměnnost kusů.

Přehrál jsem dvě oddělené části programu na 8 hodnotách otáček a 5 teplotách pro vlastní 4326, OK4326, AC4329, 50.TUN a V3. Všech 200 kombinací zahrnuje tři volby korekce zážehu. Použité úseky se v neúplném vlastním čtení shodují s úplnou 4326. Vstupy jsou zadané. Skutečné zařazení větve na vozidle se tím nedokazuje.

| Model při 1 400 ot/min a E253 = 196 (99 °C) | 4326 / 7014 | 4329 / 7016 |
|---|---:|---:|
| Dílčí požadavek klapky po 8F9A, interní slovo dělené 256 | 54 | 50 |
| Člen 11570 do povelu zážehu při FD42.5=0 a FD42.2=0 | −43 | −55 |
| Člen 1156C při FD42.5=0, FD42.2=1 a FD18.12=0 | −114 | −114 |
| Člen 11568 při FD42.5=0, FD42.2=1 a FD18.12=1 | −114 | −114 |

První řádek používá 156FC a 8F1E při nulovém FD18. Zahrnuje 10E64 a 1151A. Zbývající řádky začínají až na 86B6 a porovnávají samostatný výběr na 86C2. U 11570 se zde čte 85 nebo 73 a odečítá se 128. Rozdíl 12 je v interních krocích před dalšími korekcemi. Nejde o stupně, o konečný povel ani o naměřenou rychlost poklesu otáček. Řádky se nesčítají. [Další podmínky odpojení paliva](../RE_2026-12-04/audit_odpojeni_a_navrat_vstriku.md) · [Samostatné rozdíly v mezích adaptací](adaptace_7014_7016.md)

## 3. Proč nestačí jediná skupina diagnostiky

[Dotaz k 011 a 016.4 při jízdě do kopce](https://www.feliciaklub.cz/forum/viewtopic.php?p=541780#p541780) zmiňuje nulu v 011.2 a záporné CF ve čtvrtém poli 016. Neznáme přesnou verzi vozu a nepřenášíme jeho hodnoty do našeho záznamu. Nulu v 011.2 vysvětluje už [audit rozlišení](adaptace_7014_7016.md) na všech 189 povolených hodnotách.

| Pole | Hlášený zdroj | Příklad raw | Model české 409.1 |
|---|---|---:|---:|
| 015.3 i 018.3 | E2E9 → F6A2 | 128 | 0 CF |
| 015.4 | E2EC → F6A5 | 128 | 0 CF |
| 016.3 | E2EA → F6A3 | 128 | 0 CF |
| 016.4 | E2EB → F6A4 | 120 | −3,04 CF |

Jde o uměle zvolené vstupy pro ověření datových cest. Na všech pěti obrazech se stejnou sadou vstupů vychází neutrální 018.3 současně se zápornou 016.4. V autě se skupiny čtou postupně, takže ani totožný zdroj nezaručuje stejný vzorek v jiném okamžiku. CF nepřevádím na absolutní úhel kliky. Při dalším zaznamenávání všech čtyř korekcí dávají smysl 015 a 016, pro E2C5 navíc 018. Skupina 007 může odlišit stav plné zátěže. Přidání dalších skupin sníží frekvenci odečtů jednotlivých polí.

## 4. Další prověřené stopy

- [Blok 000, pole 5 až 7](https://www.feliciaklub.cz/forum/viewtopic.php?t=29014) se týká Bosch Mono-Motronic, neodpovídá našemu Simosu. [Vlákno o pomalém poklesu otáček](https://www.feliciaklub.cz/forum/viewtopic.php?t=10951) zmiňuje deset hodnot ve skupině 000, neprokazuje však jejich přesný převod u 7016.
- [Dotaz na parametry 1.3 MPI](https://www.feliciaklub.cz/forum/viewtopic.php?t=25660) odkazuje dál na [diskusi na TechWebu](https://www.skoda-techweb.cz/forum/viewtopic.php?t=22024). Ve veřejně dohledané části se mi nepodařilo ověřit kalibrační definici 7016 ani mechanickou referenci HÚ.
- [Zaznamenaný případ 047 906 030 N / 7016](https://www.feliciaklub.cz/forum/viewtopic.php?p=419448#p419448) podporuje výběr referenční verze podle diagnostiky. Neprokazuje shodu obsahu celého čipu ani výbavy.

**Stav 172/184 adres 4326.** Zpřesnily se podmínky porovnání a interpretace měření. Bez změny BINu, zásahu do auta nebo kontaktování účastníků fóra.

Kontrola z kořene projektu příkazy `python -B -X utf8 04_Skripty/forum_136m_overeni.py --check` a `python -B -X utf8 04_Skripty/kontrola_vykladu_12.py --check`.
