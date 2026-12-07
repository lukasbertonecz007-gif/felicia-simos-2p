# RPM limiter: ověřené prahy a navázané compare-gating větve

Datum: 4. 11. 2026. Read-only rozbor vlastního 5WP4326 a úplných referencí OK4326/AC4329. Nebyl aktivován test režim, připojen hardware ani změněn BIN.

## Závěr po doplnění celého počátečního výběru

Kód v OK4326 porovnává diagnostický byte `E24E` s pracovním prahovým bytem `F68E`. Počáteční zdroj vybírá podle stavových bitů: ROM `0x100DB` (6016 RPM), `0x100DD` (2496 RPM), `0x100DE` (4000 RPM), nebo tříbodová křivka `0x10C28` podle E275 (ve všech třech bodech 4992 RPM). Platí normální kontext `DPP0=4`. Tytéž bajty a kód mají vlastní/OK/AC obrazy. Skutečná aktivní větev nebyla pozorována na běžícím motoru.

Vyšší ROM práh `0x100E1` je `0xC2` (194), tedy **6208 RPM** na diagnostické škále `E24E×32`. Větev nastavující `E3F8.1` ale používá ostré `>`, takže její první byte-krok je 6240 RPM, a navíc leží až uvnitř větve `E24E>=F68E`. Není to samostatně prokázaný hard-cut bod.

Nejde o jediný neproměnný hard-cut bod. Kód nejprve upravuje mezní byte `F68E` podle RAM stavů a omezuje jej na některých větvích hodnotami `0x2E` a `0xDF`; následně nastavuje/maže `FD16.15` a `E3F8.1`. `FD16.15` vstupuje do pomocné rutiny `00:7B6A`, která v jedné podmíněné větvi nastaví `FD68.0`. CC3/CC0 obsluhy testují `FD68.0` spolu s dalšími stavovými bity a při setu přeskočí některé compare aktualizace z `F73E`, `F740` nebo `F742`.

To je silný důkaz **otáčkově řízeného stavového a compare-gating mechanismu**. Kód neprokazuje, že se při daném prahu vždy vynuluje doba vstřiku ani že konkrétní CC výstup vede na vstřikovač. Výpočetní cesta v `0x4672` také jen podmíněně vynechá jednu akumulaci `E0E6` do `E118/E11A`; samotný tento krok není úplný fuel cut.

## Prahy z raw ROM a kódové použití

Všechny tři ROM obsahují ve stejném kódu a kalibračních bajtech:

| Logická adresa při `DPP0=4` | File offset | Raw byte | Význam odvozený z kódu | Přepočet přes `E24E×32` |
|---:|---:|---:|---|---:|
| `0x00DB` | `0x100DB` | `0xBC` = 188 | Základní byte načtený do `F68E` | 6016 RPM |
| `0x00DD` | `0x100DD` | `0x4E` = 78 | Alternativní počáteční zdroj podle níže uvedených bitů | 2496 RPM |
| `0x00DE` | `0x100DE` | `0x7D` = 125 | Další počáteční zdroj podle níže uvedených bitů | 4000 RPM |
| `0x00DF` | `0x100DF` | `0xCD` = 205 | Horní ROM mez, kterou kód kopíruje do `F68E` | 6560 RPM |
| `0x00E0` | `0x100E0` | `0x01` = 1 | Release margin před opětovným vymazáním stavového bitu | 32 RPM / jeden `E24E` krok |
| `0x00E1` | `0x100E1` | `0xC2` = 194 | Vyšší práh pro navazující `E3F8`/bitovou větev; větev pokračuje až pro `E24E>194` | Práh 6208 RPM; první krok větve 6240 RPM |

Výpočty předpokládají normální `DPP0=4`, jehož explicitní startup zápis je doložen v [dpp_context_audit.md](dpp_context_audit.md). `E24E` je byte RPM/32 vytvořený jako `min(255,E002>>5)`; původ a škálu `E002/E24E` dokládá [rpm_chain.md](../RE_2026-11-03/rpm_chain.md).

### Přesný počáteční výběr 00AEBA–00AF04

| Podmínka | Zdroj F68E před dalšími omezeními |
|---|---|
| FD26.9=1 a FD48.3=0 | ROM 100DE, 4000 RPM |
| FD26.9=1 a FD48.3=1 | C264/C3A8: osa 105E8, tabulka 10C28 |
| FD26.9=0 a FD48.3=1 a (FD46.4=1 nebo FD46.5=1) | ROM 100DD, 2496 RPM |
| FD26.9=0 a předchozí podmínka neplatí | ROM 100DB, 6016 RPM |

`10C28` je interpolující u8 křivka se třemi body `[156,156,156]`, tedy `[4992,4992,4992] RPM`. Osa `105E8` má count3 a uzly `[3,11,64]`. Vstupem je diagnosticky svázaný E275, poloha škrticí klapky (na škále 0,5°/raw uzly 1,5°, 5,5°, 32°). Křivka tak má v těchto obrazech konstantní výsledek, ale její programová struktura je prokázaná. Fyzikální názvy stavových režimů FD26/FD46/FD48 nejsou automaticky přiřazené.

Nový cílený výpis: [unit_limiter_probe/targeted_listing.tsv](unit_limiter_probe/targeted_listing.tsv). [Raw audit](limiter_unit_checks.json) obsahuje všech 16 kombinací čtyř počátečních stavových bitů, zdrojové bajty, hysterezi i definici této křivky. Stavové větve 00AF04–00AF98 mohou následně mez snížit na 1472 RPM; 00AF98–00AFA6 ji omezí shora ROM 100DF=6560 RPM. Proto se zde nepřiřazuje jediný garantovaný bod zásahu pro auto.

Stažený `50.TUN`, identifikující se jako 5WP4352, má na 100DB raw197 (6304 RPM) a na 100E1 raw198 (6336 RPM, ostrá vyšší větev nejdříve 6368 RPM). Toto je porovnání uložených parametrů; neprokazuje vhodnost této kalibrace pro 4326 ani naměřený zásah. Úplné scalar srovnání je ve stejném JSON auditu, mimo počet grid-lookup objektů.

Raw/Ghidra kotvy v OK4326:

| Offset | Dekódované operace | Význam |
|---:|---|---|
| `0xAEFC–0xAF00` | `MOVB RL4,[0xDB]`; `MOVB F68E,RL4` | Načte základní ROM mez do pracovní hranice `F68E`. |
| `0xAF14–0xAF1E`, `0xAF26–0xAF4E`, `0xAF86–0xAF94` | Porovnání a podmíněné zápisy `0x2E` do `F68E` | Stavové větve mohou snížit/upravit pracovní mez; `0x2E` odpovídá 1472 RPM na `E24E×32`. Vstupy `FD48`, `FD1A`, `FD34`, `E4C2` a `E24E` zde fyzicky/nefunkčně nepřiřazuji. |
| `0xAFAA–0xAFB4` | Načte `E24E`, porovná s `F68E`; při `E24E>=F68E` provede `BSET FD16.15` | Nastaví otáčkový stav při překročení aktuální pracovní meze. |
| `0xAFB6–0xAFBE` | Porovná `E24E` s ROM `[0xE1]`; jen při `E24E>194` (první stupeň 6240 RPM) nastaví `E3F8` bit 1 | Druhá vyšší práhová větev; její konkrétní signalizační/fyzická role zůstává neprokázaná. |
| `0xAFD8–0xAFEA` | `BFE8(F68E,ROM[0xE0])`; porovnání návratu s `E24E`; případně `BCLR FD16.15` | Release větev. Helper vrací `max(0,F68E−ROM[0xE0])`; při stock hodnotě 1 je hranice pro uvolnění `F68E−1`. Bit se smaže až pod touto hodnotou. |
| `0xAFBE–0xAFFE` | Aktualizace `E3F8` bitu 1, `E3F9` a bitové adresy `0xE4` (Ghidra mapuje `FFC8.2`) | Další stavový/port-latch efekt. Neoznačuji jej jako konkrétní kontrolku nebo akční člen. |

Klíčové byte-faithful kotvy z cíleného OK4326 listing jsou `00AEFC F3F8DB00` (prahový byte), `00AFB4 FF0B` (`BSET FD16.15`), `00AFB6 43F8E100` (vyšší práh), `00AFBA FD22` (větev při `<=`), `00AFD8 C2FC8EF6 C2FDE000 DA01E8BF` (release výpočet) a `00AFEA FE0B` (`BCLR FD16.15`). Vstup do wrapperu je `00B000 DA006A7B`.

Při nezměněném základním `F68E=188` se flag nastaví při `E24E>=188` (6016 RPM). Release compare používá 187 a při rovnosti bit ponechá, takže jeho vymazání nastává až pod 187 (`E24E<=186`, 5952 RPM). To odpovídá přibližně 64 RPM od nastavení k uvolnění, s jedním mezilehlým byte-krokem, který ponechává flag aktivní. Při stavových podmínkách se `F68E` může změnit; proto tento přepočet platí jen pro základní větev.

## Most z limiter flagu do CC3/CC0 compare obsluh

Konec prahové rutiny volá `00:7B6A`. Ten nejprve testuje `FD4C.4`, `FD12.5` a `FD00.4`. Pokud `FD4C.4=0`, `FD12.5=1` nebo `FD00.4=1`, funkce nastaví `FD68.0` bez ohledu na limiter flag. Jen při `FD4C.4=1`, `FD12.5=0`, `FD00.4=0` přejde do větve, kde `FD16.15=1` nastaví `FD68.0` a `FD16.15=0` jej smaže. Proto `FD68.0` není výhradním indikátorem překročení otáček; kód používá tento stav také v jiných režimech.

Raw helper kotvy jsou `007B6A 9A260440` / `007B6E 8A090250` / `007B72 9A000240`, následované `007B7A 9A0B02F0`, `007B7E 0F34` (`BSET FD68.0`) a `007B82 0E34` (`BCLR FD68.0`).

V úplné OK4326 referenci jsou následující compare stavy byte-faithful a Ghidra je po cíleném seedingu dekódovala. `FD68.0` je bit RAM `0xFD68`, nikoli starý symbol Perl disassembleru `CC20.0`; adresu odvozuji podle [ERRATA_BIT_ADRESY.md](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md).

| Branch | Compare parametr a CC větev | Co se přeskočí, když je gate aktivní |
|---:|---|---|
| `0x1FB6 → 0x1FF6` | `F73E`, CC3 handler | Přeskočí cestu k compare aktualizaci; branch zároveň testuje bity `FD68.1/.3/.5`. |
| `0x203A → 0x208C` | `F742`, CC3 handler | Přeskočí compare výpočet; target vyčistí selector a nastaví další stavové bity. |
| `0x20D8 → 0x211C` | `F740`, CC3 handler | Přeskočí compare výpočet; jinak nenulová hodnota tvoří `T1+F740` a zapisuje CC3 compare `FE86`. |
| `0x21F4 → 0x2234` | `F73E`, CC0 handler | Přeskočí compare výpočet; branch testuje i `FD68.2/.4/.6`. |
| `0x2278 → 0x22CA` | `F742`, CC0 handler | Přeskočí compare výpočet a resetuje selector/state. |
| `0x2316 → 0x235A` | `F740`, CC0 handler | Přeskočí compare výpočet; jinak nenulová hodnota tvoří `T1+F740` a zapisuje CC0 compare `FE80`. |

Například CC3 `0020D8 8A342000` testuje `FD68.0`; při otevřené větvi následuje `0020E8 F2F240F7` (load `F740`) a `0020FC F6F286FE` (write `FE86`). CC0 `002316 8A342000` má obdobný gate; jeho compare store je `00233A F6F280FE` (`FE80`). Ostatní dvojice branch/value jsou vypsané v `rpm_limiter_probe/state_targets_listing.tsv`.

T1/CC3/CC0 compare mechanismus a MCU piny jsou doložené v [capture_compare_path.md](../RE_2026-10-24/capture_compare_path.md). Tento most dokládá, že speed-state může potlačit compare události v podmíněných CC3/CC0 stavech. Přesné fyzické zařízení na pinech P2.3/P2.0 ani skutečné provedení větve při běhu motoru nejsou z BIN určeny.

Samostatný výpočet v hlavní mapové větvi testuje `FD16.15` na `0x4672`; při setu přeskočí přičtení `E0E6` do 32bit akumulátoru `E118/E11A`. Raw úsek je shodný i v own. Jde o prokázané potlačení jedné sčítací složky, ne důkaz vynulování konečného `E0E8` injection-duration signálu.

## Provenience a limity

| Obraz | SHA-256 |
|---|---|
| own 5WP4326 | `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06` |
| OK4326 | `C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7` |
| AC4329 | `5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056` |

Uvedené ROM prahy, prahová rutina `0xAEBA–0xB007`, wrapper `0x7B6A–0x7B84` a uvedené CC3/CC0 úseky jsou v own/OK/AC shodné; vlastní obraz v těchto přesných úsecích nemá `FF` mezeru. Relevantní seed rozsahy dekódovaly read-only Ghidra sondy z OK4326. Doplňující sonda použila projekt `ghidra_final`; její [kontrola hash](unit_limiter_probe/verification.json) potvrzuje neměnné tři vstupní BINy, analytickou kopii a programovou DB. Podpůrná metadata se mohou při readOnly změnit. Výstupy starších dílčích sond jsou v [threshold listing](rpm_limiter_probe/targeted_listing.tsv), [CC state listing](rpm_limiter_probe/state_targets_listing.tsv), [seed/status souborech](rpm_limiter_probe/state_seed_status.tsv). Logger vypsal nefatální XML/Unicode warning; nová sonda doběhla návratovým kódem 0 a výpisy vznikly.

Neověřeno zůstává: skutečná runtime dosažitelnost podle FD/RAM stavu; úplný význam status bitů, které upravují `F68E`; zda compare gating na konkrétní ECU konfiguraci vede k vynechání palivového vstřiku; fyzické přiřazení CC pinů a chování auta. Prahy jsou staticky ověřené ve firmwaru, nikoli změřené na motoru. Hodnoty `0x100DB/0x100DF/0x100E0/0x100E1` jsou v own/OK/AC stejné.
