# Kontrola 12 otevřených adres a oprava větve 169F0

22. 12. 2026 · [Ověřovací skript](../../04_Skripty/kontrola_vykladu_12.py) · [Bajty, osy a výsledky](kontrola_12.json) · [1 024 výpočtů F76E](kontrola_F76E.csv) · [Původní audit dvanácti adres](../RE_2026-12-15/dalsi_overeni_12.md)

**Změna oproti minulému přehledu.** Opravena polarita podmínky selektoru 10E45 v inventáři a dvou navazujících rozborech. Při nenulových vstupech se výpočet spustí při FD18.15 = 0. Výsledek E3F7 ve zdejších obrazech zůstává nulový v obou případech. Z dvanácti otevřených adres žádná nově nesplňuje všechna původní kritéria. Stav 172/184 označuje doložené softwarové funkce za popsaných podmínek.

Podkladem byl předaný text druhého rozboru. V projektu jsem nenašel uvedené `deep_meaning.py` a `meaning_verify.py` ani jejich výstupy. Výsledky níže kontroluji z místních obrazů. Tvrzení, že nikde na internetu neexistuje jiný podklad, z výsledků hledání neplyne.

## 111BA a znaménko časování

Platí 16 × 16 u8, 104 až 239. Rozsah os je 448 až 5 856 ot/min a 14 až 104 kPa. 0,5 kPa je jednotka vstupu E258. Rozteče skutečných uzlů jsou větší a nejsou všechny stejné. Hodnota buňky se přes interpolaci, výběr režimu, korekce a omezení teprve může promítnout do výsledného povelu.

Označme `a` výsledný bajt po obou sčítáních s ořezem na `AD20–AD3C`. Zde sledujeme pozici 1 pro CC5. [Ověření pořadí všech čtyř pozic](../RE_2026-12-17/G28_dvojice.md)

| Místo | Co se děje | Příklad |
|---|---|---:|
| `AD40` | `B1 80` je CPLB RL4, tedy doplněk do 255 | 180 → 75 |
| `AD42` | Uložení do F873 | 75 |
| `3826`, `2656–2664` | R2 začíná na F872, před prvním čtením do R6 se zvýší na F873 | 75 |
| `2CE0–2CE4` nebo `2D70–2D74` | V registru R5 se provede `255 − R6` | 180 |

Proto výraz s `255 − R6` platí pro **uložený doplněk**. Pro povel před CPLB by použití stejného výrazu obrátilo směr. [Instrukce CPLB v příručce Infineon, PDF str. 75](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf#page=75)

- Větev `2CC0` počítá `round(D/2) − round(a×D/512)`.
- Větev `2D50` počítá `round(7P/8) − round(a×P×502/65536)`.
- Zaokrouhlení je s polovinou nahoru. Do F76E se ukládá spodních 16 bitů. Při P = 480 a a = 173 je rozdíl −216 a uložená hodnota 65 320. Z tohoto slova samotného se nesmí odvodit délka čekání.

Původní izolovaný test přiřadil R6 přímo bajt F872. Ten ve sledovaném ustáleném pořadí patří R7/CC4. Opravený test vytváří bajt F873 s neutrální korekcí E2EA a nulovým místním příspěvkem. Přehrává inicializaci R2 a krok ukazatele včetně čtení pomocí `advance_pointer`. Všech 1 024 číselných řádků CSV bylo po opravě porovnáno s původními a shoduje se po bajtech. Změnil se název sloupce. Shoda plyne z použití totožného testovacího povelu s neutrální korekcí. Za jízdy nemusí být korekce obou pozic stejné.

Nejde o simulaci celé fronty nebo skutečnou jiskru. Pro D = 7 500 a 1 875 a P = 480 a 2 000, vždy pro všech 256 povelů, odpovídají výrazy výše ve všech 1 024 testech. Výraz dosazující `255−a` místo `a` se neshoduje v žádném z nich.

| Povel před CPLB | Uloženo do F872 | F76E pro D = 7 500 | Pokud by se odečítal doplněk |
|---:|---:|---:|---:|
| 180 | 75 | 1 113 | 2 651 |
| 181 | 74 | 1 099 | 2 666 |

Vyšší povel zmenšuje offset v této větvi před dalšími mezemi. Při D odpovídajícím 180° je jmenovitá velikost posunu 0,3515625° na krok **výsledného povelu**. Při rozdílu 135 kroků je jmenovité rozpětí 47,4609375°. Obojí platí před kvantováním času. Změna jedné buňky nemusí změnit výsledný povel o jeden krok. Absolutní úhel zážehu z toho nelze určit. [Výstupní meze](../RE_2026-12-04/audit_zazeh_od_mapy_k_compare.md) · [Vztah 48°/54° k šířce, nikoli poloze](../RE_2026-12-17/hrany_a_horni_uvrat_136M.md)

`018.4` přenáší `min(64,(E2C5+17)>>2)` před dvěma dalšími korekcemi slotu. Jestliže **E2C5** leží mezi 104 a 239, vychází q = 30 až 64. Rozsah hodnot v tabulce automaticky neurčuje rozsah E2C5. [Český převod 409.1](../RE_2026-12-16/VAG_4091_Simos.md) sám nedodává mechanickou referenci.

## 10D24 a sousední 10E45

`16998` má před násobením větev `F674 < 3 → E251 = 0`. Pro vyšší vstupy platí omezený podíl s konstantami 3 600 a 3 900. Samotný dělitel nedokládá 3 900 impulzů na kilometr bez původu a časové základny F674. U 10D24 vrací všech pět buněk 18 do F690. Není prokázán volající této části ani další využití F690. Čtení **E251** v dalších funkcích není čtením **F690**. Cesta na `A176` zvyšuje cíl na 800 jen pro nenulové E251 i E24E, E0D0 pod 800 a FD18.15 = 0. [Schémata a hranice závěru o rychlosti](../RE_2026-12-16/prirucky_a_rychlost.md)

U následné rutiny se starý inventář i druhý rozbor shodně mýlily. `169F0` obsahuje `9A 0C 03 F0`. Podle [Infineon JNB, PDF str. 98](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf#page=98) se skáče při vypnutém bitu. Cíl je `169F4 + 2×3 = 169FA`. Při E002 = 3 000 a E251 = 60 bylo v modelu ověřeno následující chování.

| FD18.15 | Cesta | E3F7 |
|---|---|---:|
| 0 | `169FA` počítá vstup 50, `16A18` čte poslední buňku 10E4B | 0 |
| 1 | `169F4` uloží nulu přímo | 0 |

Nulové E002 nebo E251 výpočet přeskočí bez ohledu na bit. Test pokrývá obě hodnoty bitu a všechny čtyři kombinace vstupů nula/nenula. Sedm uzlů i sedm buněk je nulových a sloupce každého řádku 10F14 i 10F38 jsou shodné. Oprava podmínky nemění jejich výstup. Nejde o potvrzení přítomnosti snímače rychlosti.

## Další adresy

| Adresa | Výsledek kontroly | Co chybí nebo co je nutné upřesnit |
|---|---|---|
| 10D29 | E254 → E2CE, ověřeno 256 vstupů. Od hranic 30 / 51 / 81 °C přechází 0 → 70 → 160 → 211. | Nenašli jsme další použití E2CE. Nelze vyloučit všechna nepřímá čtení ani potvrdit nulový účinek. |
| 10D31 | Při FD12.0 = 0 a FD34.0 = 1 se při nulových F6E8 a FD30.0 uloží 4× výsledek. FD30.0 následně brání opakování. | Účinek mimo tuto blokaci nebyl prokázán. Sousední E0E4 na 96F8 testuje FD12.2, má jinou podmínku. |
| 10D71 | `151CE` při prahu −128 nedovolí sledované nastavení FD1A.2. Vynucený výběr 63 při FD1A.2 a FD16.11 vede po omezení na `max(63,E2C4−128)`. | Pro E2C4 = 239 vyjde 111. Závěr o pevném výsledku 63 neplatí. Ověřeno pro všech 256 hodnot. |
| 125DA | Stejný blokovaný příznak. `49CA` vybírá součet s E108, `48C8` přepočítává předchozí E10C a odečítá E10E. Na `45F0` se připočte také E100, se saturacemi. | Chybí sériový zdroj příznaku. Velikost proti třem sousedním tabulkám závisí na teplotě. |
| 10FA8 | U `7634` vyžadováno E01D > 255. Ani při hypotetickém dosažení `7642` nemůže E019 překročit 255. | Tato konkrétní cesta je neprůchodná. Záměr autora a vyloučení všech dalších změn stavu nejsou doložené. |
| 11406 | Při FD42.5 se přičte v−128 do R6. Při 2 885 ot/min je v=14, při 2 886 v=13, při 3 400 v=7 a při 4 000 v=0. | Rozdíl proti 11568/1156C roste postupně. Celých 14 kroků dosáhne až od 4 000 ot/min před dalšími mezemi. Jiný zdroj FD42.5 neprokázán. |
| 11514, 11488, 118F0, 10E76 | Šest nul v každé, podmíněné načtení při FD18.15=1. Běžné načtení volí jiné tabulky nebo konstanty. Testuje se všech 256 teplot s oběma stavy bitu. | Vstup s nastaveným bitem je v testu umělý. Nenulová 118F6 ani pracovní maska 50h samy nedokládají aktivaci u konkrétního auta nebo automatickou převodovku. |

Při FD22.4 = 0 se aktualizace FD1A.2 přeskakuje. Při vykonané aktualizaci a prahu 80h nemůže žádné s8(E24F) být menší než −128. To omezuje známý zápis, neprokazuje původ každého případného dřívějšího stavu. [Rozsah hledání dalších čtenářů](../RE_2026-12-04/audit_zbyvajici_cteni.md)

### Srovnání čtyř přídavků paliva před součtem

| E253 | 125AA | 125BA | 125CA | 125DA |
|---|---:|---:|---:|---:|
| 0–43 | 496 | 978 | 496 | 234 |
| 44–63 | 496 | 645 | 496 | 215 |
| 64–90 | 256 | 312 | 256 | 198 |
| 91–116 | 40 | 40 | 40 | 112 |
| 117–143 | 0 | 0 | 0 | 61 |
| 144–176 | 0 | 0 | 0 | 14 |
| 177–210 | 0 | 0 | 0 | 5 |
| 211–255 | 0 | 0 | 0 | 0 |

Ověřeno přehráním diskrétních rutin `1C4BA/1C53E` přes všech 256 teplot ve všech čtyřech úplných obrazech. **125DA je nejnižší ve třech pásmech a nejvyšší ve čtyřech** (od 20,25 °C do méně než 110,25 °C), pak jsou všechny nulové. Ve vozidle nebyl výběr 125DA doložen.

## Reprodukce a zdroje

Z kořene projektu `python -B -X utf8 04_Skripty/kontrola_vykladu_12.py --check`. Primární zdroje jsou OK4326, AC4329, 50.TUN z ověřené extrakce a V3. Vlastní neúplná 4326 je kontrolována samostatně. V použitých řezech se liší v `04A00–04A3F` a `04600–04607`, kde jsou ve vlastním obrazu FF. Výpočet výchozího E10E a konce sčítání vstřiku je proto referenční. Obě vlastní čtení 125DA a sledované řezy předstihu jsou zachované. Nejde o běh na fyzickém motoru.
