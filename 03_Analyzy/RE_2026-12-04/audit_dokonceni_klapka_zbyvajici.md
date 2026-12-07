# Dokončení aktivních kalibrací požadavku klapky

Navazující průchod doložil potvrzení a zrušení náhradní polohy `115B8`. Stav **167/184** níže patří tomuto dřívějšímu průchodu. [Aktuální důkazy a stav 168/184](audit_rizeni_klapky.md)

4. 12. 2026. **167 ze 184 identifikovaných tabulkových adres je plně doložených pro uvedené softwarové funkce.** Přibylo šest položek, které tvoří společnou větev od teplotních a otáčkových korekcí k cíli klapky a PWM povelu. [Inventura](../RE_2026-12-03/prehled_inventury.md) · [Raw bajty, osy, kotvy a modelové zkoušky](zbyvajici_aktivni_raw.json)

## Společná cesta v běžné konfiguraci

Událost 11 na 151EA volá 4110. Zpracování vstupních složek vede přes E09A → E094. Poslední část převádí E094 tabulkou 11E5C na E028 a ve zvoleném režimu na E024. Dílčí výstup E044 je porovnán s úhlovou zpětnou vazbou a převeden do PW2. Výstupní PWM a diagnostický význam E044 již uzavírá [dřívější audit ovladače klapky](../RE_2026-11-05/throttle_controller.md).

### 10D35, E09A ve vážené větvi

940C–941C čte 10D35, když je předchozí branou povolená cesta 93E8–93F8. Tabulka je **3×8 u8**, osa E002 v 109E0 má RPM uzly 208/420/890. Osa E253 v 10661 se převádí T=0,75×E253−48 °C. Všech 24 buněk a os je ve 4326, OK4326 a 5WP4352 shodných. AC4329 mění 11 buněk.

Při zvoleném lookupu a okamžitém výsledku v ukládá kód E09C=min(65535,4×floor(E09A×v/256)). V dalších průchodech 93B4–93D2 složí E084, E09E a E0A4 se znaménkovým členem E0A8/E0A6 do E09A. V 93E8–9438 závisí volba mezi tímto zpracováním a kopií E09A na příznacích a dvou nejnižších bitech výsledku teplotní korekce. Aktivní tok vede do E094 v 9440–946A.

### 10E70 a 115A8 doplňují E09A

Ve větvi FD18.15=0 načte 157C6–157CE **10E70** podle E253 a uloží E0A0=256×v. Matice je 6×u8 na teplotní ose 10673 a ve všech čtyřech obrazech má [0,0,0,21,16,0]. Když je bit 0x11.6 nastaven, 9192–919E okamžitě přenese E0A0 do E09E. Jinak nulové E09E obejde změnu a nenulové E09E se snižuje o ROM[1014E]<<(E271) s ořezem na nulu. E09E se přičte do E09A na 93B4. Fyzický význam bitu FD22.6 z této cesty nepojmenovávám.

9348–936C načte **115A8**, interpolující matici 4×4 u8 podle E24E [800,1216,2400,4000 ot/min] a E25A [65,70,80,95 kPa v programované škále]. E25A má stejný převod 0,5 kPa na krok jako E258, protože se kopíruje z E258 nebo se posouvá o jeden krok směrem k němu. Výstup matice se zvětší 32× a uloží do E0A4. Všechny buňky a osy jsou ve 4326/OK/AC/TUN shodné. E0A4 vstupuje s dalšími složkami do výpočtu E09A na 93C2–93D2. Cesta je podmíněná FD4C.4 a výběrem E0AC/E0AE.

### 10D65 škáluje E094 podle IAT

Dispečer 15584 při E2CF=4 volá 1593A. Na 15962–15976 se načte **10D65** podle E254. Jde o šestibodovou u8 křivku na uzlech 24/51/77/104/144/184 raw IAT. Buňky jsou [115,119,124,128,134,141]. Diagnostický převod E254 je T=0,75×E254−48 °C.

946E–949C aplikuje váhu E26E na E094: násobení, půlení po raw výsledku se saturací, a následné podepsané přičtení F695. Je to úplný podmíněný výpočet v request doméně. Zdroj přímé fyzikální jednotky E094 je jiný řetězec, ale downstream převod na cílový úhel je uzavřený.

### 11914 omezuje pokles E094 po krocích

Ve větvi STKUN.3=1, při nulovém E096 a průchodu 94BE–94D6, načte **11914** podle E253. Osm buněk na stejné coolant ose je [1,1,1,3,5,10,15,15]. Uloží E096=256×v v interních počtech.

Když E098>E094, kód vypočte candidate=E098−E096. Pokud candidate zůstává striktně nad E094, uloží jej do E094 i E098. Pokud candidate dosáhne nebo klesne pod E094, vymaže E096 a v tomto průchodu E094 nepřepíše. Hodnota tabulky tak určuje krok na jedno vykonání rutiny, nikoli délku času. Upravený E094 pak vstupuje do 11E5C.

### 11E5C převádí E094 na cílový úhel

9514–9528 interpoluje **11E5C**, 8×u16 LE, na ose E094 [0,6554,13107,19661,26214,32768,49152,65535]. Buňky jsou [0,1205,2411,3616,4821,6215,9862,13149]. Výstup E028 je v programované úhlové škále **raw/512°**, tedy rozsah 0–25,68164° podle vlastní konvence firmware.

952C–95C6 vybírá E024 podle DPP1.9, DPP1.11, SP.0/.1, PW2.0 a aktuálního E275. V běžné větvi se uplatní ROM[101E5]=4 jako hysterézní krok. SP.2 následně povoluje samostatné přibližování E026 k E024 s koeficientem ROM[103CA]=655. To je úplný software-defined převod a volba PWM cíle. Jednotka E094 je však stále interní. Mechanická poloha klapky a živé dosažení E024 nebyly pozorovány.

## Stavy ostatních 17 částečných adres

Inventura obsahuje 17 zbývajících částečných kandidátů. Tato tabulka je aktuální rozdělení po uzavření 10D35, 10D65, 10E70, 115A8, 11914 a 11E5C.

| Důkaz ze sériových obrazů existuje, chybí uzavřený endpoint | Mimo doloženou sériovou větev | Chybí fyzická nebo konkrétní aktivace |
|---|---|---|
| **10D24** zapisuje F690, přímý čtenář v executable kódu se nenašel. | **10D71** potřebuje FD1A.2, jeho přímý setter je ve všech sériových obrazech nedosažitelný. | **111BA** je základní mapa, ale převod na absolutní °BTDC vyžaduje fyzickou nulu capture vůči HÚ. |
| **10D29** zapisuje E2CE, další executable reader se nenašel. | **10E76, 11488, 11514, 118F0** patří k větvi FD18.15=1. Běžný loader vybírá FD18.15=0; tato sada není v sériové konfiguraci aktivně vybraná. | **115B8** může pod FD2A.0 zapsat odhad do E275, ale jeho aktivátor nebyl prokázán. |
| **10D31** časuje FD30.0. Doložený další účinek je blokace opakovaného založení stejného čítače, ne endpoint regulace motoru. | **10FA8** má všechny buňky 255, takže byte vstup E019 nikdy nepřevýší práh. | **125A6** je v součtu fázových slotů, ale sériová konfigurace FD28.4 nepovolí. |
| **10DE1** aktivně snižuje readiness čítač. Kadence volání do reálného času a přechod do readiness stavu zůstávají otevřené. | **11406** předává svůj podmíněný výsledek do R6. Přímý producent FD1A.3 je blokovaný podmínkou nad byte rozsahem. | **125DA** má doložené čtení i přičítání do dávky, ale přímý setter FD1A.2 blokuje s8(E24F)<−128. Nepřímý aktivátor není ověřen. |
| **11A10** je 36 buněk FF. Doložený spotřebitel mění měřicí stav, nikoli potvrzený fuel/spark endpoint. |  |  |
| **11E3C** vrací 3000 a zapisuje F6FE/E1DA. Další konkrétní reader E1DA se nenašel. |  |  |

Tabulka 11E5C nyní uzavírá převod E094→E028 v programovaných stupních; neurčená role E094 je hranicí funkčního modelu, ne chybějícím přístupem k ROM nebo tvaru lookupu. Číslo 167/184 popisuje jen identifikované kandidáty a zavřené software functions, nikoli úplnost veškerého nepřímého adresování.

[Reprodukční skript](../../04_Skripty/verify_remaining_throttle_request_2026_12_04.py)
