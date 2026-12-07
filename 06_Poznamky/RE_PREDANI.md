# Škoda Felicia Simos 2P, stav rozboru

Aktualizováno 5. 12. 2026. Cíl je doložit mapy standardního vlastního 5WP4326 pro ladění. Klimatizační 5WP4329 a archivní 5WP4352 slouží ke srovnání. Výzkum probíhá offline z dumpů. Kódové role, referenční výpočty a stav živého měření se evidují odděleně.

- [Zkušební 5WP4326 High Load Fuel V3 a srovnání s V1](../07_Testy_programatoru/5WP4326_WOT_V3/OVERENI.md)
- [Zkušební 5WP4326 WOT Fuel V2 a porovnání s V1](../07_Testy_programatoru/5WP4326_WOT_V2/OVERENI.md)
- [Zkušební 5WP4326 WOT Fuel V1 a kontrola rozdílů](../07_Testy_programatoru/5WP4326_WOT_V1/OVERENI.md)
- [Podklad pro výkonovou kalibraci a měření na brzdě](../03_Analyzy/RE_2026-12-04/podklad_pro_brzdu_4326.md)
- [Prověřené hranice čtení u 10D2D, 10D79 a 11DC8](../03_Analyzy/RE_2026-12-04/audit_neprirazenych_cteni_4326.md)
- [Ustálená plná zátěž od 11EAC a 10C50 až k časovači vstřiku](../03_Analyzy/RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md)
- [Selektory 10D24/10D29, časovač 10D31 a hranice zbývajícího pokrytí](../03_Analyzy/RE_2026-12-04/audit_zbyvajici_cteni.md)
- [Připravenost lambdy, časovač odvětrání a monitor P8.4](../03_Analyzy/RE_2026-12-04/audit_lambda_odvetrani_casovani.md)
- [Náhradní úhel 115B8, požadavek klapky a výstupní PWM](../03_Analyzy/RE_2026-12-04/audit_rizeni_klapky.md)
- [Spoušť FD54.14 a časový práh opakovaného přechodu 11538](../03_Analyzy/RE_2026-12-04/audit_casovani_11538.md)
- [Zbývající kalibrace a základní zážeh při roztáčení a volnoběhu](../03_Analyzy/RE_2026-12-04/audit_zbyvajici_kalibrace.md)
- [Klepání za ustáleného zatížení, HIP9010 a návrat fázové korekce](../03_Analyzy/RE_2026-12-04/audit_klepani_ustalene_zatizeni.md)
- [Krátkodobá reakce zážehu na pohyb škrticí klapky](../03_Analyzy/RE_2026-12-04/audit_kratkodoba_reakce_klapky.md)
- [Klimatizace, požadavek klapky a korekce zážehu při změně zatížení](../03_Analyzy/RE_2026-12-04/audit_volnobeh_zatez.md)
- [Tlaková osa a podmíněné korekce při částečném zatížení](../03_Analyzy/RE_2026-12-04/audit_castecne_zatizeni.md)
- [Odpojení paliva, návrat vstřiku a předání volnoběhu](../03_Analyzy/RE_2026-12-04/audit_odpojeni_a_navrat_vstriku.md)
- [První dávka, stav po roztočení a zahřátý volnoběh](../03_Analyzy/RE_2026-12-04/audit_start_a_zahrivani.md)
- [Zážeh od mapy k výstupům CC4/CC5 a meze reference HÚ](../03_Analyzy/RE_2026-12-04/audit_zazeh_od_mapy_k_compare.md)
- [Návrat z plného zatížení, časovače a limity dávky](../03_Analyzy/RE_2026-12-04/audit_navrat_plneho_zatizeni_a_davka.md)
- [Plné zatížení, lambda regulace a dávka ve čtyřech obrazech](../03_Analyzy/RE_2026-12-04/audit_plne_zatizeni_lambda.md)
- [Přechodový výpočet 121D8/E102 a palivová historie E0F2](../03_Analyzy/RE_2026-12-04/audit_121d8_a_historie.md)
- [Audit nepřímých čtení, 125DA a palivových funkcí E100/E291](../03_Analyzy/RE_2026-12-04/audit_kalibraci.md)
- [Inventura 184 adres a kritéria ověření](../03_Analyzy/RE_2026-12-03/prehled_inventury.md)
- [E10C, návrat vstřiku a tlakové reference](../03_Analyzy/RE_2026-12-03/audit_e10c_tlak.md)
- [Zapalovací výstupy, reference HÚ a zpracování oscilogramu](../03_Analyzy/RE_2026-12-03/absolutni_predstih.md)
- [Aktuální výsledky](../03_Analyzy/RE_2026-11-05/VYSLEDEK_5_11.md)
- [Katalog adres, os, formátů a jednotek](../03_Analyzy/RE_2026-11-04/combined_lookup_objects.json)
- [Index důkazů a cílených výpisů](../03_Analyzy/RE_2026-11-04/EVIDENCE_INDEX.md)
- [Úplný účet rozdílů 4326 a 4329](../03_Analyzy/RE_2026-11-05/ac_lookup_paths.md)
- [Úplný třícestný rozbor 50.TUN](../03_Analyzy/RE_2026-11-05/50TUN_rozbor.md)

**Ověřený stav.** Aktuální inventura má 171 plně ověřených a 13 částečně podložených ze 184 identifikovaných adres. Původní katalog 67 objektů pokrývá 1487 buněk, 53 interpolujících a 14 diskrétních objektů. Kompletně přiřazeno 383 rozdílných adres 4326/4329 a 487 adres ve srovnání 4326/4329/5WP4352. Ve vlastním 4326 je horních 64 KiB shodných s OK4326. Chybějící FF bloky v dolní části vyžadují u postižených instrukcí výslovnou oporu v úplných referencích. Samotné tabulky se ověřují přímo z vlastního dumpu.

**Důležité hranice.** Normální firmware inicializuje DPP0=4. Perl výpis může zaměnit názvy interních bitů za SFR a Ghidra může platnou instrukci zobrazit jako data. Rozhodují bajty, kontext a [primární ISA](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf). U `11EAC` je výstup T1 počtů doložen v neutrálním referenčním stavu. U časovačů jsou milisekundy nominální při 4 µs za krok. 50.TUN se identifikuje jako 5WP4352. Výsledky porovnání popisují program a data, účinek na AFR a výkon vyžaduje provozní údaje.

**Otevřené body.** U zážehu zůstává otevřená fyzická poloha snímané hrany vůči HÚ. Skupina 018 kvantuje čtvrté pole na 4–64 a nedává fyzickou úhlovou referenci. Ustálená regulace klepání má doložené digitální prahy a relativní cestu E1F8 → E2E9–E2EC → fázový povel. Fyzický převod a aktivace alternativní korekce 125A6 zůstávají otevřené. Zbývající kandidáty rozlišuje inventura podle věrohodného volajícího a výsledné jednotky.

**Reprodukce posledního průchodu.** V uvedeném pořadí se spouští kontrola nových tabulek, katalog, rozpis sériových obrazů, třícestné porovnání a kontrola odkazů.

1. [verify_tun_knock_paths_2026_11_05.py](../04_Skripty/verify_tun_knock_paths_2026_11_05.py)
2. [combine_lookup_objects_2026_11_04.py](../04_Skripty/combine_lookup_objects_2026_11_04.py)
3. [verify_ac_residual_2026_11_05.py](../04_Skripty/verify_ac_residual_2026_11_05.py)
4. [compare_tun_lookup_objects_2026_11_04.py](../04_Skripty/compare_tun_lookup_objects_2026_11_04.py)
5. [verify_current_report_links_2026_11_04.py](../04_Skripty/verify_current_report_links_2026_11_04.py)
6. [verify_full_load_lambda_2026_12_04.py](../04_Skripty/verify_full_load_lambda_2026_12_04.py)
7. [inventory_calibration_2026_12_03.py](../04_Skripty/inventory_calibration_2026_12_03.py)
8. [verify_full_load_exit_fuel_2026_12_04.py](../04_Skripty/verify_full_load_exit_fuel_2026_12_04.py)
9. [verify_spark_command_chain_2026_12_04.py](../04_Skripty/verify_spark_command_chain_2026_12_04.py)
10. [verify_cranking_and_warmup_2026_12_04.py](../04_Skripty/verify_cranking_and_warmup_2026_12_04.py)
11. [verify_deceleration_cutoff_2026_12_04.py](../04_Skripty/verify_deceleration_cutoff_2026_12_04.py)
12. [verify_part_load_pressure_2026_12_04.py](../04_Skripty/verify_part_load_pressure_2026_12_04.py)
13. [verify_idle_load_2026_12_04.py](../04_Skripty/verify_idle_load_2026_12_04.py)
14. [verify_throttle_transients_2026_12_04.py](../04_Skripty/verify_throttle_transients_2026_12_04.py)
15. [verify_steady_knock_2026_12_04.py](../04_Skripty/verify_steady_knock_2026_12_04.py)
16. [verify_phase_alternatives_2026_12_04.py](../04_Skripty/verify_phase_alternatives_2026_12_04.py)
17. [verify_11538_dispatch_2026_12_04.py](../04_Skripty/verify_11538_dispatch_2026_12_04.py)
18. [verify_throttle_calibrations_2026_12_04.py](../04_Skripty/verify_throttle_calibrations_2026_12_04.py)
19. [verify_lambda_purge_timing_2026_12_05.py](../04_Skripty/verify_lambda_purge_timing_2026_12_05.py)
