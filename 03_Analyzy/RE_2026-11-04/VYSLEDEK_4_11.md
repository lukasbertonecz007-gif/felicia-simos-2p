# Pokračování reverse engineeringu — 4. 11. 2026

**Aktualizace 5. 11.** Aktuální katalog má 67 objektů a 1487 buněk. [Souhrn dalšího průzkumu](../RE_2026-11-05/VYSLEDEK_5_11.md)

Práce pokračovala ze stávajících dumpů a primární dokumentace. Programátor, ECU ani auto nebyly ovládané a nevznikl upravený BIN. [Souhrn předchozího rozboru a 12 tabulek](../RE_2026-11-03/VYSLEDEK_ROZBORU.md).

## Aktuální sloučený přehled

Aktuální sloučení obsahuje **67 různých tabulkových objektů a 1487 buněk**. Z toho je 53 interpolujících a 14 diskrétních. Opakovaná volání stejného objektu jsou sloučená. Data a osy byly porovnané se všemi třemi BINy ve 222 kontrolách zpětným čtením včetně opakovaných důkazů. Část objektů má doloženou strukturu a čeká na úplné přiřazení významu.

[Hlavní CSV přehled](combined_lookup_objects.csv), [všechny hodnoty, osy, identity zdrojů a důkazy v JSON](combined_lookup_objects.json). Historický 13strukturní checkpoint je zachován v [review_catalog_13.csv](review_catalog_13.csv).

## Nové výsledky

### Další průchod: skutečný původ periody a časovačové jednotky

Byla uzavřená dosud chybějící statická inicializační cesta snímače: `17D7E -> 1705E -> TRAP#0x60 -> 0C4A -> návrat17060`. Ta nastaví register bank, první capture stav a CC15 na obě hrany/T1. Následná akvizice má doloženou větev povolení CC25 scheduleru. Ustálený šestistavový cyklus aktualizuje D jako rozdíl časových značek dvou konkrétních stavů; nejde o domnělou periodu libovolných sousedních zubů. [Celý řetězec a 72 raw kotev](capture_state_chain.md).

Byla také opravena hranice sousedních jump tabulek: CC5 má tři definované stavy, další slovo 36D0 už patří prvnímu stavu **CC4**. Oba kanály mají vlastní compare parametry. [Nezávislý audit obou kanálů a různých fázových vzorců](phase_slope_audit.md).

U vstřiku je nově doložené `E0E8 -> F742 -> T1+offset -> CC3/CC0` bez přepočtu počtů. V otevřené nesaturované větvi přispívá jeden raw krok E0E8 jedním počtem T1. Tím je časovačová doména podložená programem, vedle diagnostického popisku.

Konkrétní napěťová korekce **11052** má nyní přesně přiřazenou normalizaci `F746=8*interpolovaný_raw`. Při 13,8 V vrací 18, tedy přidává 144 počtů T1; nominálně 0,576 ms při 4 µs/count. V hlavním katalogu je nově uvedená jednotka **počty T1**, zatímco ms jsou podmíněné taktem. [36 kotev, obě compare větve a celá napěťová křivka](injection_timer_domain.md).

Za nominálních 16 MHz/4 µs a doložené RPM rovnice odpovídá D intervalu 180°; ve větvi 2CB8 pak vychází relativní krok 0,3515625° na zpracovaný byte. Jde o podmíněné měřítko jedné větve. Další větve používají jiné intervaly/koeficienty a word-wrap, takže tento faktor nebyl vložen jako globální °/count do mapy 111BA. [Přesné lokální aritmetické kontroly](phase_families_checks.json).

Nově uložená tovární příručka pro 135M/136M potvrzuje zvláštní MPI segment setrvačníku a jeho polohu při HÚ, ale neuvádí číselný úhel snímané hrany. [Dokument, konkrétní stránky a meze důkazu](primary_flywheel_geometry_135M_136M.md), [doplňující externí kontrola](external_trigger_crosscheck.md). U vstřiku byly dohledané také [inicializace a validované zdroje E142/E146](fuel_base_scale_source_probe.md). [Kontrola pevných diagnostických skupin](diagnostic_read_memory_scope.md) zatím neprokázala obecné čtení adres RAM/SFR; žádné nové příkazy se na auto neposílaly.

### Otáčkové prahy a jejich konkrétní režimový výběr

Program vybírá počáteční pracovní práh `F68E` z několika zdrojů. Vlastní 4326, úplná OK4326 i AC4329 obsahují shodné hodnoty:

| Zdroj | Hodnota | Podmínka počátečního výběru |
|---|---:|---|
| `0x100DB` | 6016 RPM | FD26.9=0 a není vybraná následující větev DD |
| `0x100DD` | 2496 RPM | FD26.9=0, FD48.3=1 a alespoň jeden z FD46.4/FD46.5=1 |
| `0x100DE` | 4000 RPM | FD26.9=1, FD48.3=0 |
| `0x10C28`, tříbodová křivka podle polohy klapky | všechny body 4992 RPM | FD26.9=1, FD48.3=1 |

Následují další stavová snížení a horní mez. Při překročení pracovní hranice se nastaví `FD16.15`; jeho návaznost přes `FD68.0` do CC3/CC0 obsluh umí podmíněně přeskočit compare aktualizace vstřikovací časovací větve. Je to doložený programový mechanismus, ale **ne naměřený jediný bod zásahu omezovače na autě**. Zvláštní práh 6208 RPM používá ostré `>` a první příslušný byte-krok je 6240 RPM; ani ten není automaticky druhý hard-cut.

[Úplné podmínky, hystereze a compare větve](rpm_limiter_candidates.md), [všech 16 kombinací počátečních bitů, raw kotvy a scalar parametry](limiter_unit_checks.json).

### Přesné korekční násobitele vstřiku

Řetězec `11EAC → E0EE → E0F0 → E0E6 → E0E8` je rozšířený o přesné normalizace a zápis koeficientu E144. U násobiče C0DE byl v pracovním rozboru opraven chybný přídavek pro zaokrouhlení: správně je `min(65535,floor(a*b/32768))`. Pro F69C to znamená `min(65535,floor(E0E6*F69C/128))`. Koeficient 128 je přesná jednota pro celý u16 rozsah, nikoli přibližný gain.

Místní modely ověřily 10 100 Q15 dvojic, 458 752 signed případů a 65 536 hodnot jednotkového násobení. Při přímé kontrole operandů byla rovněž opravena záměna adresy za konstantu: minimum se čte jako word z ROM `0x10226` a je **288 raw jednotek**; logické `0x0226` v instrukci není samotná hodnota meze. Jde o ověření konkrétní aritmetiky, nikoli o simulaci motoru. Raw buňky 11EAC se stále nevydávají za konečné milisekundy vstřiku. [Celý opravený řetězec, writer E144 a meze jednotek](fuel_unit_chain.md).

### Konkrétní mapy požadovaného volnoběhu

Nově bylo dohledaných šest teplotních word tabulek a jedna napěťová tabulka minima. Jejich jednotka **RPM** je podpořená přímým řetězcem do `E0D0` a diagnostické skupiny 008, pole 2.

V konfiguraci uložené ve třech obrazech má `0x1004D` hodnotu `0x80`. Příslušný loader podle bitu 0 nastavuje `FD18.15`; při této hodnotě vybírá variantu 0. V ní mají `0x11DE0` a `0x11DEC` za tepla základní hodnoty **790 RPM** a **944 RPM**. Výběr mezi příslušnými RAM cíli používá mimo jiné diagnosticky pojmenovaný A/C bit `FD18.4`. Nejde o tvrzení, že neznámé další režimové bity nikdy nemohou výběr změnit.

[Celé teplotní křivky a výběrové podmínky](idle_targets.md), [všech sedm definic a 51 kontrol raw kódu](idle_targets.json), [rozšířená diagnostická vazba jednotek](diagnostic_extended_signals.md). Základní cíl prochází rampou a dalšími zásahy, takže není totožný s garantovanými naměřenými otáčkami motoru.

### Vazba druhé hlavní tabulky na korekce zážehu

V úplných referencích vede `0x111BA → E2C4/E2C5 → čtyři pracovní sloty → CC25INT → fázový výpočet → CC5/P2.5`. Do stejného součtu před uložením slotů vstupují `E2E9–E2EC`.

Nově se tyto čtyři proměnné podařilo propojit s diagnostikou: snapshot rutina je kopíruje do `F6A2–F6A5`, které skupiny 015/016 posílají do polí 3/4. Dílenská příručka je označuje jako **snížení úhlu zážehu při regulaci klepání**. Proto je vztah fázové větve k řízení zážehu doložený i diagnostickým významem korekcí. Samotné číselné měřítko těchto bytů v °/count ani absolutní referenci před HÚ tím ještě neurčujeme; rovněž se nepřiřazuje konkrétní vodič nebo cívka.

[Kódový řetězec až k CAPCOM](../RE_2026-11-03/angle_chain.md), [nová diagnostická vazba](diagnostic_retard_chain.md), [24 kontrol raw úseků ve třech dumpech a také A/C stavové bity](runtime_signal_bindings.json).

### Třináctá struktura: 0x113BA, diskrétní korekce podle otáček

| Parametr | Doložený údaj |
|---|---|
| Hodnoty | 8×u8 na `0x113BA–0x113C1` |
| Osa | u8 počet a uzly na `0x1086C` |
| Vstup | `E24E`, otáčkový byte RPM/32 v běžném rozsahu |
| Uzly po přepočtu | 0, 96, 192, 512, 864, 3008, 4000, 8000 RPM |
| Způsob výběru | Dolní pásmo s omezením na krajní index, **bez interpolace** |
| Kódování korekce | `raw − 128` jako signed byte |
| Vlastní/OK/AC hodnoty | Všech osm bytů `0x80`, tedy nulová korekce |

Pro všech 256 vstupních bytů vrací lookup 128. Po převodu vzniká signed nula. Kontrola všech 256 základních bytů s touto korekcí prošla v **65 536 kombinacích** bez změny základu. Tato tabulka má tedy v porovnávaných obrazech neutrální obsah.

Spolu s předchozími 12 strukturami jde o **13 podrobně rozebraných struktur, 700 buněk**. Původní raw katalog zachovává snapshot 12 struktur; třináctá je záměrně v samostatném, plně reprodukovatelném souboru. [Report tabulky](discrete_phase_trim.md), [hodnoty, osy, hashe a kontroly](discrete_phase_trim.json).

### Krok fázového výpočtu je přesně kvantovaný

Pro zpracovaný slotový byte A v ověřené větvi platí:

```text
F76E = ceil(D/2) - floor((A*D + 256)/512)
```

Zvýšení A zkracuje nebo při jemném kvantování ponechá vypočtený interval. Sousední krok je `floor(D/512)` nebo `ceil(D/512)` počtů. Prošlo **1 530 sousedních kontrol** a **306 syntetických variant**. Jde o výpočet před dalšími časovacími limity; změna ROM buňky se nerovná automaticky stejné změně A.

[Srozumitelný rozbor účinku](phase_sensitivity.md), [CSV variant](phase_sensitivity.csv), [strojový audit](phase_sensitivity.json). Časy v posledním sloupci CSV jsou výslovně podmíněné nominálním krokem 4 µs, nejde o měření.

### Další tabulky používají jiný lookup algoritmus

Byla rozebraná další rodina šesti helperů `1:C4BA–1:C54A`. Jejich osy vybírají dolní pásmo, tabulkové helpery vracejí konkrétní buňku; neinterpolují jako dříve doložené `C3A8/C3DE/C42C`.

Rozšířený index našel **130 kandidátních míst volání**, nikoli 130 ověřených map. V něm je 56 různých přímo načtených ukazatelů na hodnotové oblasti; některé tabulky mohou sloužit protokolu nebo stavovým limitům, nikoli ladění motoru. Kandidáty je třeba spojit s jejich osami a konkrétním kontextem před zařazením do definic.

[Výklad helperů a důkaz instrukcí](discrete_lookup_helpers.md), [kandidátní index](discrete_catalog/report.md).

Přísnější výběr z tohoto širšího indexu přijal 23 shodných kódových kontextů ve třech obrazech. Po odečtení opakovaných volání jde o **21 různých lookup views**, 534 buněk; část už je v jednotlivě rozebraném katalogu. Při výběru se zahazuje kontext přes neznámé volání, skok, TRAP, raw mezeru i nepodporované dočasné segmentování. To je strukturální důkaz pod běžným DPP kontextem, nikoli automatické přiřazení fyzikálních funkcí. [Výsledek přísného výběru](straight_line_structures.json).

### Dvě další napěťové křivky šířky impulzu

Nově byly samostatně doložené i `0x11D88` a `0x11D98`, každá 8×u16 LE, se společnou osou napětí baterie. Vybírají se podle otáček/teploty a jejich výstup po další korekci jde do `F758`, používaného v navazujícím výpočtu šířky impulzu. Nejsou automaticky označené jako doba vstřiku nebo ms. [Kód, hodnoty a meze interpretace](voltage_pulse_tables.md).

### Úplné reference mají společné uložené bajty programu

OK4326, AC4329 a platný `50.TUN` byly porovnané znovu. Mimo kalibrační oblast a CRC se liší pouze výslovně uvedenými číslicemi v identifikaci. Soubor `50.TUN` se identifikuje jako **5WP4352**; jeho kalibrace se proto nezaměňuje za standardní 4326.

Tato shoda podporuje studium společného programu z úplných referencí. Nevysvětluje původ FF v původním standardním čtení. [Přesné rozsahy, identity a hashe](reference_program_identity.json).

Samostatně bylo zkontrolované nastavení DPP: normální startup explicitně nastavuje DPP0=4 a existují další potvrzené zápisy téže hodnoty. Neinjektovaný kontext v Ghidře se proto nezaměňuje s tvrzením, že firmware žádný DPP kontext nemá. Celoprogramový invariant ani fyzická sběrnice ale tvrzené nejsou. [Audit DPP](dpp_context_audit.md), [index cílených výpisů podle oblastí](EVIDENCE_INDEX.md).

### Většinu AC rozdílu tvoří adresové seznamy pro kopírování

**298 z 383 rozdílných bajtů** OK4326–AC4329 patří čtyřem seznamům zdrojových adres na `0x10404/0x1047C/0x104F4/0x1056C`. Kopírovací helper je skutečně čte jako adresy a přenáší po jednom datovém bytu. Tyto čtyři bloky tedy nejsou zařazené do počtu grid-lookup map. Vlastní standard i OK mají count0; AC a TUN mají38/37/35/37. [Formát, programový důkaz a úplný účet rozdílů](ac_copy_lists.md).

U skutečné tabulky `0x10D35` je navíc doložená přesná číselná normalizace `E09C=min(65535,4*floor(E09A*v/256))`. Přibližný gain vůči internímu E09A je `v/64`; kód64 ztrácí spodní2 bity, není úplně bitově identickou jednotkou. Fyzikální význam E09A tím není pojmenovaný. [Softwarový audit saturace a kvantování](gain_10D35_checks.json).

## Co je použitelné a co zbývá

Hlavní `0x11EAC` má doloženou návaznost do výpočtu doby vstřiku, s osami RPM a absolutní tlak. U `0x111BA` je nyní doložená fázová větev pracující také s diagnostikovanými korekcemi zážehu. Tabulka `0x113BA` je konkrétní neutrální diskrétní korekce.

**Absolutní převod `0x111BA` na ° před HÚ zůstává otevřený.** Výpočet a kvantování jsou známé, ale do definic nebyl vložen domyšlený nulový bod ani geometrie z jiného motoru. Nominální krok kolem 4 µs a odpovídající 16MHz konfigurace jsou odvozené z diagnostiky a děliče T1, nikoli elektricky změřené.

Při doplňující vizuální kontrole příručky na stranách 01-21 až 01-23 nebylo nalezeno přímé pole absolutního úhlu zážehu. Skupiny 015/016 popisují jeho snížení při klepání. Čtvrté pole v nepopsané skupině 018 je [kvantovaná hodnota E2C5](../RE_2026-11-05/group018_quantization.md); její převod na ° před HÚ zůstává neověřený.

Tento výsledek je další část ověřených definic a jejich důkazů. Není označen jako kompletní mappack ověřený pro změnu a zápis do auta.
