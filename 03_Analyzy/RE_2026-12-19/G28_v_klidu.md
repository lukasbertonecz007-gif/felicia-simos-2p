# G28 047 907 319 A · co pozná při stojícím motoru

19. 12. 2026 · Felicia 1.3 MPI, AMH / 136M, Simos 2P 5WP4326

[Upřesnění měření a reakce J17](G28_J17.md). Klíček zůstal zapnutý a čerpadlo bylo opakovaně slyšet při přechodu na 5 V během otáčení. Hypotéza dvou nezávislých zapnutí uvedená níže se na tyto odečty nevztahuje.

[Navazující průzkum výrobce a čipu](G28_vyrobce_S33.md). Vnější provedení odpovídá BRISK S33. U něj výrobce uvádí dynamické diferenciální snímání od 60 ot/min. Přímé propojení s objednacím číslem Škody zatím chybí.

**Pro 047 907 319 A není ověřeno, zda po zapnutí napájení bez pohybu rozliší zub a mezeru.** Při otáčení je doložené snímání hran. Jedna ustálená úroveň sama neurčí konkrétní zub, válec ani horní úvrať. V prověřené části programu ECU akvizice používá časové rozestupy mezi změnami signálu.

[Ověřovací skript](../../04_Skripty/verify_g28_first_edges_136m.py) · [108 scénářů](G28_prvni_hrany.csv) · [Otisky a kontrola bitů](G28_prvni_hrany.json) · [Předchozí výpočet přípustných poloh](../RE_2026-12-18/G28_intervaly.md)

## Identifikace a napájení

[Katalog originálních dílů](https://www.oemvwshop.com/047907319a-speed-sensor-p234828/) uvádí 047 907 319 A pro Felicii 6U. [Český katalog](https://www.skoda-dily.cz/nahradni-dil/047907319-snimac-otacek-1-3-evropska-unie-37217.html) řadí tento kód mezi Hallovy snímače a přiřazuje jej i k 1.3 MPI 50 kW AMH. Z fotografie použitého snímače nelze přečíst jeho úplné výrobní označení. Číslo náhradního dílu samo neidentifikuje polovodič ani jeho revizi.

| Kontakt snímače | Kontakt ECU | Úloha |
|---|---|---|
| 1 | 62 | napájení z ECU, jmenovitě 5 V |
| 2 | 76 | signál G28 |
| 3 | 67 | signálová zem |

Přiřazení kontaktů dokládají [dílenská příručka Simos 2P, str. 28-5](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf#page=87) a [popis J361](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-siemens-simos2p.php). Servisní kontrola napájení je uvedena pro rozpojenou svorkovnici na vnějších kontaktech. Naměřených 5 V mezi 1 a 3 se zapojeným čidlem odpovídá očekávanému napájení. Neověřuje spínání kontaktu 2. Příručka nestanovuje prahové úrovně pro rozpoznání zubu na stojícím motoru.

## Co je doložené za pohybu

Snímač je proti výřezům setrvačníku na přírubě převodovky. Změny magnetického pole při průchodu hran převádí aktivní snímač na změny elektrické úrovně. Na jednom úseku je vložený rozlišovací zub. V ustáleném modelu vzniká šest hran za otáčku. [Popis mechaniky](https://www.skoda-techweb.cz/clanek.php?id=335) · [Záznam a schéma při 800 ot/min, obr. 127 a 128](https://www.scribd.com/document/554567133/Oscyloskop-cz1#page=56) · [Studie Felicie 1.3 MPI, obr. 1](https://www.combustion-engines.eu/pdf-117280-46474?filename=Computerized-diagnostic-f.pdf#page=3)

Studie z roku 2008 ukazuje obdélníkový průběh s vrcholy přibližně 4,4 V. Autoři oscilogram označili jako vadný. Číslo snímače na tomto autě neuvedli. Z obrázku nelze udělat specifikaci správného výstupního napětí pro 047 907 319 A. Polská příručka připouští přítomnost napětí i po zastavení v obecném výkladu Hallových snímačů. Zkoušku po novém zapnutí u stojícího setrvačníku nedokumentuje.

## Dvě různé otázky v klidu

1. **Po zastavení s nepřerušeným napájením** může výstup zůstat v posledním stavu. To ještě neprokazuje, že by po přerušení napájení dokázal sám znovu určit protilehlou část kola.
2. **Po obnovení napájení bez pohybu** záleží na elektronice snímače. Vlastnost označovaná TPOS (True Power-On State) znamená, že počáteční stav závisí na zubu či mezeře už před první hranou v předepsaném rozsahu podmínek.

Rozdíl je vidět u konkrétních součástek. [Allegro ATS625, str. 2 a 13](https://www.allegromicro.com/~/media/Files/Datasheets/ATS625-Datasheet.ashx#page=13) uvádí funkci při nulové rychlosti, ale při zapnutí má vysoký výstup. [Allegro ATS673/674, str. 11](https://www.allegromicro.com/~/media/files/datasheets/ats673-datasheet.ashx#page=11) popisuje počáteční stav podle zubu nebo mezery a závislost na provedení a podmínkách. Ani jeden z těchto příkladů není identifikací čipu uvnitř G28.

V dohledaných katalozích a popisech pro 047 907 319 A, 047 907 319 a související odkazy na alternativní náhrady chybí výrobní charakteristika výstupu při zapnutí nad stojícím zubem a mezerou. Typ snímače náhrady nelze automaticky přenést na původní díl. Ani spínací hysterezi, dělicí prahová napětí, typ výstupního tranzistoru a polaritu po vstupním obvodu konkrétní desky nelze z těchto podkladů přiřadit s jistotou.

## Co dělá 4326, když přijde první hrana

Všechny zde kontrolované programové úseky jsou shodné přímo ve vlastním čtení 4326, úplné OK4326, AC4329 a 5WP4352. [Manuál C167, kapitola 15.4](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=310) popisuje zachycení časovače při změně úrovně. [Popis portu P2](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=141) propojuje P2.15 s CC15.

- `17D7E → 1705E → 00180 → 0C4A` připraví první stav `0208`. Inicializace nuluje čítač F87D a příznak FD6E.2. `1707C–17080` povolí zachycení obou hran proti T1. Stálá úroveň sama o sobě další hranu nevytvoří. Přechodový děj po připojení napájení nebyl měřen.
- Při události `007C → 0200 → 0208` program založí čas ve F7C4:F7C6. `023E` poté testuje P2.15. Při nízké úrovni nastaví T6 = `1704h` a R1 = 1, při vysoké T6 = `FF4Ch` a R1 = 2. V obou případech postupuje na `0278`. První přečtená úroveň sama neurčila polohu válce.
- `0278` a `035C` získají první dva rozdíly časů. `0440` dopočítá třetí. Hodnota na P2.15 v `048C` rozhoduje, zda se na platné cestě vstoupí do poměrového testu `051A`. Zkoušená cesta tak potřebuje nejméně čtyři zachycené změny. Při neúspěchu se v `06A0` posouvají starší intervaly.
- Samostatné čtení celého portu P2 na `17322` a `1735E` má masku `4700h`. Ta vynechává bit 15. Ověřeno pro všech 65 536 slov u obou masek. Z této rutiny samotné proto nelze získat stav G28. Nejde o tvrzení, že v jiném režimu není možné přečíst fyzický pin.

## Zkouška různých počátečních stavů

Porovnán model s počáteční úrovní odpovídající profilu a modely začínající vždy nízko nebo vždy vysoko. Ve všech třech případech po prvním fyzickém přechodu výstup dále sleduje profil. Při pevné inicializaci se může první fyzická hrana ztratit, protože výstup už má očekávanou novou úroveň. Tyto varianty izolují vliv počátečního stavu. Nesimulují konkrétní polovodič.

| Testovaná inicializace | Rozpoznané vzory v běžné modelové polaritě | Počet fyzických hran do přijetí při startu před hranou č. 2 |
|---|---:|---:|
| Podle polohy | 18 z 18 | 4 |
| Vždy nízká | 18 z 18 | 10 |
| Vždy vysoká | 18 z 18 | 4 |

Číslování v CSV je 0–5, takže index 2 označuje začátek složeného úseku. Pokud už snímač začíná nízko, tato sestupná hrana v modelu nevytvoří změnu. K přijetí musí přijít další výskyt celého vzoru. Rozdíl šesti fyzických hran zde znamená jednu otáčku navíc. Z žádného testu neplyne, že právě tak startuje skutečný automobil.

Celkem 3 průběhy × 6 počátečních poloh × 3 způsoby inicializace × 2 polarity = 108 variant. Každá byla ověřena nad čtyřmi obrazy a třemi počátky časovače. V běžné polaritě prošlo všech 54 variant. Při obrácené polaritě nebyl do 18 fyzických hran přijat žádný z těchto 54 vzorů. Polarita v testu platí na vstupu procesoru. Na pinu snímače ji nelze bez znalosti vstupního obvodu automaticky předpokládat.

Použité průběhy jsou syntetické 48° a 54° a [odečet z roku 2008](../RE_2026-12-17/oscilogram_2008.md) doplněný o chybějící mezeru při předpokladu stejně dlouhých půlotáček. Skript provádí části instrukcí, kontroluje bajty přepínačů a čítače a přebírá existující interpret poměrového testu. Vynechává dlouhé pauzy a vypršení hlídacího časovače, zpoždění periferií a děje při náběhu napájení. Neověřuje skutečnou minimální rychlost ani fyzický start.

## Důsledek pro 0,7 V a 5 V

Pokud by obě hodnoty z kontaktu 2 vůči 3 byly získány bez pohybu po dvou nezávislých zapnutích, se stejným zapojením, po ustálení napájení a se spolehlivými kontakty, svědčily by proti jedinému neměnnému počátečnímu stavu. Tyto podmínky nejsou z dosavadních údajů ověřené. Dvě napětí navíc nepřiřazují kov konkrétní logické hodnotě. Předchozí použití statických odečtů jako možné náhrady spojitého průběhu proto zůstává pouze podmíněným testem.

Rozhodující pro vlastnost TPOS by byl protokol pro identifikovaný díl popisující výstup po opakovaném zapnutí nad známým zubem i známou mezerou před prvním pohybem. I kladný výsledek by sám neurčil úhel vůči HÚ. Inventář zůstává 172/184.

Reprodukce v kořeni projektu příkazem `python -B -X utf8 04_Skripty/verify_g28_first_edges_136m.py`. Skript zapisuje pouze CSV a JSON.
