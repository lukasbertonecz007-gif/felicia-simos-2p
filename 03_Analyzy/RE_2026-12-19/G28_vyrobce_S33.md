# Kdo vyráběl G28 a co pozná po zapnutí

19. 12. 2026 · Škoda Felicia 1.3 MPI, rok 2000, 136M / AMH · Simos 2P 5WP4326

**Nejsilnější stopa vede k českému výrobci BRISK Tábor a jeho snímači S33.** Přesné přiřazení S33 k `047 907 319 A` a typ polovodiče uvnitř zůstávají otevřené. Pro určení polohy setrvačníku před prvním pohybem nelze spoléhat na úroveň signálu po zapnutí zapalování. U S33 začíná výrobcem popsaný pracovní rozsah na 60 ot/min.

[Co vyhodnocuje ECU](G28_v_klidu.md) · [Dva odečty napětí](../RE_2026-12-18/G28_intervaly.md) · [Oscilogram za pohybu](../RE_2026-12-17/oscilogram_2008.md)

## Od čísla dílu k výrobci

| Co se ověřovalo | Nález | Co z něj plyne |
|---|---|---|
| Číslo kompletního dílu | [OEMVWshop](https://www.oemvwshop.com/047907319a-speed-sensor-p234828/) uvádí `047 907 319 A` pro Felicii 6U i související `047 907 319`. [Škoda-díly](https://www.skoda-dily.cz/nahradni-dil/047907319-snimac-otacek-1-3-evropska-unie-37217.html) uvádí také AMH 50 kW z roku 2000. | Katalogová použitelnost. Z fotografie `8618.jpg` nelze bezpečně přečíst celé číslo a revizi namontovaného kusu. |
| Dobový dodavatel | [Historie BRISK Tábor, rok 1996](https://www.brisk.cz/o-nas/historie) potvrzuje začátek dodávek snímačů otáček do prvovýroby Škody. | Časově odpovídá nástupu MPI. Výrobce u tohoto zápisu neuvádí typ motoru ani číslo dílu. |
| Provedení | Na [fotkách dílu nabízeného jako originál](https://motoplatforma.com/p4586,czujnik-obrotow-halla-oryginal-047-907-319-a-seat-skoda-vw-od-walu-korbowego.html) a v [listu BRISK S33, str. 1](https://www.brisk.cz/content/uploads/2015/07/Brisk-sensors_S33.pdf#page=1) se shodují krátké kovové čelo, jediné oko s kovovým pouzdrem, tvar třípólového konektoru i umístění žluté tečky na boku. | Silná shoda vnějšího provedení. Význam barvy není doložen. Označení čipu nelze z fotografií vyčíst. |
| Další čísla | [Katalog náhrad](https://www.onlinecarparts.co.uk/oenumber/047907319a.html) spojuje `441 041 650 186` s `047 907 319 A`. U několika náhrad uvádí hloubku zasunutí 15 mm. S33 má dle výkresu nejvýše 15,3 mm. | Rozměry jsou slučitelné. U náhrad se liší i uváděný princip snímání. Záměnnost dílů nedokládá stejné osazení. |

Přímou vazbu by poskytl výrobní výkres se zákaznickým číslem nebo potvrzení dodavatele pro daný rok a revizi. Ani shoda s typem S33 by sama neurčila čip ve všech výrobních sériích.

## Zub proti mezeře po přivedení napájení

BRISK u vlastních snímačů výslovně rozlišuje dva principy. Vysvětlivka u TPO na stránce S36 popisuje rozlišení zubu a mezery při zapnutí za nulových otáček.

| Parametr | [BRISK S33](https://www.brisk.cz/katalogy/snimace/snimani-otacek/hallovy-snimace/s33-2) | [BRISK S36](https://www.brisk.cz/katalogy/snimace/snimani-otacek/hallovy-snimace/s36) jako kontrolní příklad |
|---|---|---|
| Princip | Dynamické diferenciální Hallovo snímání | Statické Hallovo snímání |
| Rozsah otáček | 60 až 6 500 ot/min | 0 až 4 000 ot/min |
| Rozpoznání po zapnutí bez pohybu | TPO v listu ani v katalogu není uvedeno | TPO výslovně uvedeno |
| Konektor dle BRISKu | VW 191 900 962 E | VW 1J0 900 962 |

Při diferenciálním snímání lze porovnávat magnetické pole ve dvou blízkých místech. Na hraně leží jedno místo proti kovu a druhé proti výřezu. Uprostřed širokého zubu i uprostřed široké mezery mohou obě místa vidět skoro stejné pole. Rozdíl pak v obou případech vychází blízko nule, ačkoli se absolutní pole liší. Tento princip popisuje [aplikační příručka Siemens k diferenciálním Hallovým obvodům, obr. 3 a 4](https://educypedia.org/library/HALL_IC_AFJFQ.pdf). Zapojení, které používá pouze tento rozdíl, nedokáže bez historie spolehlivě rozlišit oba středy. Konkrétní počáteční úroveň závisí na elektronice.

[Technický list S33 v01, str. 2](https://www.brisk.cz/content/uploads/2015/07/Brisk-sensors_S33.pdf#page=2) udává napájení 4,5 až 16 V, odběr 12 mA při 5 V a dobu náběhu nejvýše 700 ms. **Uplynutí 700 ms nezaručuje rozpoznání zubu v klidu.** Dokument neuvádí počáteční úroveň pro stojící zub a mezeru. Z dolní hranice 60 ot/min nelze určit, při jaké nižší rychlosti přestane konkrétní kus přepínat.

Pro předchozí měření tedy platí, že 0,7 V a 5 V získané při pomalém pootáčení a zastavování nelze přiřadit konkrétním dvěma mechanickým polohám podle napětí samotného. Samostatnou kontrolu napájení mezi kontakty 1 a 3 je nutné oddělit od výstupu na kontaktu 2 vůči 3. Z nízké či vysoké úrovně po zastavení také nelze odvodit chování při novém zapnutí. Předchozí výpočet intervalů zůstává podmíněný.

## Co se podařilo zjistit o čipu

[Přihláška BRISK Tábor CZ255894A3](https://patents.google.com/patent/CZ255894A3/en), podaná 17. 10. 1994, původce Vladimír Lešikar, obsahuje [řez snímačem, obr. 3 a 4 na str. 10 PDF](https://patentimages.storage.googleapis.com/5d/fe/9b/22d815977300ed/CZ255894A3.pdf#page=10). Číslem 1 je označen prstencový magnet, 5 je Hallova sonda a 10 je hybridní obvod. Popis připouští jednu i dvě aktivní zóny. Chybí označení výrobce polovodiče, typ čipu, schéma jeho inicializace i vazba na číslo Škody. Zmíněných přibližně 5 mT nelze použít jako jedinečný identifikátor.

Stejný obecný princip používá více výrobců. Příklady jsou [TLE 4921-3U](https://file.yzimgs.com/335784/2013040109324793.pdf) se čtyřmi vývody obvodu a [Allegro UGS3059KA a UGx3060KA](https://www.allegromicro.com/~/media/Files/Datasheets/UGx3059-60-Datasheet.ashx#page=2) s pěti. Mohou používat externí součástky uvnitř pouzdra snímače. Počet kontaktů konektoru, 5V napájení ani označení Siemens na řídicí jednotce proto neurčují osazený polovodič. U žádného z těchto příkladů jsem nedohledal vazbu na S33 nebo na `047 907 319 A`.

## Dopad na výzkum horní úvrati

Podle BRISKu přechází výstup S33 při náběhu zubu do vysoké úrovně. Jestliže je použit právě S33, náběh kovu na konci výřezu má při předepsaném pohybu odpovídat vzestupné hraně na výstupu snímače. Není tím automaticky určena polarita na vstupu procesoru za obvody ECU.

V listu jsou **maxima** fázového zpoždění +3° pro vzestupnou a +2° pro sestupnou hranu. Vztahují se k hranám zubu. Rovnost elektrické hrany s mechanickou HÚ z nich nevyplývá. Do převodu předstihu na `111BA` se žádný z úhlů nedosazuje. Inventář zůstává **172/184**.

## Dotaz pro technické oddělení BRISK Tábor

Návrh pro [kontaktní formulář výrobce](https://brisk.cz/kontakty/centrala). Žádná zpráva nebyla odeslána.

> Dobrý den, prosím o ověření původního snímače otáček klikového hřídele G28 pro Škodu Felicia 1.3 MPI 50 kW, rok 2000, Simos 2P. Odpovídá zákaznické číslo 047 907 319 A vašemu typu S33? Lišilo se provedení od 047 907 319 bez koncového A?
>
> Lze pro tehdejší provedení uvést výrobce a typ Hallova integrovaného obvodu nebo číslo technické specifikace? Pokud osazení nelze sdělit, stačí potvrzení funkce. Je při napájení 5 V po ustálení napájení a před prvním pootočením zaručen rozdílný výstup na kontaktu 2 uprostřed stojícího zubu a uprostřed výřezu? Pokud ano, jaká je polarita? Pokud ne, je počáteční stav pevný, nebo neurčený do průchodu první hrany? Děkuji.

## Kontrola zdrojů

SHA-256 zkontrolovaných veřejných dokumentů pro případ pozdější změny vydání

- BRISK S33 v01, 2 strany · `17734cacd112f740246db4df3c4fab13060d1b0b80ee12364c3e3dd8b33b4cc0`
- CZ255894A3, 10 stran · `77f9d8a8d995f7b4a40b60f63acd2ac24df2bb0deba3b1fa60c85b7a26909438`
