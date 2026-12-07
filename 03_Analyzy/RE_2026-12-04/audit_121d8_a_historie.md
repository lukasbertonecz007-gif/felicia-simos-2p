# Přechodová korekce 121D8 a historie E0F2

4. 12. 2026. **49 z 184 identifikovaných tabulkových adres je plně doložených pro uvedený softwarový výpočet.** Počet zahrnuje devět tabulek z řetězce E102/E100 a pět dalších tabulek pro E0F2. Výsledek platí pro doložené instrukce, stavové brány a jednotky řadiče. Vlastní 4326 obsahuje hodnoty i osy, pro části chybějících instrukcí se odděleně používá úplný OK4326 a shodný kód AC4329 a 5WP4352. [Konsolidovaný inventář](../RE_2026-12-03/inventar_kalibraci.csv)

## 121D8 nepředává buňku přímo do vstřiku

Na `4DA6` převádí pomocník 5BA6 vzorkovaný stav snímače klapky E076 na úhel v kalibrační škále **1/512° na počet**. Zdroj E076 je mimo jiné průměr ADC vzorků na `CA5E–CA6A`. E06B je horní byte úhlu, tedy jeden krok na ose znamená **0,5° v programované škále**. Na `C88A–C8B2` stejná procedura a horní byte vytvářejí diagnostické E275. `121D8` používá osu 107F2 s uzly **2–41,5°** a otáčkovou osu 1099A s uzly **448–5856 ot/min**. C42C interpoluje matici 16 × 16 u16 LE, nejprve ve sloupci úhlu a pak mezi řádky otáček. Buňky mají rozsah 575–1835. [Úhlová kalibrace](../RE_2026-11-05/throttle_controller.md)

Výsledek lookupu je stav `E106`. Na `4DEE–4DFE` se starý E102 přenese do E104 a do E102 se uloží podepsaný rozdíl nového a předchozího E106 přes BFAA. Helper odečítá dva nepodepsané wordy a omezí **rozdíl** na −32768 až 32767. Zároveň `E072` představuje takto omezený rozdíl aktuálního a minulého úhlu z 5BA6. Dva stejné po sobě jdoucí lookup výsledky tedy vytvoří E102=0, i když sama buňka je nenulová.

Na `4DFE` má vlastní 4326 začátek zápisu `F6 F4`. Poslední dva bajty operandu leží v mezeře `4E00–4E01`, kde je `FF FF` místo `02 E1`. Dokončený zápis E102 a navazující větve ověřují OK4326, AC4329 a 5WP4352. [Porovnání raw instrukce a nový audit plného zatížení](audit_plne_zatizeni_lambda.md)

### Všechny nalezené přímé zdroje a spotřebitelé E102

| Instrukce | Účinek |
|---|---|
| `4336` | Vynuluje E102 v inicializační cestě. |
| `4DEE` / `4DF2` | Přenese starý E102 do E104. |
| `4DFE` | Uloží nový podepsaný rozdíl lookupů. |
| `4E74` | Obousměrná větev, přečte aktuální E102 pro vážený součet. |
| `4EF6` | Podepsaný test proti prahu ROM[10402]=125. |
| `4F28`, `4F52` | Kladná větev, čte E102 samostatně nebo společně s váženým E104. |
| `4FEE`, `5018` | Záporná větev, čte E102 samostatně nebo společně s váženým E104. |

`4D98` se z `482C` volá při FD12.1=0. Pokud je FD00.6 nulový, rutina aktualizuje historii, nastaví bit na `50CE` a přeskočí změnu E100. Při FD12.1=1 se `4D98` z této události nevolá a příznak se smaže na `4894`. Podmínky E072 v následující tabulce používají **interní word rozdíl jednoho průchodu**. Porovnávaných 164 word kroků odpovídá 164/512 = **0,3203125° rozdílu mezi průchody**. Frekvence události není součástí tohoto úhlového převodu.

| Větev | Výběr | Otáčkové váhy, teplotní korekce a omezení |
|---|---|---|
| Obousměrná `4E1A` | Pokud je FD48.2 nastaven, potřebuje FD34.0. Jinak potřebuje FD34.1. | Při E104≥0 použije dvojici 11142/11172, při E104<0 dvojici 11152/11162. Važený rozdíl násobí teplotní křivkou 111B2. |
| Kladná `4EFC` | Mimo obousměrnou větev při E072>164 **nebo** E102>125. | Použije 11142/11172. Pokud je E072>164 a E104≤0, zahodí E104. Výsledek omezí odspodu na nulu. Při FD28.3 bere 11AE0, jinak 111A2. |
| Záporná `4FCC` | Mimo obousměrnou a kladnou větev při E072<−164. | Použije 11152/11162. Pokud E104≥0, vynuluje E104. Výsledek omezí shora na nulu a škáluje 111AA. Křivka 11162 je celá nula ve všech čtyřech obrazech. |
| Nulová `5072` | Zbývající kombinace. | Nový dílčí příspěvek je nula. Dříve uložený E100 ještě může působit. |

Otáčkové křivky jsou diskrétní na 10803 a používají E24E ×32 ot/min. C01E vrací `sign(x)×floor(abs(x)×v/256)`. Opírá se o **horní slovo součinu MDH na FE0C**. Přechodový člen před teplotou je saturující rozdíl `C01E(E102,v1)−C01E(E104,v2)`. Teplotní křivky používají osu 10814, E253 ×0,75 − 48 °C. Volání C106 násobí absolutní velikost tímto byte faktorem posunutým doleva o sedm bitů a dělí 256. Výsledek tedy odpovídá `floor(abs(x)×v/2)` se znaménkem, omezený na s16. Společný konec `5076–50C8` přičte saturovaným BEEC nový člen k dosavadnímu E100 váženému 11182 nebo 11192 podle jeho znaménka. [Instrukční model a 5000 průchodů větvemi](e102_model_audit.json)

### Od E100 k požadovanému časování

Při FD12.1=0 na `45F0–4616` firmware počítá následující hodnoty. `B` označuje E0E6 před přidáním přechodových korekcí, `P` dřívější E0E6 uložené v R8 na začátku 4442.

```text
S = sat_s16(E100 + E10C)
U = sat_u16(B + S)
E0E6 = max(288, sat_u16(floor(U × F69C / 128)))
E0E8 = sat_u16(E0E6 + c01e(sat_s16(E0E6 − P), ROM[10194]))
F742 = sat_u16(E0E8 + F746)
F740 = sat_u16(E0E6 + F746)
```

ROM[10194]=0 v porovnaných obrazech ruší diferenční člen. Při runtime F69C=128 a mimo spodní mez i saturace je jeden krok příspěvku E100 přesně **jeden krok T1** v E0E8. `F742` i sesterské `F740` se podle režimu používají v compare větvích CC0/CC3. Například syntetický průchod při 448 ot/min, 20,25 °C a změně naprogramované klapky z 2° na 5° dává změnu lookupu 800→935. Při nulovém předchozím E102 a E100 v obousměrné větvi je nový E100 **+196 kroků**. Příklad popisuje hranice modelu. Přenos přes případné další brány a délka kroku T1 vyžadují odpovídající provozní vstupy. [Doména T1](../RE_2026-11-04/injection_timer_domain.md) · [Výběr compare větví F740/F742](../RE_2026-11-04/rpm_limiter_candidates.md)

Vlastní 4326 má v této cestě mezery FF `4E00–4E3F`, `4F00–4F3F` a `4600–463F`. Setup E06A/E102 a tabulková data jsou přímo doložené ve vlastním obrazu. Počet plně ověřených vyjadřuje úplný vztah pro **popsaný společný výpočet v referencích**, stejně jako dřívější palivový audit. [Reprodukční skript s raw čtením větví](../../04_Skripty/verify_transient_e102_2026_12_04.py)

## 120AC a čtyři složky palivové historie

`482E–4846` volá `4B88` při FD36.1=1. Je-li FD36.1=0, spustí se při FD14.2=1 nebo FD14.0=1 s počátečním E0F6=0 a nastavením FD36.1. Pak se E0F6 zvyšuje o jedna po každém vyhodnocení `4B88` a drží se na 65535. Jednotka druhé osy 120AC je tedy **počet průchodů od resetu**. První osa používá E284, snímek E253 uložený instrukcí na `73FC`, ve škále teploty chladicí kapaliny. Celá matice je 10 × 8 wordů podle os 107BB/10AC0.

| Objekt | Osa a mezivýsledek |
|---|---|
| `120AC` | C42C podle E284 a E0F6 dává hlavní člen `m`. |
| `11AE8` | C3A8 podle sdílené osy 107BB dává teplotní váhu `r`. Použije se při FD28.3=1. |
| `1105A` | C3A8 podle E258 ×0,5 kPa dává tlakový faktor `a`. |
| `11062` | C3A8 podle E253 ×0,75 − 48 °C dává teplotní faktor `b`. |
| `1106A` | C3A8 podle E112 dává historický faktor `c`. E112 není E0F6. Na `4632–464C` se při FD4C.3=0 přičítá `floor(E0E6/256)` se saturací. Samostatný reset je na `7B48`. |

```text
R8 = floor(a × b × c / 8192)
h = sat_u16(floor(m × r / 128)) při FD28.3=1, jinak m
E0F2 = sat_u16(floor(h × E285 / 256) + R8)
```

C0BC vrací horní slovo produktu a dřívější posun vstupu `a<<3` dává jmenovatel 8192. Při nulovém E0F2 rutina smaže FD36.1. E0F2 se ve větvi FD12.1=0 na `4554` přičítá do čitatele palivového násobitele se základem 2048. Jedna jednotka tak zvyšuje tento nesaturovaný násobitel o **1/2048**. Jde o výpočet před navazujícími saturačními mezemi. Ověřené maximum pomocného R8 v kartézském součinu všech uzlů tří tabulek je 2024. Vlastní 4326 má mezeru `4C00–4C3F`; kompletní násobení a bránu FD28.3 přebíráme z úplných referencí. [Hodnoty a 512 kombinací pomocných faktorů](e0f2_historie_raw.json) · [Ověřovací skript](../../04_Skripty/verify_e0f2_history_2026_12_04.py)

Pět nepřiřazených úseků, výběr 125DA a mechanická nula HÚ ponechávají svůj poslední ověřený stav. [Předchozí audit](audit_kalibraci.md)
