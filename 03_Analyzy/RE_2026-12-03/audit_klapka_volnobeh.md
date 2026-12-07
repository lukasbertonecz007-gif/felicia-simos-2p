# Audit map klapky, volnoběhu, teplotních převodů a prahů

3. 12. 2026. Účelem je rozlišit tabulky, u nichž program vrací hodnotu s doloženou fyzikální nebo programovanou jednotkou, od tabulek, jejichž výsledek se ztratí v interním stavu. Zahrnuty jsou tabulky 4326 v cestě klapky, volnoběhu, teplotního převodu čidel a limitů zatížení. Jedna AC odlišná matice, která pokračuje do společné fázové větve, je zahrnuta na hranici rozsahu. Obecné palivové korekce a zapalovací mapy mají vlastní audity.

## Kritérium

Stav **ověřeno v jednotkách** znamená, že jsou doložené bajty a tvar tabulky, deskriptor os, výpočet v místě volání, výstupní fyzikální nebo programovaná jednotka a podmínka výběru. Kódová podmínka dokládá výběrovou větev. Sama o sobě nedokládá, že byla za jízdy aktivní.

Stav **částečně určeno** znamená, že tabulka má ověřený rozměr, osu a návaznost do RAM nebo dalšího výpočtu, ale její hodnota končí v interní veličině s neznámou velikostní jednotkou nebo neznámou dobou aktualizace. Tato kategorie zahrnuje i přesně spočítaný gain, pokud jeho vstupní složka nemá doloženou fyzikální nulu a jednotku.

Soubor [katalogu 67 tabulek](../RE_2026-11-04/combined_lookup_objects.json) je inventář. Tento užší audit zahrnuje **33 tabulkových kandidátů** z výše uvedeného okruhu. Z nich **16 má ověřený převod výstupu do jednotky nebo přesné bezrozměrné škály** a **17 má doložené použití, ale otevřenou výslednou jednotku či fyzickou roli**. To neříká, že máme živě ověřených 16 funkcí motoru.

## Vstupní převod teplotních čidel

Obě matice jsou 16×u8. V nich nalezené hodnoty byly porovnány ve vlastním 5WP4326, OK4326 a AC4329. Jejich adresy, osy, všechny buňky a SHA jsou v [aux_corrections.json](../RE_2026-11-03/aux_corrections.json).

| Offset | Vstup a osa | Výpočet a výstup | Stav |
|---|---|---|---|
| `10C33` | `(F7AE & 0x3FF) >> 2`. Osmibitový index proti ose `105F5`, uzly 4, 7, 11, 15, 20, 27, 36, 48, 65, 86, 111, 139, 168, 194, 215, 232. | Větev `15360–15372` volá C264 a C3A8, ukládá výsledek do E254. Diagnostika uvádí teplotu nasávaného vzduchu `0,75 × E254 − 48 °C`. Po převodu běží validace, držení předchozí hodnoty a další stavové filtry. | **Ověřeno v jednotkách** pro převod do E254 při úspěšném lookupu. Snímač, jeho typová charakteristika a elektrická linearita samostatně proměřeny nebyly. |
| `10E7C` | `F7B0 & 0x3FF`. Desetibitový vstup se hledá proti u16 ose `10A52`, uzly 26, 52, 64, 82, 109, 137, 181, 244, 398, 500, 597, 720, 808, 874, 933, 972. | Větev `1542A–15456` připraví F66F přes C2B4 a volá C3A8. Výsledek se zapíše do E253. Diagnostika uvádí teplotu chladicí kapaliny `0,75 × E253 − 48 °C`. Následují meze, předchozího cyklu, synchronizace a jiné náhrady. | **Ověřeno v jednotkách** pro převod do E253 při úspěšném lookupu. Platnost konkrétního vstupu během provozu bez měření netvrdím. |

Osy převodu jsou surové ADC hodnoty, nikoli volty ani ohmy. Diagnostický výstup dovoluje převést byte E253/E254 na programovanou teplotu. Tím není potvrzena přesnost živého čidla.

## Mapy s ověřenou výstupní jednotkou

| Offset a formát | Osa | Doložený výstup a výběr | Výsledek |
|---|---|---|---|
| `10C28`, 3×u8, interpolující | `105E8`, E275 = 3, 11, 64 raw, tedy 1,5°, 5,5°, 32° při 0,5°/raw. | Tři hodnoty 156 se převedou přes E24E×32. V dané prahové větvi každý uzel udává 4 992 ot/min. Caller je podmíněn FD26.9, FD48.3 a dalšími omezovači. | **Ověřeno v RPM** jako výchozí omezovací práh. Konečný práh modifikují další větve. [Důkaz prahů](../RE_2026-11-04/rpm_limiter_candidates.md) |
| `10C2B`, 8×u8, interpolující | `105EC`, E252, surové uzly napětí 49, 63, 77, 92, 107, 122, 138, 153. | C042 násobí podepsaný povel vztahem `clip_s16(sign(x) × floor(abs(x) × v / 128))`. Všech osm buněk je 128, tedy v této tabulce přesná jednotka. | **Ověřeno jako bezrozměrný gain 1.** Celá větev regulátoru má samostatné provozní hradla. [Regulátor klapky](../RE_2026-11-05/throttle_controller.md) |
| `10CE0`, 16×u8, diskrétní | E002, otáčky 448 až 5856 ot/min. | Při výběru pro palivovou korekci vrací 149 raw do prahu E275, což je 74,5°, a od 5216 ot/min vrací 144 raw, tedy 72°. Rovnost rychlostního uzlu 5216 volí horní pásmo. Samostatný časovač a stavové podmínky rozhodují, zda se korekce použije. | **Ověřeno jako úhlový práh** pro kvalifikaci režimu velkého otevření klapky. [Podmínky režimu](../RE_2026-11-04/software_timers.md) |
| `10D55`, 4×u8, interpolující | E253, raw 24, 77, 117, 197, tedy −30, 9,75, 39,75, 99,75 °C. | Větev `155BC–155D0` uloží práh F68B. Vzorkuje E24E ve škále RPM/32. Čtyři buňky 22 proto dávají 704 ot/min. Větev je součást podmíněné teplotní korekce. | **Ověřeno jako práh 704 ot/min** v této větvi. Dosažitelnost a úplný fyzický účel větve se neměřily. [Volání a raw matice](../RE_2026-11-05/ac_lookup_paths.md) |

`10D31` je další 4×u8 interpolující křivka na E24E uzlech 1216/2496/3200/4896 ot/min. Výsledek se násobí čtyřmi do čítače F6E8. Softwarový čítač se obsluhuje v periodických krocích po 2500 počtech T8, takže raw buňka nominálně odpovídá raw×40 ms při T8=4 µs. Po doběhu callback nastaví FD30.0. Jednotka časového členu je doložená podmíněně na timer clock, ale fyzický účel FD30.0 není určen. Tato mapa proto zůstává mezi částečně určenými kandidáty. [Čítač a stavové podmínky](../RE_2026-11-04/software_timers.md)

Tento zpožďovací profil se čte jen při FD12.0=0, FD34.0=1, FD30.0=0 a původním F6E8=0. Při stejné tabulce mění varianta 4329 hodnoty 128/128/160/180 na 88/96/120/135. Rozdíl mění plánovaný čas nastavení FD30.0. Význam samotného příznaku zůstává nepojmenovaný.

## Převod cíle klapky a PI řízení

| Offset a formát | Osa | Výstupní výpočet | Stav |
|---|---|---|---|
| `11E5C`, 8×u16LE, interpolující | E094 jde proti word ose `10A86`, 0 až 65535. | Matice vrací E028. Kalibrační a diagnostická konvence dává výstup `raw / 512 °`. Normalní cesta jej podle stavů přenese do E024 jako cíl. E094 zůstává interní a má neznámou fyzickou nulu i rozsah. | **Ověřeno v programované stupňové škále jako převod tabulky na požadovaný úhel.** Rovnost mezi tímto cílem a skutečnou polohou klapky nebyla měřena. |
| `12488`, 8×u16LE, interpolující | `10B34`, chyba E04C v biasované škále. Po samostatných půleních E024/E022 má raw chyba krok 1/256°. | Hodnoty se odečtou od 32768 a převedou na normalizovaný P příspěvek v procentních bodech povelu, než se přičtou do řízení. | **Ověřeno jako normalizovaný proporcionální příspěvek.** Konečný výstup omezuje součet a stavové hradlo. |
| `12478`, 8×u16LE, interpolující | `10B22`, stejná reprezentace chyby a krok 1/256°. | Bias 32768 se odečte a výsledný I příspěvek se mění o normalizované procentní body na jeden povolený výpočetní krok. E048 je omezen word mezemi ±22938, tedy přibližně ±70,0012 %. | **Ověřeno jako normalizovaný inkrement integrátoru.** Není to přímé měření procenta zdvihu serva. [Obě křivky a PWM cesta](../RE_2026-11-05/throttle_controller.md) |

## Základní mapy požadovaných volnoběžných otáček

Všech šest tabulek níže je u16 little-endian 1D interpolace podle společné osy `10673` a E253. Raw body 24, 44, 64, 91, 117, 171 představují podle diagnostického převodu −30, −15, 0, 20,25, 39,75 a 80,25 °C. Hodnoty tabulek jsou v RPM.

| Offset → cíl RAM | Výběr | Hodnoty od −30 °C do 80,25 °C | Status |
|---|---|---|---|
| `11DE0 → E0D2` | FD18.15 = 0, následná maska FD18&0x50=0 | 1150, 1050, 940, 900, 820, 790 RPM | **Ověřeno v RPM**, před sloučením a rampou. |
| `11DEC → E0DA` | FD18.15 = 0, maska FD18&0x50=0x10 | 1136, 1056, 944, 944, 944, 944 RPM | **Ověřeno v RPM**, interní stavové bity částečně pojmenované. |
| `11E24 → E0D2` | FD18.15 = 1, maska 0 | 1160, 1120, 1056, 992, 912, 800 RPM | **Ověřeno v RPM**, přesný fyzický název varianty FD18.15 neznámý. |
| `11B36 → E0D8` | FD18.15 = 1, maska 0x40 | 850, 850, 850, 850, 850, 855 RPM | **Ověřeno v RPM**, maskovaný bit FD18.6 nemá fyzický název. |
| `11E30 → E0DA` | FD18.15 = 1, maska 0x10 | 1039, 1004, 946, 889, 817, 717 RPM | **Ověřeno v RPM**. |
| `11B2A → E0DC` | FD18.15 = 1, maska 0x50 | 1160, 1120, 1056, 992, 912, 800 RPM | **Ověřeno v RPM**. |

Cílový E0D0 vzniká sloučením vybraných složek do E0E0, zpožděnou rampou E0DE a zápisem E0D0=E0DE>>2. Diagnostická skupina 008 potvrzuje škálu požadovaného volnoběhu. Proto je doložena jednotka i význam cíle, zatímco skutečné otáčky motoru závisejí na řadiči a režimu. Při FD18.15=0 jsou E0D8/E0DC z této větve nulové. [Kompletní výběr a následné meze](../RE_2026-11-04/idle_targets.md)

### Napěťové minimum volnoběhu

Tabulka `11E18` je 6×u16LE, diskrétní. Napěťové uzly E252 jsou raw 108, 111, 116, 118, 124, 129, tedy 10,8 / 11,1 / 11,6 / 11,8 / 12,4 / 12,9 V. Hodnoty jsou 900 / 850 / 800 / 780 / 780 / 780 RPM. Kód vypočte dočasný R9, ale jeho zápis jako dolní meze E0D0 je podmíněn `E253 < ROM[1017C]`. U všech tří obrazů je ROM limit 0, E253 je unsigned byte. Větev zápisu tedy při běžné doméně nikdy neprojde. Samotné lookup tělo je **ověřeno v RPM**, ale jeho zamýšlený účinek je uloženou konfigurací zablokovaný. Nelze ho započítat jako aktivní napěťovou kompenzaci. [Raw test guardu](../RE_2026-11-04/idle_targets.md)

## Částečně určené složky požadavku klapky

Společná chladicí osa `10673` má šest uzlů −30 až 80,25 °C. Níže uvedené teplotní křivky jsou všechny u8 a interpolující. Když výstup jde do E08C/E090/E08E/E092/E0A0, kód jej zvětší 256krát. Výpočet přes E094 a `11E5C` pokračuje až do stupňového cíle, ale protože fyzická jednotka E094 není přiřazena, počet stupňů příspěvku jednotlivé buňky není určen.

| Offset | Selector a cíl | OK4326/4326 raw body od −30 do 80,25 °C | Jednotka výsledku | Stav |
|---|---|---|---|---|
| `11514` | FD18.15=1, E08C při FD18&50=0 | 0,0,0,0,0,0 | 256 interních jednotek na raw | Částečně, tato složka je nula. |
| `118F6` | FD18.15=1, E090 při FD18&50=0x10 | 79,72,60,45,36,10 | ×256 | Částečně. |
| `11488` | FD18.15=1, E08E při FD18&50=0x40 | 0,0,0,0,0,0 | ×256 | Částečně, tato složka je nula. |
| `118F0` | FD18.15=1, E092 při FD18&50=0x50 | 0,0,0,0,0,0 | ×256 | Částečně, tato složka je nula. |
| `10E76` | FD18.15=1, rezerva E0A0 | 0,0,0,0,0,0 | ×256 | Částečně, nula jen v rezervním příspěvku. |
| `1151A` | FD18.15=0, E08C při FD18&50=0 | 102,64,49,27,17,0 | ×256 | Částečně, AC4329 má tři změněné body. |
| `1148E` | FD18.15=0, E090 při FD18&50=0x10 | 140,107,70,49,35,11 | ×256 | Částečně. |
| `10E70` | FD18.15=0, rezerva E0A0 | 0,0,0,21,16,0 | ×256 | Částečně, přes E09E a další podmínky. |
| `118FC` | obě větve, přírůstek E0C6 | 31,26,23,20,20,12 | přímý interní krok rampy | Částečně, kroková perioda neznámá. |
| `11902` | obě větve, přírůstek E0C8 | 31,26,23,20,20,12 | přímý interní krok rampy | Částečně, kroková perioda neznámá. |

Matice `115A8` je interpolující 4×4 u8. Osy jsou E24E RPM 800/1216/2400/4000 a E25A raw 130/140/160/190. Výsledek se násobí 32 a ukládá jako E0A4 do další složky požadavku. Diagnostika identifikuje E25A jako korekční signál výšky, ale nedává mu fyzikální jednotku, takže absolutní význam osy ani cíle zůstává částečný.

`10E64` a `10E6A` jsou dvě 6×u8 RPM křivky na 800/1216/1696/2600/4500/5200 ot/min. Při FD18.15=0/1 se vybraná hodnota násobí 256 a přidá do E0A2. E0A2 pak vstupuje do vybrané E08C/E08E/E090/E092 složky. Vazba na vnitřní požadavek je doložená, krok do finálních stupňů nikoli.

Matice `10D35` je 3×8 u8. Osy jsou E002=208/420/890 ot/min a E253=−30/−15/0/20,25/39,75/60/84,75/110,25 °C. Při FD4C.4 a alespoň jednom FD12.0/.1 vrací gain v poměru raw/256 a ukládá `min(65535,4×floor(E09A×raw/256))` jako E09C. Obě FD12.0/.1 nulové vedou přímo. E09A zahrnuje korekci E0A8 spojenou s regulátorem volnoběhu, ale neznáme jeho jednotku. Proto jde o přesně ověřený vnitřní gain se známými podmínkami, ne o jednotku zdvihu nebo průtoku. [Větev a matice](../RE_2026-11-05/idle_gain_10D35_e09a_chain_2026-11-05.md)

`10D59` je 8×u8 interpolovaná podle podepsaného E24F s biasem 128. Volající spočte `raw×256 + 0x8000` do R9. Podle stavových bitů a porovnání s E0C4 zapisuje další slovní cíl E0BA. E24F v tomto volání nemá doloženou fyzikální škálu a výsledný účinek limitu není pojmenován. Katalog zná jeho spotřebitele, ale tuto tabulku nelze označit za ověřenou mapu otevření klapky.

Matice `11570` je na hranici rozsahu. Jde o 4×4 u8 s osami E002=1152/1400/2800/4000 RPM a E253 raw=51/77/104/144, tedy −9,75/9,75/30/60 °C. Větev odečte 128 a přičte výsledek do R6, potom pokračuje přes E1E4 do fázového handleru 8836. Jednotka R6 v tomto kontextu zůstává neznámá. Tabulka je vedena jako částečně určený sousední kandidát a má devět buněk změněných v 4329.

## Počty a mez závěru

Z 33 vymezených kandidátů v této části má 16 map jednotku výstupu nebo přesnou bezrozměrnou škálu. Těchto 16 tvoří dva převody čidel, tři prahové nebo gainové tabulky, sedm idle target tabulek, jedna cílová úhlová křivka a dvě PI křivky. Ještě u nich jsou podmínky použitelnosti či pozdější zásah popsány samostatně. Zbylých 17 kandidátů má přesné raw a vnitřní napojení, ale nemá doloženou výslednou fyzikální jednotku, účinek celé stavové větve nebo časový krok. Žádné z těchto čísel neoznačuje úspěch live testu.

Hlavní výstupní reporty popisují mapy 11EAC a 50.TUN v samostatných dokumentech. Z této skupiny nelze vyvodit absolutní předstih. Rozdíl mezi kódovou změnou, vypočteným požadavkem, stavovým cílem a fyzickým pohybem klapky zůstává pro statický audit zásadní.

[Názvy a jednotky diagnostických signálů](../RE_2026-11-03/diagnostic_value_chain.md) · [Kompletní idle target větev](../RE_2026-11-04/idle_targets.md) · [Prahové stavy a RPM](../RE_2026-11-04/rpm_limiter_candidates.md) · [Katalog všech 67 objektů](../RE_2026-11-04/combined_lookup_objects.json)
