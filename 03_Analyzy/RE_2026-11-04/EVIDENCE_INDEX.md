# Který výpis použít pro který úsek

Aktualizováno 5. 11. 2026. Původní `ghidra_final` je snapshot. Pozdější cílené `-readOnly` sondy se do něj neukládají. Jeho `.byte` proto **neznamená**, že adresa nebyla později dekódovaná nebo že v BIN není kód.

| Oblast / účel | Pozdější cílený výstup | Obraz |
|---|---|---|
| Lookupy, scalar helpers, callbacky 4110/4354/4442/8390/8836 | [ghidra_consumers_v2](../RE_2026-10-23/offline_next/ghidra_consumers_v2/selected_listing.tsv) | OK4326 |
| CRC 16A5A/16C76, DPP0 restores, timer init 1744E/1746A | [crc_timer_ghidra](../RE_2026-10-24/crc_timer_ghidra/selected_listing.tsv) | AC4329 |
| Diagnostický příkazový dispatcher, skupiny 000/004/005, E0E8 | [ghidra_full_value_chain](../RE_2026-11-03/ghidra_full_value_chain/targeted_listing.tsv) | AC4329 |
| Lookupy 11052/11E9C/10C33/10E7C a C11A v zachovaném vlastním kódu | [ghidra_aux_probe](../RE_2026-11-03/ghidra_aux_probe/selected_listing.tsv) | vlastní 4326 |
| CC25 stavové čtení, fázové callbacky, CC5/P2.5 | [ghidra_angle_probe](../RE_2026-11-03/ghidra_angle_probe/selected_listing.tsv) | OK4326 |
| Diskrétní helpery 1C4BA–1C54A a caller 8C80 | [discrete_lookup_probe](discrete_lookup_probe/selected_listing.tsv) | AC4329 |
| Skupiny 015/016, snapshot korekcí E2E9–E2EC | [ghidra_knock_probe](ghidra_knock_probe/targeted_listing.tsv) | AC4329 |
| Skupiny 003/006/008/009/011/018/019, požadavek volnoběhu, A/C stavy | [ghidra_extended_groups](ghidra_extended_groups/targeted_listing.tsv) | AC4329 |
| Šest teplotních křivek volnoběhu, selector A060 a rampa do E0D0 | [idle_target_probe](idle_target_probe/targeted_listing.tsv) | OK4326 |
| Omezovač, původní dílčí prahy a šest CC3/CC0 gating větví | [rpm_limiter_probe](rpm_limiter_probe/state_targets_listing.tsv) | OK4326 |
| Úplný počáteční výběr prahu AEBA–AF04, writer E144, C0DE/C01E | [unit_limiter_probe](unit_limiter_probe/targeted_listing.tsv) | OK4326 z ghidra_final |
| Capture startup1705E/TRAP60, šestistavový cyklus a CC4/CC5 hranice | [capture_state_probe](capture_state_probe/targeted_listing.tsv) | OK4326 z ghidra_final |
| PůleníE0EC, nové palivové lookupy, CAB8 a nepřímé časovače177EA | [fuel_factor_probe](fuel_factor_probe/targeted_listing.tsv) | OK4326 z ghidra_final |
| Požadavek klapkyE09A/E094, P/I křivky, signedC042 aPWM2 | [throttle_probe](../RE_2026-11-05/throttle_probe/targeted_listing.tsv) | OK4326 z ghidra_final |
| T1 pulzy CC4/CC5, teplotní a výškové příspěvky klapky, přepis skupiny 018 | [pulse_aux_probe](../RE_2026-11-05/pulse_aux_probe/targeted_listing.tsv) | OK4326 z ghidra_final |

## Raw ověření a modely

- [Přímé diagnostické instrukční vazby ve třech obrazech](../RE_2026-11-03/diagnostic_bindings.json): 33 porovnání raw sekvencí, včetně skupin 000/004/005.
- [Korekce zážehu a stavy A/C](runtime_signal_bindings.json): 24 dalších raw kontrol ve třech obrazech.
- [C11A a šest doplňkových tabulek](../RE_2026-11-03/aux_corrections.json): 10 210 softwarových případů pomocné aritmetiky.
- [Fázová aritmetika](../RE_2026-11-03/phase_fraction_checks.json): 10 240 případů raw register modelu.
- [Neutrální diskrétní korekce](discrete_phase_trim.json): všech 256 vstupů a 65 536 kombinací se základním bytem.
- [Sjednocený kontrolní seznam 13 struktur](review_catalog_13.json): 39 porovnání dat tabulek ve třech obrazech.
- [Aktuální deduplikovaný katalog](combined_lookup_objects.json) obsahuje 67 objektů, 1487 buněk a 222 kontrol zpětným čtením včetně opakovaných důkazů.
- [Prahový výběr a přesná aritmetika vstřiku](limiter_unit_checks.json): 36 raw kotev, 16 stavových kombinací, 10 100 Q15 dvojic, 458 752 signed případů a 65 536 kontrol jednoty.
- [Neměnnost vstupů a programové DB nové sondy](unit_limiter_probe/verification.json): SHA-256 před/po, bez podpůrných zálohových metadat projektu.
- [Capture řetězec a dvě compare tabulky](capture_state_chain.json):72 raw kotev a48 modelových odečtů časových značek.
- [E0E8 a napěťový přídavek přímo v T1 počtech](injection_timer_domain.json):36 raw kotev, bez ms převodu předpokládaného jako měření.
- [Další fázová rodina a16bit wrap](phase_families_checks.json):65 536 základních a1 048 576 dílčích součinových případů, nikoli emulace motoru.
- [Neměnnost druhé nové Ghidra sondy](capture_state_probe/verification.json):vstupní BINy i programová DB shodné.
- [Zdrojová validační slova a inicializace E142/E146](fuel_source_record_checks.json):42 raw kontrol tří obrazů; ROM adresa se rozlišuje od immediate hodnoty.
- [Neutrální palivová reference a dvě nové korekce](fuel_factor_paths.json):21společných raw kotev,4kontroly produceru vreferencích, modelC080 a65536neutrálních word vstupů.
- [Nepřímé časovače a diskrétní práh klapky](software_timers.json):63raw kotev včetněEXTR/CC26IE;2000zdrojovýchIRQ v lokálním modelu děličů.
- [Klapka a P/I/PWM jednotky](../RE_2026-11-05/throttle_controller.json):48raw kotev,65536kontrol napěťové jednoty,10036hraničních/náhodných signedpřípadů a65536modelových PWMword vstupů.
- [Časování pulzů ve fázové větvi](../RE_2026-11-05/phase_pulse_domain.json): 27 společných kotev, 16 kontrol obsluhy v úplných referencích, 65 536 případů výchozích mezí a 48 modelových odečtů.
- [Příspěvky klapky a rampa](../RE_2026-11-05/aux_throttle_tables.json): 48 raw kotev, 11 tabulek, 76 buněk.
- [Skutečný převod pole 4 skupiny 018](../RE_2026-11-05/group018_quantization.json): šest raw kotev a všech 256 vstupů.
- [Úplný rozpis rozdílů 4326 a 4329](../RE_2026-11-05/ac_lookup_paths.md): všech 383 adres, čtyři nové tabulky, jedenáct dalších pevných parametrů a doložený seznam s počtem nula.
- [Rozbor 50.TUN](../RE_2026-11-05/50TUN_rozbor.md) obsahuje všechny adresy rozdílné ve třech obrazech, čtyři nově doložené diskrétní lookupy a výpočet změny palivové reference.
- [Neměnnost zdrojových BINů a programové DB nové sondy](../RE_2026-11-05/pulse_aux_probe/verification.json).

## Pravidla interpretace

1. Instrukční bajty se porovnávají s konkrétním BIN podle hash. Source image v řádku výše je podstatný, protože vlastní 4326 obsahuje FF mezery.
2. Dekódování instrukce není důkaz živé dosažitelnosti každé stavové větve. Přerušení a nepřímé dispatchery mají podmínky popsané v příslušných reportech.
3. DPP kontext neinjektovaný do Ghidry se odlišuje od explicitní inicializace registrů v samotném firmware. Převody ROM operandů používají popsaný normální kontext, zejména DPP0=4.
4. U BFLDL má primární ISA odlišné pořadí mask/data než BFLDH. Příslušné popisky staršího SLEIGH nejsou autoritou pro masky. [Errata](../RE_2026-10-24/ERRATA_DEKODERU_A_TABULEK.md).
5. Softwarové případy ověřují uvedenou matematiku a práci s bajty. Nejsou emulací celého motoru, fyzickým měřením taktu ani potvrzením absolutního °BTDC.
6. Ghidra `-readOnly` chrání před uložením programových úprav, ale může změnit podpůrná zálohová metadata projektu. Tvrzení o neměnném vstupním BIN vychází z kontrolního hash, nikoli jen z tohoto přepínače.
