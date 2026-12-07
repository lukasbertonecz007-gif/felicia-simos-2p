# Selektory rychlosti a teploty sání a časovač F6E8

5. 12. 2026. **171 plně ověřených ze 184 identifikovaných adres.** U `10D24`, `10D29` a `10D31` jsou doložené osy, lookup a zápis výsledku. U všech tří chybí další funkční vazba potřebná k úplnému zařazení. [Inventura](../RE_2026-12-03/prehled_inventury.md) · [Bajty, časy, hashe a výsledky hledání](zbyvajici_cteni_raw.json) · [Reprodukční skript](../../04_Skripty/verify_remaining_calibration_reads_2026_12_05.py)

## 10D24, diskrétní lookup podle rychlosti

`10D24` má 5 buněk u8 a osu `1064C` s uzly **30, 70, 120, 160, 200 km/h** ve škále diagnostického bytu E251. `16998–169C0` připraví E251 z F674. Při F674<3 uloží nulu, jinak vezme celočíselný podíl `F674 × 3600 / ROM[10262]`, kde dělitel je 3900, a omezí výsledek na 0–255. `169C4–169D4` předá E251 do C4BA/C532. Jde o výběr dolního uzlu s krajním omezením. Ve všech čtyřech obrazech je pro každý vstup výsledek **18 raw**. `169D8` jej uloží beze změny do F690. `8DC4–8DC6` inicializuje stejný byte na **1**.

V žádném obrazu se nenašlo zakódované slovo cíle `6998` ani kandidát na relativní vstup do těla `16998–169DC`. Dvojice existujících far pointerů na `18626` a `186FA` cílí do samostatné rutiny `01:69E2`, která čte E251 a neprovádí lookup `10D24`. Čtení E251 jinde tedy samo o sobě nepodkládá volání `16998`. V prohlédnutých formách přístupu k F690 vycházejí pouze dva zápisy. Čtení sousedního **F691** pro monitor P8.4 je bajtové. **Chybí cesta do rutiny v sériovém provozu a čtenář F690, který by určil význam hodnoty 18.** [Programovaná role E251](audit_odpojeni_a_navrat_vstriku.md) · [Samostatné použití F691](audit_lambda_odvetrani_casovani.md)

## 10D29, diskrétní lookup podle teploty sání

`10D29` má 4 buňky u8 a osu `10657`. Raw uzly E254 **51, 104, 132, 172** odpovídají **−9,75 / 30 / 51 / 81 °C** podle `0,75 × raw − 48`. C4BA/C532 vybere dolní uzel, na přesné hranici nový uzel a mimo rozsah krajní. Buňky mají ve všech obrazech hodnoty **0 / 70 / 160 / 211**. `1598E` uloží vybraný byte do E2CE beze změny.

Událost `02` má pointer `1866E→01:5584`. Dispečer `15584` se také pětkrát volá při inicializaci na `8D6C–8D7C`. Při `E2CF=4` vybírá přes `1822A` větev `01:593A`. Na `1597A–1598E` se lookup provede bez další lokální brány. Společný konec `15992` provádí `SUBB E2CF,ONES`. Odečtení `0xFF` je v osmibitovém výsledku posun o +1, po 4 následuje 0. E2CC, E2CD a E2CF slouží vlastním výpočtům. Ověřená přímá čtení E2CD/E2CF mají šířku jednoho bajtu. **Chybí čtenář E2CE a tím i převod hodnoty na konkrétní korekci nebo režim.** [Diagnostický převod E254](teplotni_prevod.md) · [Dispečer události 02 a zpracování E2CA ze stejné fáze](audit_zazeh_od_mapy_k_compare.md)

## 10D31, blokace opětovného založení čítače

`10D31` má 4 interpolované buňky u8. C264/C3A8 používá E24E s uzly **38, 78, 100, 153** na ose `10652`, tedy **1216 / 2496 / 3200 / 4896 ot/min**. Mimo osu platí krajní hodnoty. Při každém průchodu přes `1751A→17580` s FD22.3=1 se v `96F8` vyhodnotí podmínky čítače:

- `9712/9716` při FD12.0=1 nebo FD34.0=0 vynuluje F6E8 a vymaže FD30.0. FD34.0 je stav zavřené klapky s vlastní hysterezí.
- Jinak `971A–973C` založí F6E8 jen při FD30.0=0 a F6E8=0. Uloží `4 × v`, kde v je interpolovaný u8 výstup. Při běžící hodnotě nebo nastaveném bitu pokračuje stejnou cestou od `9748`.
- `1784C` čte F6E8 nepřímo jako word s indexem 5 od F6DE. Při přechodu na nulu použije pointer `185D8→00:96F4`, který nastaví FD30.0. Samostatný reset `733E/7342` nuluje čítač i bit.

Dva základní kroky dávají 2500 počtů T8 na jeden krok banky. Při nominálních 4 µs/T8 je čas odpočtu **40 ms × v**. U vlastního 5WP4326, OK4326 a 5WP4352 jsou buňky **128/128/160/180** a časy na uzlech **5,12 / 5,12 / 6,40 / 7,20 s**. AC4329 má při stejné ose a kódu **88/96/120/135**, tedy **3,52 / 3,84 / 4,80 / 5,40 s**. Časy odpovídají pravidelně obslouženému časovači.

Ověřený test FD30.0 na `971A` pouze přeskočí založení F6E8. Výpočet následujících událostí od `9748` se rozhoduje podle E002 a E010. Kompletní vzorky bitových operací našly další shody na `10804` a `11D98` uvnitř dat. Neprokázal se ani přímý čtenář celého slova FD30. **Chybí spotřebitel FD30.0 mimo vlastní blokaci čítače.** [Časová základna](../RE_2026-11-04/software_timers.md) · [Dřívější kontrola dalších bitů FD30](../RE_2026-11-05/fd30_status_audit.md) · [Hystereze FD34.0](audit_navrat_plneho_zatizeni_a_davka.md)

## Doklad z dumpů a zbývající mezery

Vlastní 5WP4326 přímo obsahuje kontrolované osy, buňky, volající kód u `10D29/10D31`, tělo rutiny `10D24`, zápisy a pointery. Všech 17 porovnaných kódových a pointerových rozsahů je ve čtyřech obrazech identických. Přímý sken zahrnul částečný překryv word operandů se sledovanými byty, logické aliasy čtyř stránek a bitové operace s FD30.0. Jednoduchá lokální propagace v úplném OK4326 rozřešila 21 přístupů s vypočteným operandem bez průkazu dalšího spotřebitele nebo zásahu do pěti mezer. Trasování neznámých indexů, nepřímých volání a přepnutí datové stránky není tímto výsledkem vyčerpáno. Známé seznamy kopírování RAM a svázané diagnostické signály nevykazují F690, E2CE ani FD30. [Seznamy kopií](../RE_2026-11-04/ac_copy_lists.json) · [Diagnostické vazby](../RE_2026-11-03/diagnostic_bindings.json) · [Primární ISA pro formy adresování a bitové instrukce](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

| Otevřené adresy | Výsledek přezkumu a zbývající důkaz |
|---|---|
| `10D71`, `125DA` | `151D4` vyžaduje s8(E24F)<−128, protože ROM[`101E8`]=0x80 ve všech obrazech. `151D8` bit maže a `723C` jej vymaže maskou 0x0210. Další kandidáti na bitový zápis leží uvnitř instrukce nebo v datech. Nový aktivační zápis se nenašel. Zbýval by prokazatelný vícebitový či nepřímý zápis v jiné motorové cestě. |
| `10FA8`, `11406` | ROM[`1018F`]=255 a všech šest buněk `10FA8` je 255. Na `7634/7642` žádný u8 nesplní požadované ostré porovnání. Pro `11406` by byl potřeba jiný doložený aktivátor FD42.5. |
| `10E76`, `11488`, `11514`, `118F0` | Běžná inicializace s ROM[`1004D`]=0x80 vybírá FD18.15=0. Osy a nulové buňky alternativ jsou určené. Dalším podkladem by byla provozní konfigurace, která doloženě volí FD18.15=1. |
| `125A6` | Podmíněný příspěvek do fázového povelu je popsaný. ROM[`1004F`]=0x08 při běžné inicializaci nepovolí FD28.4. Chybí důkaz, že tento bit v sériové motorové cestě nabude 1. |
| `111BA` | Relativní fázový povel je doložený. K absolutním stupňům před HÚ chybí fyzická vazba zachycené hrany k HÚ a okamžik skutečné jiskry. |

Pět nepřiřazených úseků o celkové délce **62 B** je ve všech obrazech stejných. Jde o `10C48–10C4F`, `10D2D–10D30`, `10D79–10D86`, `10F5C–10F67` a `11DC8–11DDF`. Pokrytí zůstává na **220 voláních čtení hodnot** a **196 voláních os**. Známé lookupy sousedních tabulek končí na jejich deklarovaných hranicích, včetně čtyř buněk `10D29` před mezerou `10D2D`. Nový doložený čtenář žádného z úseků nepřibyl. Konkrétní další offline sonda je zpětně sledovat meze dynamických indexů u společných bází kolem `10D2D/10D79` a v kódu volnoběhu u `11DC8`. Tvar ani hodnoty samotných úseků účel neurčují. [Předchozí pokrytí a kontrola sousedů](audit_kalibraci.md) · [Rozbor absolutního předstihu](../RE_2026-12-03/absolutni_predstih.md)
