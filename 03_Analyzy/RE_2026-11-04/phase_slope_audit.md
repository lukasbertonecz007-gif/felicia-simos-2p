# Nezávislý audit fázových koeficientů a CAPCOM selectorů

4. 11. 2026. Read-only ověření raw bajtů OK4326, AC4329 a own 5WP4326. Bez zápisu do dumpů nebo databáze. Dřívější přiřazení 36D0 jako čtvrtého stavu CC5 je chybné; hlavní reporty nebyly upravovány.

## Dva dispatchery a sousední tabulky

Ve všech třech BIN jsou raw vektory `0050: FA 00 BC 36` a `0054: FA 00 6C 35`. `0050` vede do `36BC`, které načte `F877`, přičte `80C2` a nepřímo skočí; `0054` vede do `356C`, které obdobně používá `F876 + 80BC`.

Raw little-endian slova při fyzickém mapování DPP2=6:

- `180BC–180C1`: `3580, 35C4, 3616` (tabulka CC5 pro F876=0/2/4).
- `180C2–180C7`: `36D0, 3714, 3766` (tabulka CC4 pro F877=0/2/4).

V raw disassemblaci OK4326 jsou přímé zápisy do F876 pouze 0 na inicializačních/obnovovacích cestách, 2 na `2B80/35BC`, a 4 na `360C`. Přímé zápisy do F877 jsou pouze 0, 2 na `32D2/370C`, a 4 na `375C`. Nenašel jsem zápis 6 do žádného z těchto selectorů. Proto se `36D0` může objevit při CC5 výpočtu `80BC+6`, ale sledované CC5 cesty hodnotu 6 nenastavují; tentýž word je zamýšlený první stav CC4 při `80C2+0`. Own BIN zachovává prolog36BC–36BF, ale následující36C0–36FF je FF blok, který přerušuje dispatcher i první stav; plná stavová interpretace proto používá OK/AC reference.

## F76E/F774 nemají jediný univerzální výpočet

Ve společné normalizační rodině raw instrukce násobí slotový byte faktorem `0x80/65536 = 1/512`. Pro CC5 je `A5=255−R6`; pro CC4 `A4=255−R7`:

```text
phase5 = floor((A5 × F7C0 + 256) / 512)
phase4 = floor((A4 × F7C0 + 256) / 512)
F76E = F776 − phase5       F774 = F77A − phase4
```

`F776/F77A` se podle větve nastaví na `round_half_up(F7C0/2)` nebo `F7C0 + round_half_up(F7C0/2)`; například `2CD8` versus `2772/28C6/2A5E/2BEE`, a CC4 protějšky `342A` versus `2EC4/3018/31B0/3340`. To mění základ/intercept, ne sklon této fáze. Po výpočtu může následovat saturace `F76C=max(0,F76E−R8)` nebo `F772=max(0,F774−R9)`. R8/R9 posouvají příslušný druhý compare bod; samy nemění sklon vypočteného `F76E/F774`. V některých cestách se dynamicky počítají z rozdílu `(F7E4 nebo F7E0)−F7C0`, násobeného F760, přičteného k F758 a omezeného na F75A…F75C. Jiné větve ukládají přímo F758/F75A/F75E nebo nulu.

Další větev CC5 na `2D48–2DA6` používá `F7E8`: základ `F776=round_half_up(F7E8×0xE000/65536)` (tj. `round_half_up(7×F7E8/8)`) a phase koeficient `F7E8×0x01F6/65536` (zaokrouhlená 32bitová aritmetika). Raw kroky `2D5A–2D68` čtou dolní slovo, posunou je o bit a přičtou carry do horního slova; jde o zaokrouhlení na nejbližší, nikoli obecné zaokrouhlení nahoru. CC4 protějšek `349C–34FA` používá `F7C8`, ukládá základ do F77A a výslednou fázi do F774. Koeficient 0x01F6 je 502, oproti 128 ve společné rodině.

**Doména a word wrap:** výše uvedená alt phase přesně odpovídá `round_half_up(P×A×502/65536) mod 65536`; akumulace vrací jen 16 bitů. Také `F776/F77A − phase` je 16bitové `SUB`, takže uložené `F76E/F774` je rozdíl modulo 65536. V `2D48–2DA6` a `349C–34FA` není před uložením výsledku vidět guard, který by dokazoval, že nezaokrouhlený phase výsledek je ≤65535 nebo že nepřekročí základ. `A=255−R6` / `255−R7` je byte 0…255; pro dostatečně velké P a A od přibližně 115 může phase převýšit `round(7P/8)` a obyčejné celočíselné odčítání by podteklo. Následné saturace tvoří `F76C/F772`, ne původní `F76E/F774`.

V rodině `0x80` samotný `round_half_up(A×D/512)` pro byte A a u16 D nepřekročí 32640. V `2CB8` je i základ `round_half_up(D/2)` a jeho následné odčítání bez wrapu. V příbuzných větvích s bází `D+round_half_up(D/2)` se ale báze ukládá do wordu; při neomezeném u16 D se může součet i konečný SUB zabalit. Proto jsou běžné algebraické zápisy přes celá čísla platné jen v rozsahu bez takového word wrapu; pro jinou doménu je přesný výsledek modulo 65536.

Rovnost timer-count sklonů mezi rodinami by vyžadovala `F7E8/F7C8 ≈ (128/502)×F7C0 ≈ 0.25498×F7C0`. Pokud se navíc hypoteticky F7C0 interpretuje jako 180°, odpovídající F7E8 je přibližně 45.896°; jde jen o kontrolní poměr, nikoli o doloženou jednotku či geometrii.

## Závěr a evidence

Lze uvést podmíněný sklon `F7C0/512` pro fázi ve větvi s koeficientem 0x80. Jediný globální sklon v timer counts nelze tvrdit napříč větví s F7E8/F7C8 a koeficientem 0x01F6; jiné základy mění intercept a R8/R9 posouvají druhý compare bod. Přímé fallback zápisy a následné guards/clamps mohou měnit výsledný výstup. Globální sklon v ° klikové hřídele navíc vyžaduje doloženou vazbu všech časových intervalů na jedinou referenci, jednotku a polohu zachycené hrany; zde doložena není.

Raw evidence: [`OK4326.disassembly.txt`](../RE_2026-10-22/disassembly/OK4326.disassembly.txt), adresy `0050/0054`, `02726–02DA6`, `02EA0–02F52`, `03190–03242`, `0331C–034FA`, `0356C–03764`; cílený přepis CAPCOM stavů: [`targeted_listing.tsv`](capture_state_probe/targeted_listing.tsv). DPP2=6 je nutná podmínka převodu `80BC/80C2` na fyzický offset `180BC/180C2`.

Doplňující [strojový audit](phase_families_checks.json) ověřil 65 536 hodnot základního výpočtu7P/8 a 1 048 576 lokálních případů dílčích součinů pro koeficienty128/502. Obsahuje proti-příklad k chybnému `ceil` (P=5: skutečně4, ceil5) i ukázku word-wrap pro neomezený vstup. Tyto vstupy slouží ověření instrukční matematiky, nejsou tvrzením o dosažitelném vadném stavu motoru. [Reprodukční skript](../../04_Skripty/verify_phase_families_2026_11_04.py).
