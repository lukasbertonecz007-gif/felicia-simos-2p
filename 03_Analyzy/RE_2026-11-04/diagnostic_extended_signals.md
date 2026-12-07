# Rozšíření diagnostické mapy skupin 003, 006, 008, 009, 011, 015, 016 a 019

Datum: 4. 11. 2026. Cílené read-only dekódování AC4329 doplňuje hotový řetězec skupin 000/004/005. Vstupní ROM nebyla změněna. Existující AC4329 program byl otevřen s režimem read-only/noanalysis a změny programových dat se neukládaly; report netvrdí, že se nezměnila pomocná Ghidra metadata či logy. ECU, K-Line ani diagnostický program nebyly ovládány.

## Potvrzené nové vazby

Dispatcher na 019856 načítá číslo skupiny do RL3 a přeskakuje do samostatných bloků. Následující zdrojové RAM operandy se ukládají do stejného čtyřslotového payloadu E67A–E67D. Fyzikální popisky pocházejí z originálního servisního manuálu, strany 01-21 až 01-23.

| Skupina | Pole | Zdrojová hodnota | Slot | Manuálový popisek / rozsah |
|---:|---:|---|---|---|
| 003 | 3 | E275 | E67C | úhel škrticí klapky, 3–7° |
| 003 | 4 | E044, transformace XOR 8000 a posun o 8 bitů | E67D | střída řídicího signálu nastavovače škrticí klapky, 0–100 % |
| 006 | 3 | E275 | E67C | úhel škrticí klapky, 3–7° |
| 006 | 4 | E25A | E67D | korekční koeficient na nadmořskou výšku; manuál neudává jednotku |
| 008 | 2 | E0D0 >> 5 | E67B | požadované volnoběžné otáčky; manuál uvádí 760 1/min |
| 008 | 3 | E0A8, posun znaménkového slova a bias XOR 80 | E67C | regulátor volnoběhu, x % |
| 009 | 1 | E0A8, stejná znaménková/bias transformace | E67A | regulátor volnoběhu, x % |
| 009 | 2 | návrat pomocníka 01A7BE | E67B | stav jednotky ovládání škrticí klapky |
| 009 | 3 | E253 | E67C | teplota chladicí kapaliny, 80–115 °C |
| 009 | 4 | E24E | E67D | volnoběžné otáčky motoru, 1/min |
| 011 | 1 | výsledek 01B9A8(E0E8) | E67A | doba vstřiku, 1,02–3,06 ms |
| 011 | 2 | E1BC, znaménková/bias transformace | E67B | volnoběžná hodnota získaná z lambdy, x,xx ms |
| 011 | 3 | E1C2, XOR 8000 a posun o 8 bitů | E67C | lambda hodnota při částečném zatížení; manuálová extrakce zde neuvádí jednotku |
| 011 | 4 | FD38 & 7F | E67D | stav elektromagnetického ventilu nádobky s aktivním uhlím |

Kód skupiny 008 je zvlášť přímý: 0198D6 porovnává RL3 s 08 a skáče na 019BF2; tam se E0D0 posune doprava o 5 a uloží do pole 2. Skupina 008 v příručce označuje pole 2 jako požadované volnoběžné otáčky s cílovou hodnotou 760 1/min.

Skupiny 003, 006 a 011 mají stejné přímé kódové sloty a popisky jako v manuálu. E25A je diagnosticky přiřazené pole koeficientu nadmořské výšky, ale bez fyzikální jednotky. Transformace E044 je přesně zachycena v instrukcích, avšak nebyla ověřena proti živému výstupu.

## Známé skupiny 015/016 a skupina 019

Předchozí cílený probe potvrzuje, že group015/016 pole 3/4 čtou přes F6A2–F6A5 hodnoty z E2E9–E2EC a ukládají je do E67C/E67D. Manuál na straně 01-23 popisuje tato pole jako snížení předstihu při regulaci klepání, ve stupních na klikovém hřídeli; nelze určit jednotlivý válec uvnitř dvojice. Podrobnosti jsou v [diagnostic_retard_chain.md](diagnostic_retard_chain.md).

Skupina 019 není větev 019A2C. Dispatcher na 01987E porovnává RL3 s 0x13 a skáče na 0199EE. V této větvi se E24E kopíruje do pole 1, které manuál označuje otáčky motoru; pole 2 je podle manuálu „neuvažovat“. Pole 3 a 4 se nastavují podle bitů FD18.4 a FD18.5: manuál na straně 01-23 je označuje jako stav klimatizace a stav kompresoru A/C, kde 0 znamená vypnuto a 1 zapnuto. Přesné raw bajty pro dispatch a booleovské sloty jsou také zaznamenány v runtime_signal_bindings.json.

Adresa 019A2C odpovídá větvi RL3 = 0x12, tedy skupině 018. Servisní příručka výslovně vynechává skupiny 013, 014 a 018 z přehledu. Kód kopíruje E24E, E258, F6A2 a E2C5 do slotů E67A–E67D. **První kopie E2C5 do E67D se před odesláním přepíše** na `min(64, floor((u8(E2C5)+17)/4))`. Převod ztrácí část informace a bez manuálového řádku nebo jiného nezávislého důkazu nedokládá fyzikální jednotku. [Ověření přepisu pole](../RE_2026-11-05/group018_quantization.md).

## Příručka a hranice převodu

Přehled skupin 003–006 je na tištěné straně 01-21 (PDF strana 27), skupin 008–012 na straně 01-22 (PDF strana 28) a skupin 015–021 na straně 01-23 (PDF strana 29). Vykreslená strana 01-22 je v [manual_page_01-22.png](diagnostic_extended_reference/manual_page_01-22.png). Jde o servisní hodnoty diagnostického přístroje, ne o živě odečtená čísla.

Tato tabulka mapuje zdrojové RAM operandy do pozic diagnostického payloadu. U E0D0, E275, E25A a E044 jsou pozice podpořeny přímým kódem a popisky manuálu. Nezjišťuje to samo o sobě převod na zobrazovanou hodnotu, ADC pin ani DPP mapování. Stav DPP zůstává UNKNOWN_NOT_INJECTED a žádný claim o konkrétní zapalovací cívce, pinu nebo fyzickém signálu nebyl učiněn.

## Původ a reprodukovatelnost

- Cílený Ghidra probe: ProbeExtendedMeasurementGroups04112026.java; výstup je ghidra_extended_groups/targeted_listing.tsv a ghidra_extended_groups/status.txt. Tento probe nesedoval ani nedekódoval konkrétní větev 0199EE; její group-019 raw ověření je v runtime_signal_bindings.json.
- Předchozí doložení skupin 015/016: ghidra_knock_probe/targeted_listing.tsv a diagnostic_retard_chain.md.
- Vstupní AC4329 BIN a read-only Ghidra kopie: SHA-256 5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056 (131072 B); hash se shodoval.
- Servisní manuál MPI_Simos_2P.pdf: SHA-256 70cae5bf68e51c2562995861311d7e7ddae35437515c453ed502388a6464c7ca.
