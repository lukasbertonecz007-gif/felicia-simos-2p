# Návrat vstřiku a tlaková reference ve Felicii 5WP4326

[Novější audit odpojení a návratu dávky](../RE_2026-12-04/audit_odpojeni_a_navrat_vstriku.md) rozepisuje, kdy ECU vstoupí do FD12.5, které compare požadavky zablokuje a jak se vrací do povoleného vstřiku a volnoběhu.

## Čtyři teplotní křivky pro přechodový příspěvek

125AA, 125BA, 125CA a 125DA mají každá osm u16 LE buněk. Helper C4BA/C53E vybírá nejvyšší uzel, který nepřesáhne E253, s ořezem na krajní uzly. Osa 10713 má raw uzly `24,44,64,91,117,144,177,211`, tedy −30, −15, 0, 20,25, 39,75, 60, 84,75, 110,25 °C. Ve vlastním 4326, OK4326, 4329 i 50.TUN jsou všechny hodnoty a osa shodné. [Raw ověření všech čtyř obrazů](e10c_tlak_overeni.json)

| Tabulka | Podmínka s prioritou shora | První uložení | Opakovaný výběr při FD36.4=1 |
|---|---|---|---|
| 125DA | FD1A.2=1 | `49D2` → BF16(E108,v) → E10C | `48D0` → BEEC(E10C,v) → BEEC(výsledek,−E10E) |
| 125CA | FD1A.2=0 a FD32.2=1 | `49F0`, stejný výpočet | `4902`, stejný přepočet |
| 125AA | Oba předchozí 0 a FD12.3=1 | `4A0E`, stejný výpočet | `4934`, stejný přepočet |
| 125BA | Předchozí tři 0 | `4A28`, E10E=v, E10C=BF16(E108,v), FD36.4=1 | Přepočet se třemi náhradními křivkami se přeskočí. |

První volba má ještě bránu **FD36.3=0 a FD36.2=1** na `4896–49AE`. Větev nastaví FD36.3, vynuluje E110 a E290 a vybere křivku. BF16 je pro použitá nezáporná data přesně `min(32767,E108+v)`, kde E108 se bere jako u16. Opakovaná volba se provádí při aktivním FD36.3 a FD36.4. Po případné záměně tabulky vymaže FD36.4 a E110. BEEC je podepsaný součet se saturací. Rozhodující jsou instrukce a jejich operandy, protože Perl tiskne některé RAM bity pod názvy SFR. [Dekódování C166](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf)

### Co stavové bity znamenají v této větvi

- **FD12.5** je stav, ve kterém `7B6A` nastaví FD68.0. Ten ve vyjmenovaných obsluhách CC0/CC3 přeskočí plánování vstřikového compare. Dvě viditelné vstupní větve `772C` a `7766` současně nulují E108/E10C, smažou FD36.3 a načtou E110=20 z ROM 10228. Je doložená vazba na potlačení plánování vstřiku v těchto větvích. [Zkoumané compare větve](../RE_2026-11-04/rpm_limiter_candidates.md)
- **FD36.2** se na `151B2` před aktualizací smaže. `7864` nebo `78D0` ho nastaví při přechodu z FD12.5 do větve vybrané dalšími testy. Při `7824` s FD34.0=0 se zvolí FD12.3. Při FD34.0=1 se na `788C` volí FD12.4 nebo FD12.2 podle srovnání aktuálních E002 s E0D4. To potvrzuje, že korekce E10C může začít při návratu z potlačeného plánování. FD12.3 má i jiné zapisující větve, takže jeho význam nelze zúžit na jedinou událost.
- **FD1A.2** má přímý zapisovač `151D4`, který vyžaduje současně `E24E<47`, `s8(E24F)<s8(ROM[101E8])` a FD34.0=1. Bajt ROM 101E8=0x80 činí podmínku druhého testu nedosažitelnou.
- **FD32.2** na `CA30/CA56` sleduje, zda E27E dosáhlo prahu odvozeného z tabulky 10E2D a dalších korekcí. E27E je odvozené od kladných změn E275 vůči dříve uloženému E276 a historie E27A–E27D. Tím je doložen vztah k rychlé změně polohy klapky. Přesná velikost prahu závisí na dalších stavech na `C9EE–CA2A`.

Na `151CA` porovnává `CMPB RL5,[E24F]` bajty. Následující `JMPR SLE` větev nastavení přeskočí při `s8(ROM[101E8]) <= s8(E24F)`. Při standardním `0x80` je tato podmínka pravdivá pro celý rozsah s8. **Tento konkrétní zapisovač tedy v našich čtyřech obrazech FD1A.2 nenastaví.** Protější větev `151D8` jej vymaže a maska 0x0210 při zápisu celého FD1A na `723C` jej taky vymaže. V prohledaném přímém kódu další nastavující bitovou instrukci nemáme. Výběrová větev pro 125DA existuje a případná aktivace přes nepřímý zapisovač je otevřená.

### Počet průchodů a dávka

Na `15306–15326` při FD12.5=1 a E110>0 roste E108 o ROM[10150]=1 a E110 **klesá** o jeden. Přímo je vidět volání této rutiny na `8D88`. V tabulce obsluh je také pointer z události `0x16` na `1521A`. Naopak v aktivní větvi E10C znamená `48B4 SUB E110,ONES` **zvýšení** E110 o jeden modulo 65536. O tom, že přičtení hodnoty ONES je úbytek, rozhodují bajty `048F` na 15322 a `248F` na 48B4. Mezi příznaky a řízením uplynulého času existují různé události a obsluha fronty. [Fronta a pořadí palivových událostí](../RE_2026-11-04/fuel_factor_paths.md)

Od `495C` se při E110≥4 podepsaný E10C přiblíží k nule o **1** při FD36.4=1 nebo **3** jinak. Pak se E110 vynuluje. Při dosažení nuly či překročení jejího znaménka se vynuluje i E108 a smaže FD36.3. `E290` porovnává s ROM 10195=0, takže větev inkrementu E290 a nastavení FD68.5 zde pro platný byte neprojde. To platí pro čtyři porovnané obrazy.

Na `45F0–4606` se E10C přičítá přes BEEC k E100 a celý podepsaný výsledek se přenese do E0E6 pomocí BF46. Následuje F69C/128, spodní mez 288, výpočet E0E8 a časování v počtech T1. Pro referenční stav s F69C=128, ROM[10194]=0 a mimo saturace nebo spodní mez dává změna E10C o 1 přesně jeden krok T1. Provozní sekundy nejsou z této stavové obsluhy odvozené. Například při teplotním uzlu 20,25 °C, E108=20 a bez dalších zásahů vytvoří 125AA/BA/CA počátečních 60 počtů E10C a 125DA 132 počtů. Jde o výpočet z daných vstupů a nikoli o tvrzení, že se všechny kombinace realizují na motoru. [Přímý důkaz domény T1](../RE_2026-11-04/injection_timer_domain.md)

## E25A a E25B mají tlakovou doménu programu

Na `16D80–16D96` se E258 při překročení dosavadního E25F kopíruje **beze změny** do E25F i E25A. Na `15182–151A0` při FD14.14 program buď načte E25A z E25F při E24E≤13, nebo použije ROM[10190]=196. Na `C574–C5F8` se při FD12.3=1 a nulových E44B/E451 pohybuje E25A o jeden raw krok směrem k E258. Směrem dolů jsou další podmínky, zejména průchod testem úhlu klapky z 10FAE, FD48.3=0 a E24E<131. Pokud některý z E44B/E451 není nulový v aktivní větvi, přejde se na kódovou náhradní hodnotu 196. Při FD12.3=0 se samotné E25A v této rutině nemění. Nakonec se vždy vytvoří **E25B=max(0,E25A−E258)**. BFE8 zde je saturující odečtení, nikoli výběr minima.

Přímé kopie a přírůstky dávají E25A společnou číselnou škálu s E258, **0,5 kPa na krok**. E25A je tlaková reference odvozená ze signálu E258 se stavovým filtrem a náhradní hodnotou. Její shoda s okolním tlakem závisí na provozní větvi. První osa 11448 na 108A8 tak znamená 56–98 kPa v doméně této reference. Druhá osa na 108B1 má 20–104 kPa absolutního tlaku E258. E25B má krok 0,5 kPa rozdílu. Pro 11448 a její otáčkovou váhu 112BA je známý výpočet `q=floor(v×r/256)`, po kterém je příspěvek `q/256` do palivového násobitele při FD12.1=0. [Výpočet násobitele](../RE_2026-11-04/fuel_factor_paths.md)

Převod dodává jednotku také tlakovým osám v `115A8`, `11580`, `1130A` a `11342`. U těchto tabulek zůstává otevřená jednotka nebo konečný účinek výstupu. Absolutní stupně před HÚ nejsou těmito závislostmi určené. [Konsolidovaný inventář](inventar_kalibraci.csv)

[Ověřovací skript](../../04_Skripty/verify_e10c_pressure_2026_12_03.py) kontroluje raw kód, provozní konstanty, hranice s mezerami FF a výsledky lokálního aritmetického modelu. Plná větev v nižší části kódu je doložena v úplných referencích. Na vlastním 4326 se ověřují zachované instrukční úseky a všechna kalibrační data.
