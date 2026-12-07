# Zážeh Simos 2P od výběru mapy k výstupům CC4 a CC5

4. 12. 2026. **76 ze 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové funkce.** Přibylo šest ověřených korekcí a mezí ve větvi zážehu. Výpočet umí určit relativní časy výstupních přechodů v počtech T1. Převod `111BA` na absolutní předstih před HÚ zůstává otevřený. [Inventura](../RE_2026-12-03/prehled_inventury.md) · [Raw instrukce, osy, obrazy a hraniční zkoušky](zazeh_od_mapy_k_compare_raw.json)

## Výběr mapy a korekce

`15038/15068` zařazuje do stejné fronty nejprve událost `11` a pak `12`. Přes `186AA` jde `11` na `15160`, které volá `4110`. Událost `12` jde přes `186AE` na `8390`. Výběr v `41EC–41FA` používá dolní tři bity FD16. Při hodnotě **1** je zdrojem `10FBE`, při **2** `10FB6` (otáčky E002 × teplota vody E253). Ostatní hodnoty vybírají `111BA` (otáčky E002 × absolutní MAP E258). Stav plného zatížení `FD16.10` se čte na `4266` pro samostatnou palivovou rampu E0FE. `42D2–42EA` omezuje výsledek lookupu na u8 do E2C4. `111BA` má 16 × 16 u8 buněk od 104 do 239. Její osy `10AF6` a `1081D` mají mezní uzly 448–5856 ot/min a 14–104 kPa. Konkrétní instrukce `4244–4260`, osy i hodnoty jsou zachované i ve vlastním obrazu. Vstup celé funkce a instrukce obou sousedních větví jsou ve vlastním čtení přerušené. [Původní audit FIFO a lookupu](../RE_2026-10-23/offline_next/map_111ba_consumers.md)

`839A` přečte E2C4 jako původní povel. Při běžném výběru `111BA` přičte na `84A8–84B4` **E2CC−128**. `83B2–84A2` a `84B6–873A` obsahují samostatné korekce podle režimu, např. `113C2/113C6`, `1191C`, `11570` nebo výběr `11568/1156C`. Na `8742–8756` proběhne ořez povelu do 0–255. Při `FD12.2=1` se ještě může přidat člen E2D7 z otáčkové odchylky, nebo se přes `87AA–87D4` použije horní mez `10FCE` podle IAT a MAP. Na `87DA` se ukládá `E1E4=R6<<8` v 16bitovém slově. Další zmapované korekční tabulky zůstávají částečné tam, kde chybí uzavřený provozní výběr a výsledný převod.

`8836` může převzít novou hodnotu E1E4 přímo do R9 přes `885C` nebo použít stavový přechod podle minulé E1E8 a režimu. Při `FD42.5=1` se používá přímá cesta, aniž by musely výsledek přebírat následné stavy `8872` a dále. Na vstupu do `8C26` označme `b=E2C4<<8` a `p=R9`. Z `8C28–8C7C` plyne

```text
E1EA = clamp(p − b + 32768, 0, 65535)
E1E8 = clamp(p, max(0, b − 32768), min(65535, b + 32767))
E2C5 = sat_u8((E1E8 >> 8) + (v113BA − 128))
```

`113BA` má všech osm hodnot 128 a v sériových obrazech posílá do E2C5 přesně horní byte E1E8. Tento stupeň tedy nemění výsledný povel E2C5. [Původní raw vazba E1E8 a E2C5](../RE_2026-11-03/angle_chain.md)

Příkladem alternativy před tímto ořezem je `8932–894E`. Při dosažení větve `8932` a obou nastavených `FD1A.2` a `FD16.11` se požadavek R9 nahradí `E2CD<<8`. E2CD pochází z `10D71` a ve všech čtyřech obrazech má hodnotu 63. Na `8C26` může i tento požadavek omezit výše uvedený interval. Přímý zapisovač `FD1A.2` na `151D4` je ve zkoumaných obrazech blokovaný prahovým testem `E24F<−128`. Proto je `10D71` stále částečná přes doložený výpočet a přesnou jednotku povelu. [Audit přímých a vícebitových zápisů](audit_kalibraci.md)

`87E2` volá `A352`. Na `A35E` výpočet slotů potřebuje `FD28.12=1`. V konfigurační cestě všech čtyř obrazů jej nastaví `5E44`, protože `ROM[1004D]=0x80`. Kód `ACF6–AD9A` pro slot `j` sytí jednotlivé součty v tomto pořadí:

```text
a_j = sat_u8(sat_u8(E2C5 + (E2E9[j] − 128)) + s8(local_trim_j))
F872[j] = F6A6[j] = 255 − a_j
```

`E2E9–E2EC` se současně používají jako stavy korekce při klepání. Znaménko a pořadí sytících součtů jsou doložené. Popisek vyčítací skupiny 015/016 sám nestačí na kalibraci stupňů pro celý řetězec. `AC0E–ACF6` používá místní korekce od F698–F69B, jejich běžný ROM loader na `5FB0–5FC8` čte nuly. Při dalších stavech může upravit některé nebo všechny sloty například položkou z `125A6`, její převod se zde dál neuzavírá. [Skupiny 015 a 016 a jejich datový tok](../RE_2026-11-04/diagnostic_retard_chain.md)

## Relativní čas výstupních přechodů

CC15 zachytává obě hrany proti T1, což nastavují `1707C–17080`. Úspěšná akvizice může na `06C6–06C8` povolit CC25. CC25 si na `2628–262C` zkopíruje `F7C4` do `F77E`. Je to poslední uložená capture značka, jejíž konkrétní vstupní hrana se mění se stavem. Posun zásobníku čtyř slotů je nepřímý: `3826` nastaví R2 na F872, `2656–2664` a `269C–26AA` ho inkrementují, po F875 vracejí na F872 a čtou slot do R6 nebo R7. `255−R6` nebo `255−R7` vrátí `a` z výpočtu výše. CC25 běží v T7 a naplánováním práce připravuje oba výstupy. Výstupní compare kanály CC5 a CC4 pracují s T1. [C167 CAPCOM a vektory](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf) · [Ustálené capture stavy](../RE_2026-11-04/capture_state_chain.md)

| Výpočet a větev | Druhý compare offset před dalšími bránami |
|---|---|
| `2CB8–2D16` pro CC5 a `340A–3468` pro CC4 | `round(D/2) − round(a×D/512)` modulo 65536, kde `D=F7C0` je dolní word naměřeného intervalu. Další větve stejné rodiny přidávají k základu ještě D. |
| `2D48–2DA6` pro CC5 a `349C–34FA` pro CC4 | `round(7×P/8) − round(a×P×502/65536)` modulo 65536. CC5 používá `P=F7E8`, CC4 `P=F7C8`. |

`round` v obou řádcích zaokrouhluje polovinu nahoru. Na `2D10–2D16` / `3462–3468` vzniká první offset odečtením šířkového termu R8/R9 se spodní mezí nula. `2D20–2D30` i `3472–3482` volí minimální odstup F75A při uloženém doplňku `<0x88`, jinak F75C. `35D2–35E0` / `3722–3730` pak podle potřeby posunou druhý termín na první compare čas plus tento odstup. Capture, čekání na compare, zmeškaný termín a opakování mají další větve. Napěťové křivky `11D88/11D98` tvoří základ šířkového výpočtu F758. `11E8C` mění odstup při povoleném opakování. [Přesné varianty a wrap](../RE_2026-11-04/phase_slope_audit.md) · [Časové jednotky napěťových křivek](../RE_2026-11-05/phase_pulse_domain.md)

Konkrétní lokální zkouška v první větvi: `D=7500` a zpracovaný slot `a=180` plánují druhý offset **1113 počtů T1** po referenci. Při `a=181` klesne na **1099**, tedy o 14 kroků dřív. To platí při pevném D a původní větvi před následným omezením. Změnu představuje jeden krok **zpracovaného slotu**, jehož vztah k jedné buňce `111BA` závisí na interpolaci, korekcích a saturaci. Pouze za předpokladu, že `D` v dané ustálené větvi fyzicky odpovídá 180°, činí nominální relativní sklon `180/512≈0,3516°` na krok slotu před kvantováním. Odhad 16 MHz/T1 4 µs je v souladu se sériovou diagnostickou škálou, ale zůstává nominální. [Odvození taktu a podmíněná úhlová hypotéza](../RE_2026-11-04/capture_state_chain.md)

### Výstupní kanály a HÚ

`0054→356C` vybírá CC5 podle F876 a `0050→36BC` vybírá CC4 podle F877. Tabulka `180BC` obsahuje pro CC5 stavy `3580/35C4/3616`. Sousední `180C2` obsahuje pro CC4 stavy `36D0/3714/3766`. Registrový compare `FE8A` ovládá P2.5 a `FE88` P2.4. V naplánované větvi MCU přepíná příslušný výstup nejdřív z vysoké úrovně dolů a potom nahoru. Když termín už minul, `35A2/35F8` a `36F2/3748` mohou provést odpovídající změnu softwarově. Schéma J361 přiřazuje vývod 71 dvojici 1/4 a vývod 78 dvojici 2/3. Mezi piny MCU a vývody konektoru chybí ověřená trasa a polarita koncového stupně. Tím shodně chybí důkaz, který z obou přechodů na MCU odpovídá zániku primárního proudu a jiskře. [Tovární schéma 31/5](../RE_2026-12-03/skoda-schema-31-5.png) · [Vazba na fyzické výstupy a meze](../RE_2026-12-03/absolutni_predstih.md)

Tovární příručka pro 135M/136M na str. 13-17 a 13-18 popisuje nastavení válce 1 do HÚ a orientaci výřezu setrvačníku k olejové vaně. K výkresu S13-0067 chybí úhlový kótovaný rozměr mezi snímačem a konkrétní hranou. Příručka Simos 2P na str. 28-3/28-5 potvrzuje umístění a vývody snímače, bez úhlové reference. Statický řetězec pracuje s rozdíly capture časů. Posun celého vzoru vůči mechanické HÚ by tyto rozdíly zachoval, ale změnil by úhel zážehu vůči HÚ. **Absolutní ° před HÚ vyžadují známou vazbu zachycené hrany na mechanickou HÚ a rozlišený zapalovací přechod.** [Tovární příručka motoru](../../02_Stazene_podklady/Skoda_Felicia_1_3L_Workshop_Manual_500.5202.pdf) · [Tovární příručka Simos 2P](../../02_Stazene_podklady/MPI_Simos_2P.pdf) · [Rozsah dohledaných primárních referencí](../RE_2026-11-04/primary_flywheel_geometry_135M_136M.md)

## Šest nově uzavřených tabulek

| Offset | Rozměr, výběr a ověřený účinek |
|---|---|
| **113BA** | Diskrétní 8×u8, osa `1086C`, E24E ×32 ot/min. `8C90–8CAC` přičte `v−128` k hornímu bytu E1E8. V příslušné větvi je přesný nulový příspěvek pro každý otáčkový bin. |
| **10FCE** | Diskrétní 8×8 u8, osy `1077E` E254 (teplota sání) a `10787` E258 (MAP). Při větvi `FD12.2=1` a `FD42.9=0` u `87AA` použije `87D0–87D4` `R6=min(R6,v)`. Výsledkem je horní mez v krocích povelu před `E1E4=R6<<8`. |
| **1137A** | Interpolovaná 8×4 u8, osy `10859` E24E a `10862` E253, výsledek má měřítko MAP po 0,5 kPa. V `A3C2–A3F0` požaduje `E2E2>=v` včetně rovnosti a `FD12.0/.1=0`. Jinak na `A424` smaže `FD1C.2`. E2E2 drží poslední tlak, dokud `abs(E258−E2E2)>=6` raw. V uzlech při E253=97 vychází mez 120 kPa a při E253=111/184/254 mez 58 kPa. Mezi nimi se počítá interpolace. |
| **11A40** | Interpolovaná 6×6 u8, osy `1096C` MAP a `10973` E24E. Pokud E2CA<128, `15240–1526A` zvolí tento lookup a změní `v` na `(-v)&255`. Pak používá stejnou váhu jako následující řádek. |
| **11A64** | Stejný formát a osy, `15274–15296` při E2CA>=128 s ponechaným `v`. Pro obě matice platí `E2CC=128+floor((v_eff−128)×abs(E2CA−128)/128)`. `8328` bere horní byte výpočtu, záporné zlomky se zaokrouhlí dolů. E2CC vstupuje po odečtení 128 do povelu přes `83B2` nebo `84A8`. Producent `1521A` je událost `16` z `186BE`. `150F8–15136` ji zařazuje do F83F při `F67F=0`. |
| **11A88** | Interpolovaná 8×8 u8, osy `1097A` E253 a `10983` E254. Událost `02` vede z `1866E` na `15584`. Při `E2CF=4` vybere word na `1822A` a volá větev `1593A`, kde výsledek jde přímo do E2CA. E2CA rozhoduje o volbě `11A40/11A64` a o váze odchylky se středem 128. Společný konec dispatch posune E2CF o jedna a po 4 vrátí na 0. |

## Který obraz dává který důkaz

- **Přímo ve vlastním 4326** jsou tabulky a osy `111BA`, obou alternativ a šesti nových korekcí, konkrétní `4244–4260`, kód `8390–8CB1`, `A352–ADAB`, obsazení front, zachycení na CC15 a výpočty `2CB8/2D48` pro CC5. Ve čtyřech obrazech jsou tyto části shodné. `111BA`, `10FB6` a `10FBE` mají ve všech čtyřech obrazech identická data.
- **Úplné reference** doplňují `4110–413F`, `4200–423F`, části plánovače CC4 mezi `30C0` a `34FF`, dále `35C0–35FF`, `36C0–36FF` a `37C0–37FF`. V těchto úsecích má vlastní obraz FF mezery. Výpočet potvrzuje OK4326 se shodou sledovaného kódu v AC4329 a 5WP4352. `11570` mění v AC4329 devět buněk, přestože `111BA` zůstává shodná. Pět dříve evidovaných tabulek klepání v 50.TUN dál má popsány samostatné změny, bez domýšleného převodu na absolutní úhel. [50.TUN a dříve doložené změny klepání](../RE_2026-11-05/50TUN_rozbor.md)
- **Pokrytí inventáře** zůstává 184 odlišných adres se známou strukturou. Tímto průchodem jsou nepřímo potvrzené dispečinky `180BC/180C2`, `1822A` a `186AA/186AE/186BE`. Mezi kalibracemi zůstává pět nepojmenovaných nenulových úseků (62 bajtů). Ani `10FB6`, `10FBE`, `11570`, ani `111BA` jsem nepočítal jako dokončené fyzikální mapy. [Mezery a nepřímé čtení](audit_kalibraci.md)

[Reprodukční skript](../../04_Skripty/verify_spark_command_chain_2026_12_04.py) ověřil 25 kódových a tabulkových rozsahů, 82 přímých kotev, 14 kalibračních objektů a lokální modely saturace, teplotní korekce a časových posunů.
