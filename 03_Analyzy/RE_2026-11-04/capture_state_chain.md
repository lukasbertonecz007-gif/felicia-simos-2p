# Zachytávání otáček: doložený startup, perioda a dva compare kanály

4. 11. 2026. Nový cílený výpis a kontrola originálních bajtů doplňují starší RPM/fázové reporty. Vše proběhlo offline. [Raw audit](capture_state_chain.json), [Ghidra výpis](capture_state_probe/targeted_listing.tsv), [neměnnost BINů a programové DB](capture_state_probe/verification.json).

## Inicializace CC15 má přímou cestu ze startupu

Předchozí hledání přímého volání `17060` minulo **začátek funkce na 1705E**. Celý řetězec je nyní ověřený:

```text
17D7E  DA015E70    CALLS 01:705E
1705E  9BC0        TRAP #60h
00180  FA004A0C    JMPS 00:0C4A
00C4A  C6087EF8    SCXT CP,#F87E
00C50  E6F00802    MOV R0,#0208
00C54  E105        MOVB RH2,#0
00C56  FC08        POP CP
00C58  FB88        RETI
                  návrat na 17060
1707C  1AACB0F0    BFLDH CCM3, data B0, mask F0
17080  E6CB7300    MOV CC15IC,#0073
```

TRAP má číslo 0x60 a vektor `4*0x60=0x180`; Ghidra operand zobrazuje už jako adresu vektoru. `CCM3` nastaví ACC15=1 (T1) a CCMOD15=011 (capture obou hran). `CC15IC=0x73` nastavuje také interrupt enable. Statická cesta z již doloženého startupu do konfigurace tedy **existuje**. Tento důkaz stále není záznam vyvolaného přerušení na motoru.

IRQ vektor `0x7C` vede na `0x0200`. Tam se přepne stejný register bank CP=F87E a přes `[R0]` se provede stavový handler. Inicializace R0=0208 tak propojuje startup s prvním capture stavem.

## Akvizice může povolit CC25 scheduler

Blok `0x06A0` není samostatná funkce s nutným přímým CALLS. Je uvnitř dekódované akviziční větve `0440–06D2`. Ta vyhodnocuje poměry zachycených intervalů; úspěšná větev nastaví `FD6E.2`. Na `06BA` se tento bit testuje. Při nastavení následuje `06C6 D180` (EXTR pro následující instrukci) a `06C8 0AB9C0C0`, tedy BFLDL do **ESFR F172/CC25IC**, mask C0/data C0. To nastaví IR i IE scheduleru CC25.

Je tím doložená podmíněná vstupní cesta i původ povolení; úspěch akvizice a konkrétní runtime stav nejsou tvrzené bez měření. Označení nízkých bitoff jako CC23 ve starém Perl výpisu se zde nepoužívá: bitoff37 patří do RAM FD6E.

## Ustálený capture cyklus a původ periody

Při platných vstupních stavech jsou v instrukcích následující přechody register-bank R0:

| Stav | Zápis dalšího R0 | Další stav | Hlavní účinek pro periodu |
|---|---|---|---|
| `06D6` | `07D4` | `07E2` | Aktualizuje F7F4, D=F7F4−F7F8; inkrementuje F87C modulo4 |
| `07E2` | `0866` | `0874` | Uloží krátký interval F7C8:F7CA |
| `0874` | `0972` | `0980` | Aktualizuje F7F8, D=F7F8−F7F4; inkrementuje F87C modulo4 |
| `0980` | `09F4` | `09FC` | Uloží interval F7D0:F7D2 |
| `09FC` | `0A70` | `0A78` | Uloží interval F7D4:F7D6 |
| `0A78` | `0BFC` | `06D6` | Uloží interval F7D8:F7DA a ověřuje synchronizační vzor |

`D=(F7C2<<16)|F7C0`. Oba běžné zápisy D tedy odečítají **časové značky hlavních stavů 06D6 a 0874**, nikoli poslední dvě libovolné hrany. Jeden úsek obchází dva capture přechody a druhý čtyři. Šest stavů proto nelze vydávat za šest stejně rozmístěných zubů. Přechody mají podmínky a chybové větve; uvedený cyklus není bezpodmínečný.

Akvizice naproti tomu na `061C–0636` odhaduje počáteční D jako 45násobek součtu dvou dříve zachycených intervalů. Zápisy přes multiplier33 inicializují jiné intervaly. Tyto konstanty jsou programové poměry, samy neurčují stupně ani přesnou geometrii kola.

Vlastní/OK/AC obrazy mají celý úsek `0200–0C59` shodný. Audit obsahuje **72 společných raw kotev**, 4 porovnání dispatcherů v úplných referencích a 48 případů SUB/SUBC přes hranice 16/32bit časovače. Jsou to kontroly místního výpočtu a bajtů, nikoli emulace motoru.

## CC5 a CC4 mají dvě sousední tříslovné tabulky

V předchozím reportu bylo čtvrté slovo od `180BC` nesprávně zařazené jako další stav CC5. Rozlišení dispatcherů a selektorů ukazuje:

| Kanál | IRQ vector / dispatcher | Selector | Tabulka při DPP2=6 | Definované stavy 0/2/4 |
|---|---|---|---|---|
| CC5 / P2.5 | `0054 → 356C` | F876 | `180BC–180C1` | 3580,35C4,3616 |
| CC4 / P2.4 | `0050 → 36BC` | F877 | `180C2–180C7` | 36D0,3714,3766 |

CC5 používá compare registr FE8A a časové parametry F76C/F76E. CC4 používá FE88 a F772/F774. Oba přičítají F77E a porovnávají s T1. `36D0` je tedy začátek stavové větve **CC4**, nikoli čtvrtý definovaný stav CC5. Samotné přetečení indexu nebo poškození RAM se tím nevylučuje; tabulka popisuje zamýšlené dekódované stavy.

Podmíněné hlavní mapové/capture cesty se tak vztahují k dvěma compare kanálům. Konkrétní kabel a akční člen na těchto pinech nejsou z tohoto kódu elektricky přiřazené. Úplné handler větve se ověřují v OK/AC; vlastní čtení obsahuje dříve popsané FF bloky v těchto oblastech.

## Co z toho plyne pro nominální jednotky

Při T1/64 a nominálním 8MHz krystalu mají povolené frekvenční hypotézy následující důsledky:

| CPU hypotéza | T1 krok | 256 kroků, pokud E0E8 používá přímo T1 počty |
|---:|---:|---:|
| 8 MHz | 8 µs | 2,048 ms |
| 12 MHz | 5,333… µs | 1,365… ms |
| **16 MHz** | **4 µs** | **1,024 ms** |
| 20 MHz | 3,2 µs | 0,8192 ms |
| 24 MHz | 2,666… µs | 0,6827… ms |

Diagnostická konvence skupiny000 uvádí přibližně 1,02 ms na krok horního bajtu E0E8. Spolu s T1/64 to **silně podporuje zamýšlené nominální 4 µs a 16 MHz** mezi těmito režimy. Nejde o elektrické přečtení CLKCFG a zaokrouhlený manuál se nepovažuje za přesné měření oscilátoru.

Za těchto nominálních předpokladů dává určená RPM rovnice `RPM≈7 500 000/D` úhel D=180°. V samotné větvi `2CB8` by pak přírůstek zpracovaného A o1 odpovídal přibližně **180/512=0,3515625°** posunu před dalšími limity. To je **podmíněné relativní měřítko této větve**, nikoli potvrzený globální převod ROM111BA na ° před HÚ. Jiné fázové větve používají jiné změřené intervaly a koeficienty. Absolutní poloha zachycené hrany vůči HÚ a vazba z ROM přes všechny režimy se dále ověřují.

## Reprodukce

- [Raw/model verifier](../../04_Skripty/verify_capture_state_chain_2026_11_04.py)
- [Read-only runner](../../04_Skripty/probe_capture_states_2026_11_04.py)
- [Příkaz sondy](capture_state_probe/command.json), [status a seed výsledky](capture_state_probe/seed_status.tsv)
- Primární instrukční formáty a CAPCOM: [C166 ISA](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf), [C167CR/SR UM](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf).
