# Offline audit kalibrací Felicia Simos 2P

4. 12. 2026. Tento průchod uzavřel osm dříve částečných položek a dosáhl 35 ze 184 tabulkových adres. Následující rozbor pak uzavřel 121D8 a další související tabulky. [Aktuální audit E102 a E0F2](audit_121d8_a_historie.md) · [Kritéria inventáře](../RE_2026-12-03/prehled_inventury.md)

## Pět úseků mimo inventář

Pro každý nenulový úsek byla znovu kontrolována délka předchozího lookupu podle počtu uzlů a šířky buněk. Známé čtení přes společnou bázi nemůže úsek zasáhnout s platnými indexy. Kontrolní skript navíc sledoval literály při jednoduchých součtech, odečtech a kopii mezi registry. Na šesti lokálně rozřešených nepřímých paměťových přístupech ani při přímém hledání adres nenašel čtení v těchto úsecích. Sken má rozsah `00000–0FFFF` a `15000–17FFF` podle lineárního výpisu. Po neznámé instrukci nebo skoku zahodí stav registrů. Nález tedy nevylučuje dynamické indexy bez známé meze, alternativní DPP kontext ani čtenáře za hranicí sledovaného kódu. [Výstup kontroly](neprime_cteni_a_FD1A.json) · [Adresování C166](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

| Nezařazené bajty | Doložený čtenář v sousedství | Co ještě chybí |
|---|---|---|
| `10C48–10C4F` | `10C43` používá bazický pointer 0C43 a pět uzlů osy 10606. Poslední čitelný byte je 10C47. | Samostatná báze nebo jiný výpočet indexu pro osm následujících hodnot. |
| `10D2D–10D30` | `10D29` na `1598A` používá čtyřbodovou osu 10657; výstup končí na 10D2C. | Čtení další dvojice báze a osy nebo důkaz, že sousední helper pracuje s jiným počtem uzlů. |
| `10D79–10D86` | `15670/1567C` používají osu 1067E se čtyřmi uzly. Křivky 10D75 a 10D71 končí před úsekem. | Klidně strukturovaná data, ale bez přístupu není doložený formát ani účel. |
| `10F5C–10F67` | `16A3C/16A48` používají 10673 a 106FC, obě po šesti uzlech. Druhý lookup z 10F38 čte 36 bajtů do 10F5B. | Třetí báze nebo samostatné indexované čtení následujících dvanácti bajtů. |
| `11DC8–11DDF` | `11DA8` přes C53E čte 16 wordů do 11DC7. Následující výpočet volnoběhu začíná z 11DE0. | Obě šestice slov mají tvar podobný křivkám volnoběhu. K přiřazení chybí skutečný čtenář. |

V inventáři se tedy nezměnil počet adres. Úseky zůstávají dohledatelné přes jejich přesné hranice a bajty. [Reprodukční skript](../../04_Skripty/audit_indirect_calibration_2026_12_04.py)

## Dosažitelnost 125DA

Přímá bitová instrukce `151D4: 2F0D` nastavuje FD1A.2, `151D8: 2E0D` jej maže. Prohledané vícebitové formy a dostupné lokálně vypočtené zápisy další setter nepotvrdily. Přímý zápis do slova `723C: 64F41AFD` používá `AND FD1A,0x0210`; bit 2 tím **maže**. Před `151D4` test signed byte požaduje `E24F < −128`, protože ve všech porovnaných obrazech je ROM[101E8]=0x80. Přímou větev nastavení tedy diagnostikované bajtové pole nemůže splnit. Nepotvrzený zůstává případný jiný zapisovač s dynamickým ukazatelem. **125DA zůstává částečně podložená.** [Lokální zápisy a kódová kotva](neprime_cteni_a_FD1A.json) · [Přechodový výpočet vstřiku](../RE_2026-12-03/audit_e10c_tlak.md)

Samostatně byla zkontrolována známá dynamická kopie RAM pro adresní seznamy. `16D2C` čte adresu zdroje, `16D32` odebere horní dva bity a `16D36` zapisuje do zamaskovaného cíle. Záznam FD1A tak používá FD1A jako zdroj při kopii s logickým cílem 3D1A. Standardní 4326 má v těchto seznamech počet nula. Tato cesta FD1A.2 nenastavuje. [Ověřený formát kopírovacích seznamů](../RE_2026-11-04/ac_copy_lists.md)

## Pět palivových funkcí s uzavřeným převodem

| Tabulka | Doložené použití a převod |
|---|---|
| `10FAE` | C4BA/C532 vybere osmibodový práh podle E24E ×32 ot/min. Na `C5B2` musí E275 být striktně nad výsledkem. Škála je 0,5° otevření na raw krok. Potom se při splnění dalších podmínek dovolí zmenšit tlakovou referenci E25A o 1 raw. |
| `1104A` | Osmibodová teplotní korekce podle E254. Výsledek `a` po přičtení 128 tvoří váhu `(a+128)/256` pro 114D4. |
| `114D4` | Matice 8 × 8 podle interního součinu E1EE a rozdílu teplot E28D. Výsledek `b` přes váhu 1104A vytváří část E122. Dělení C11A z E122 tvoří bezrozměrný faktor E291. |
| `11182` | Pro nezápornou minulou hodnotu E100 volí C532 otáčkový faktor `v/256`. Podepsaný součet přidá nový příspěvek a saturuje. |
| `11192` | Pro zápornou minulou hodnotu E100 má stejný převod, ale vlastní křivku. Zbytek po celočíselném násobení se usekne směrem k nule. |

### Tlakový práh

V `C574–C5F8` musí při čtení 10FAE platit FD12.3=1, E44B=E451=0 a E258≤E25A. Osa 10769 má uzly 992, 1504, 2016, 2496, 3008, 4000, 4992 a 6016 ot/min. Po srovnání úhlu ještě platí FD48.3=0, E258<E25A a E24E<131. Snížení E25A se provede přes saturující BFE8. Při větším E258 se místo toho používá cesta zvýšení bez této křivky. [Úplná tlaková větev](../RE_2026-12-03/audit_e10c_tlak.md)

### Korekce teploty nasávaného vzduchu

Na `4118–4120` větev pokračuje do teplotního výpočtu, pokud byl nastaven FD36.0, který se následně smaže, nebo pokud FD12.1=0. Pokud FD36.0=0 a FD12.1=1, tato část se přeskočí. Výpočet je doložen v úplných referencích. E1EE je `sat_u16(floor(u16(E0F0)×u8(E24E)/256))`. Druhý vstup E28D je `abs(E253−E254)` na `15570–1557C`. Jeden krok rozdílu odpovídá 0,75 °C v programované škále. Pomocný součin E1EE má známý převod z interní vstřikové veličiny a otáčkového bytu.

Kód používá upravenou teplotu `E122=E254+floor(b×(a+128)/256)`. ROM[101A5] je v porovnaných obrazech nula, ROM[10193] je 91. `E291=min(255,floor(256×455/(2×(E122+364))))`. Základ E0EE se potom váží jako `sat_u16(floor(E0EE×E291/128))` do E0F0. Například syntetický vstup E254=100, b=32 a změna a z 0 na 128 mění E122 ze 116 na 132 a E291 ze 121 na 117. Účinek na výsledný pulz se dál skládá s dalšími součty a mezemi. [Původní instrukční důkaz C11A](../RE_2026-11-03/aux_corrections.md)

### Zachování předchozího E100

`482C` volá `4D98` při FD12.1=0. Pro aktualizaci E100 v této cestě se na `4E02` vyžaduje nastavený FD00.6, při prvním průchodu se pouze nastaví. Všechny větve s vyčísleným novým příspěvkem nebo nulou vedou na `5076`. Tam se připraví 16 diskrétních otáčkových uzlů 10803 a znaménko dosavadního E100 zvolí 11182 nebo 11192. Helper C01E provede přesně `sign(E100)×floor(abs(E100)×v/256)`. Nový podepsaný příspěvek se přidá přes BEEC. Na `45F0` se E100 společně s E10C přičítá do E0E6. Jeden interní krok odpovídá příspěvku v již doložené referenční doméně T1 za neutrálních navazujících korekcí a mimo omezení. Křivky tím mají přiřazený přesný vliv na zachování předchozího stavu. [Vazba do vstřiku](../RE_2026-12-03/audit_e10c_tlak.md)

U **121D8** se zpřesnila i druhá osa. `4DA6` volá 5BA6(E076), výsledek jde do E06A a E06B je jeho horní byte. Stejnou kalibrační proceduru používá běžná cesta E275. Body druhé osy 107F2 tedy odpovídají 2 až 41,5° v programované škále klapky. První osa E002 je v ot/min. Výsledek (m) se uloží do E106 a `E102=sat_s16(u16(m)−u16(previous E106))` přes BFAA. Předtím se E102 kopíruje do E104. Až další váhy a podmínky tvoří nový příspěvek E100. **121D8 zůstává částečná**, protože úplný převod vnitřního stavu E106 na účinek celé stavové větve ještě chybí. [Programovaná škála klapky](../RE_2026-11-05/throttle_controller.md)

Kontrolní skript ověřil 15 instrukčních úseků, data a osy šesti tabulek ve čtyřech obrazech. Zkouška C01E ověřila 1 376 256 kombinací raw vstupu a použité váhy. Vlastní dump má známé mezery FF, takže část větve výpočtu časování je doložená v úplných referencích. [Raw audit](e100_e291_raw.json) · [Reprodukční skript](../../04_Skripty/verify_e100_e291_2026_12_04.py)

## Tři další funkce v teplotním řetězci

U `10C33` a `10E7C` je doložená interpolace z maskovaných ADC vzorků na teplotní byty i to, kdy ECU podrží předchozí hodnotu. Zkouška všech 1024 možných hodnot v každé větvi potvrdila, že horní guard sání nemůže nastat, zatímco u chladicí kapaliny obnoví předchozí byte při vstupu 0–29. `11AD0` určuje přírůstek náhradní teploty o 0,75–3 °C za aktualizaci před stropem; výběr používá interní součin vstřikové veličiny a otáček. [Převod, podmínky a podklady](teplotni_prevod.md)
