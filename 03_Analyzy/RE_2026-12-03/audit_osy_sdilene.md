# Tabulky se sdíleným indexem os

Přímé volání křivky nemusí mít vlastní přípravu osy. Pomocník `C532` čte byte na `base+F66F` a ignoruje F66E. `C54A` čte byte na `base+F670×F66F+F66E`. Volání čtecích pomocníků nemění uložené indexy, takže pozdější přístup může použít tutéž dvojici os. Na `A482–A496` se pro regulaci klepání nastaví první osa `106EB`, 16 uzlů podle E2E1, a druhá osa `1090A`, čtyři uzly podle E2E2. Jde o pracovní hodnoty odvozené z otáček a absolutního tlaku. Každá z těchto matic má 16 × 4 buněk u8.

| Tabulka | Callsite | Výběr F67E | Cíl |
|---|---|---|---|
| `115E8` | `A4DC/A530` | 1/3 | F805/F803 |
| `11628` | `A4B2/A506` | 0/2 | F804/F806 |
| `11668` | `A4E8/A53C` | 1/3 | F809/F807 |
| `116A8` | `A4BE/A512` | 0/2 | F808/F80A |
| `116F0` | `A57E/A5F6` | 0/2 | F81D/F81B |
| `11730` | `A5BA/A632` | 1/3 | F81E/F81C |
| `11770` | `A572/A5EA` | 0/2 | F819/F817 |
| `117B0` | `A5AE/A626` | 1/3 | F81A/F818 |

První skupina tvoří párové hodnoty. Pokud druhý byte nepřevyšuje první, podmíněná větev ho přepíše na první plus jedna. Dvojice kód nepřevádí přímo do stupňů. Hned po druhé skupině si jednotlivé cesty nastaví novou osu pro další tabulky `116E8` a `116EC`. Tím je vymezená hranice dědění indexů. Úplné role mezí a fyzikální jednotka výstupů čekají na další trasování. [Instrukce a přečtené hodnoty](inventar_kalibraci.json)

`10E54` používá šestnáctibodovou osu `106EB` přes C532 na `A688`. Všech šestnáct bajtů patří k hodnotám, protože počet je v deskriptoru osy. Prvních deset je 9 a posledních šest je 13. Výsledek se na `A68E` porovnává s absolutní hodnotou podepsaného E24F. Také `12590` ve volání `A82A` používá první osu `106EB`, připravenou na `A73C–A750` a ponechanou až k této větvi. Spotřebitel provede MOVBS, takže buňky jako 253 zde představují −3. Před finálním zápisem E2F0 následuje další korekce a násobení R9. [Rozbor regulace klepání v 50.TUN](../RE_2026-11-05/50TUN_rozbor.md)

Podobně si `C3A8` při čtení `11AE8` na `04BB8` vezme první index z osy `107BB`, která byla nastavena před čtením matice 120AC na `04BAE`. Křivka má deset hodnot u8. Po lookupu se výsledek zvětší 256krát a použije ke škálování výstupu matice. [Výpočet palivového násobitele G0](../RE_2026-11-04/fuel_factor_paths.md)

Podobná dělení větví jsou doložená i v dalších úsecích. `15868` připraví osu 10627 z E253 pro tři osmibodové křivky `10E4C/10CF8` a `10CF0` se zápisy E288 a E289. První index platí i pro matici 1214C, druhou osu z E000 kód připraví na 1589E. `1101E` čte první index připravený na 1581A a přenese výsledek do E283. Na `15930` matice `10DA0` používá první osu připravenou už na 15904 a druhou z E142, kterou nastaví 15928. Výstup ukládá do E15F.

`11580` volí osu 109FA podle E002 nebo E0D0 větvemi `9286/9294` a používá výškový signál E25A na druhé ose 108DF. `10D61` na `92D8` ponechává první osu a vytváří biasovaný člen E0BE. `11406`, `11568` a `1156C` čtou čtyři otáčkové uzly E002 z první osy 10B18 připravené na `86BE`. Příspěvek se odečtením 128 převede na korekci ve stavové větvi zážehu. Význam celé větve a fyzikální škála těchto korekcí zůstávají otevřené. [Osy a volající všech uvedených adres](inventar_kalibraci.json)

V palivové větvi se hodnota E100 na `45F0` sčítá s E10C před korekcí E0E6. Mapa `11182` škáluje dosavadní E100 při nezáporném výsledku testu na `5086`, mapa `11192` při záporném. Obě používají E24E a šestnáctibodovou osu 10803 z volání `507E`. C01E vrací `sign(x)×floor(abs(x)×v/256)`. Dílčí stavy E102 a E104 se v souvisejících větvích váží přes 11142/11152 a 11162/11172. Teplotní křivky 111A2/111AA/111B2 a 11AE0 čtou E253 z osy 10814. Do C106 se posílá hodnota lookupu posunutá doleva o sedm bitů a pomocník násobí s dělitelem 256. Při započtení znaménka a následných mezí je velikost příspěvku `floor(abs(x)×v/2)` před saturací. Hranice těchto lookupů i variantní callsites jsou v inventáři. [Palivový výpočet a stav E10C](audit_palivo.md)

Další skupina `117F0/11830/11870/118B0` používá E002 a E258 z přípravy na `BC50–BC64` bez přestavení os uvnitř čtyř větví. Po čtení C3DE následuje podle varianty násobení osmi nebo dvěma před voláním BEC8. U `11072/110B2/112C2` společná příprava E24E a E258 určuje osm krát osm buněk a výběr podmíněných násobitelů E287, E288 či E289. U `11E4C/123D8/123E8` je první osa odvozena z E120 a volající používají výsledek jako kladný nebo záporný krok interního stavu. Z předložených úseků jde přiřadit přírůstek, úbytek nebo místo zápisu. U konečného fyzikálního účinku zůstává stav částečný. [Čtyři obrazy, volání a podmínky](inventar_kalibraci.json)
