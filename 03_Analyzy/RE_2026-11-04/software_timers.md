# Nepřímé časovače: jednotka10D31 a zapnutí palivové korekce

5. 11. 2026. [63 raw kotev ve třech obrazech a kontrola děličů](software_timers.json), [cílený výpis](fuel_factor_probe/targeted_listing.tsv), [reprodukční skript](../../04_Skripty/verify_software_timers_2026_11_05.py). Offline rozbor; BINy, ECU a auto se neměnily.

## Zdroj softwarového taktu

VektorE8 vede na3A40, obsluhuCC26. Na3A44 se compareCC26 zvýší o250. Konfigurace1743C nastavujeCC26 do compare režimu1 naT8: BFLDH bitoff93/CCM6, data0D/mask0F. Na1746E je T8 nastavený do timer režimu s děličem64. Přerušení je povolené:17436 D180 je **EXTR#1**, následující17438 E6BA5B00 proto zapisuje ESFR F174/CC26IC=0x5B s IE=1. Starý Perl výpis mylně tiskne EXTR#0 a následně normální SSCRIC. Pět těchto IRQ vytváří základní softwarový příznakFD4C.5: čítačF85F jde0→1→2→3→4, potom se příznak nastaví a čítač vynuluje.

Scheduler179C4–179CA příznak spotřebuje a zavolá177EA. Základní krok je tedy **1250 počtůT8**. Tři další děliče2/20/200 vytvářejí nominální odpočítávací kroky2500/25000/250000 počtůT8. Při nominálnímT8=4µs je to10/100/1000ms. Model2000zdrojovýchIRQ dal400základních volání a200/20/2volání bank.

FD4C.5 je jediný bit: při pomalé obsluze může několik zdrojových příznaků splynout. Převody proto popisují **nominální plánované zpoždění**, nikoli změřený wall-clock interval nebo garantovanou latenci callbacku. Skutečné sekundy závisejí na taktuT8; části celého CC26 ISR jsou ve vlastním dumpu přerušené FF bloky, takže úplná cesta používá OK/AC reference.

## 10D31 je skutečně časovač

Rutina177EA na17848–17880 prochází12u16 čítačů odF6DE. **F6E8 je index5**. Nenulový čítač se sníží o1; při přechodu na0 se načte far callback z85C4+4*i a zavolá přes17FEC. Pro index5 má file185D8 pointer `F4 96 00 00`, tedy96F4. Ta provede `BSET FD30.0` a vrátí se.

Dosavadní popis samotného nenulového testu v96F8 byl proto neúplný: numerický konzument existuje, používá **vypočtený ukazatel** místo přímého operanduF6E8. Počet ze10D31 se násobí4, a jeden odpočítávací krok má2500počtůT8. Přesná softwarová normalizace je:

```text
F6E8 = 4 * interpolovaný_raw
plánované zpoždění = raw * 10000 počtůT8
nominálně raw * 40ms, pouze pokud T8 krok=4µs a scheduler včas obsluhuje příznaky
```

| RPM uzel |1216|2496|3200|4896|
|---|---:|---:|---:|---:|
| own/OK raw |128|128|160|180|
| own/OK nominální zpoždění |5,12s|5,12s|6,40s|7,20s|
| AC raw |88|96|120|135|
| AC nominální zpoždění |3,52s|3,84s|4,80s|5,40s|

F6E8 se plní jen přiFD12.0=0, FD34.0=1, FD30.0=0 a původnímF6E8=0. Ostatní popsané cesty jej mohou resetovat. **Fyzikální význam výslednéhoFD30.0 ještě není přiřazený**; tabulka je nyní doložené zpoždění do tohoto bitu, nikoli automaticky zpoždění konkrétního akčního členu. [Původní detail přímých větví](f6e8_downstream_audit.md).

## 10CE0: práh velkého otevření klapky podle RPM

Nový objekt je16u8, **diskrétní**. CAB8 používá C50A pro u16 RPM osu1099A a C532 pro tabulku10CE0; neprovádí interpolaci. Prvních14uzlů má149, poslední dva144. Podle diagnostické škályE275 jde o74,5° proE002<5216RPM a72° od5216RPM. Rovnost prahu projde.

Kód CAB8 mažeFD16.10 při menším otevření, E24E<31 (první kvalifikovaný RPM bin992), E253<104 (30°C), FD36.15=1 nebo ve zvláštní větviFD34.0=1. V této cestě se nepoužívá E258/tlak. Jde o softwarovou kvalifikaci podle úhlu klapky a dalších stavů; samotné splnění prahů nezaručuje okamžité nastavení bitu.

## Chybějící setterFD16.10 je callback další časovačové banky

F726 je index7 v banceF718. Tato banka se odpočítává jednou za200základních kroků, tedy250000počtůT8, nominálně1s. Callback zfile18658 jeCBFC, který naCC08 nastavíFD16.10 a při novém vstupu může inicializovatF720.

CAB8 připravuje F726 zROM101CC=1 neboROM101CB=110 podle stavových podmínek a latch bitůFD08.B/.C. Zvláštní větev používá E24E>81 a<109 a E000>10692 a<11793. **E000 není RPM**: na17672–1767E jde o saturující čítač inkrementovaný po20základních krocích, jen přiFD22.3=1, resetovaný na7AB8. Při souvisle povoleném inkrementování odpovídá nominálně100ms/krok. Fyzický důvod těchto větví a okamžik posledního resetu se zde nepojmenovávají.

Nominalita1/110s vyplývá z časovačové banky, ale skutečné čekání závisí také na reload/latch podmínkách, resetu, fázi a včasné obsluze scheduleru. Nelze je zaměnit za jednoduchý univerzální „full-load delay“. [Úplné parametry a hranice](software_timers.json).

## Vazba na10C50

FD16.10 řídí cíl rampyE0FE z10C50. Přímé prahy pro velké otevření a časovačový setter tedy doplňují dřívější čistě aritmetický popis. Po doběhnutí rampy přispívá10C50 do násobitele v/256; stock23 znamená8,984375procentního bodu, maximumTUN31 znamená12,109375. [Přesná normalizace a neutrální reference](fuel_factor_paths.md).

Primární registrový/časovačový podklad: [Infineon C167CR/SR User's Manual](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf), tabulka5-1 a strany15-5/15-11 (T7/T8, CCM6, ACC26); formátyBFLDH/BFLDL, EXTR a flagyMOV podle [C166 ISA](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf).
