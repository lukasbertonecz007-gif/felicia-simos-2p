# E0E8 je příspěvek v počtech časovače T1

4. 11. 2026. Nový důkaz doplňuje diagnostické označení doby vstřiku přímou vazbou na hardware compare registry. [36 raw kontrol ve třech obrazech](injection_timer_domain.json), [reprodukční skript](../../04_Skripty/verify_injection_timer_domain_2026_11_04.py). BINy se nezměnily, hardware nebyl použit.

## Přímý producent časovacího parametru

Zachované instrukce ve vlastním/OK/AC obrazu:

```text
46A4 F6F4E8E0    MOV E0E8,R4
46A8 F0C4        MOV R12,R4
46AA F2FD46F7    MOV R13,F746
46AE DA016ABF    CALLS 01:BF6A
46B2 F6F442F7    MOV F742,R4
```

BF6A provádí `min(65535,u16(a)+u16(b))`. Mezi E0E8 a F742 není násobení, dělení ani posun. Přesně tedy `F742=sat_u16(E0E8+F746)` v této větvi.

## Přímý spotřebitel v CC3 a CC0

CC3 stavová větev obsahuje:

```text
204A F2F242F7    MOV R2,F742
204E 2D1E        při nule přeskoč aktualizaci
2054 9A3505D0    pokud FD6A.13=0, přeskoč další sčítání
2058 02F256F7    ADD R2,F756
205C 9D02        pokud bez přetečení, pokračuj
205E E6F2FFFF    MOV R2,#FFFF
...
2068 02F252FE    ADD R2,T1       ; T1=FE52
206C F6F286FE    MOV CC3,R2      ; CC3=FE86
```

Před touto větví jsou stavové brány FD68.0/.1/.3/.5. Pokud je cesta otevřená, hodnota F742 (případně s dalším saturačním součtem F756) se **bez přepočtu přičítá k aktuálnímu T1**. Druhá ověřená cesta od `2288` dělá totéž pro CC0: `22A6 ADD R2,T1`, `22AA MOV CC0,R2` (FE80).

Při neaktivních saturacích tedy zvýšení E0E8 o1 posune tento vypočtený compare cíl o **jeden počet T1**, modulo 16bit čítač. To je důkaz časovačové domény E0E8 nezávislý na měření frekvence CPU. Celý původní producer má ve vlastním dumpu FF mezery, ale výše uvedené konkrétní kotvy a obě consumer větve jsou ve vlastním čtení zachované.

## Co je tím uzavřené

- E0E8 není pouze libovolný byte převáděný diagnostickým přístrojem: přispívá přímo do časování v počtech T1.
- Při T1 kroku4 µs přispívá jeden raw krok E0E8 čtyřmi mikrosekundami do této větve před limity a dalšími korekcemi.
- Saturační součty, vynechání větve, pozdní compare recovery a jiné stavy mohou změnit skutečný výsledný pulz. Nejde o přímé měření vstřikovače.

## Přesná normalizace napěťové tabulky 11052

Dva ověřené producenty `43DE–43F9` a `7C54–7C6F` načítají E252 jako napěťový vstup osy105EC, interpolují u8 tabulku11052 a vytvoří `F746 = v << 3`. Výsledek se výše uvedenou cestou přičítá k E0E8 a pokračuje do compare počtů T1. Role tabulky je tedy **napěťový přídavek do vstřikovacího časování**, s přesnou normalizací **8 počtů T1 na jeden raw krok výsledku lookupu**.

| Napětí | Raw uzel tabulky | Přídavek v T1 počtech | Pouze nominálně při4 µs/count |
|---:|---:|---:|---:|
| 4,9 V | 191 | 1528 | 6,112 ms |
| 6,3 V | 89 | 712 | 2,848 ms |
| 7,7 V | 57 | 456 | 1,824 ms |
| 9,2 V | 40 | 320 | 1,280 ms |
| 10,7 V | 30 | 240 | 0,960 ms |
| 12,2 V | 22 | 176 | 0,704 ms |
| 13,8 V | 18 | 144 | 0,576 ms |
| 15,3 V | 15 | 120 | 0,480 ms |

Hodnoty i osa jsou stejné ve vlastním/OK/AC obrazu. Mezi uzly probíhá dříve ověřená celočíselná u8 interpolace, potom násobení8. Fyzikální označení „mrtvá doba otevření vstřikovače“ je s tímto tvarem slučitelné, ale samostatným elektrickým měřením potvrzené není. V katalogu je proto přesná role a počet T1; sloupecms zůstává nominální.

## Co tím ještě není uzavřené

Skutečný T1 krok v sekundách stále závisí na aktivním CPU taktu a děliči. Normální inicializace T1/64 a diagnostická konvence přibližně1,02 ms na horní byte silně podporují nominální16 MHz/4 µs; CLKCFG ani pulz elektricky změřené nejsou. [Srovnání frekvenčních hypotéz](capture_state_chain.md).

`11EAC → E0EE → E0F0 → E0E6 → E0E8` navíc obsahuje normalizace, korekce a clamp. Časovací doména E0E8 sama o sobě nedokazuje přímou finální dobu každé buňky11EAC. Zároveň existence bezrozměrných gainů není důkaz, že základní tabulka nemůže být v nominální časové doméně. Samostatnou základní jednotku a poměr do výsledného pulzu je třeba rozlišovat.

Nový audit prokázal, že počáteční E0EC=4096 se v této cestě před přídavky **půlí**, takže s neutrálními dalšími členy vede na efektivní2048 a jednotkový převod. Přírůstek výsledku lookupu E0EE o1 pak odpovídá jednomu počtuT1, nominálně4µs při tomto kroku časovače. Dvojnásobek by nastal až při efektivní hodnotě4096 u spotřebitele45E0, nikoli ze samotného počátečního zápisu4096. U jediné ROM buňky vstupuje do citlivosti také interpolační váha. [Přesná neutrální reference všech256 buněk](fuel_factor_paths.md).

## Podklady

- [Producent a BF6A v cíleném výpisu](../RE_2026-10-23/offline_next/ghidra_consumers_v2/selected_listing.tsv)
- [CC3/CC0 consumer výpis](rpm_limiter_probe/state_targets_listing.tsv)
- [Úplný aritmetický řetězec](fuel_unit_chain.md)
- [Nové zdroje E142/E146](fuel_base_scale_source_probe.md)
- CAPCOM/T1 registry: primární [Infineon C167CR/SR User's Manual](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf).
