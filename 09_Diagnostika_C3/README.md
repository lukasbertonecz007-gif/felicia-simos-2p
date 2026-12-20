# Felicia Log C3 · 1.0

**[Automatický sběr na notebooku](SBER.md)** používá samostatné [FeliciaDiag-Sber.exe](FeliciaDiag-Sber.exe) se stejným firmwarem. Kroky níže se týkají původní aplikace s ruční volbou portu a měřicích skupin.

Samostatná měřicí verze pro Škodu Felicia 1.3 MPI, Siemens SIMOS 2P a převodník ESP32-C3. Kód převodníku vychází z [Lukášova firmwaru V0.5.0](https://github.com/lukasbertonecz007-gif/Diagnostika-Felicia-1.3MPI-arduino-/blob/77783b7e7a4066c4b408a469ce9657bc96559828/arduino/Diagnostika_Felicia_KLine_ESP32/Diagnostika_Felicia_KLine_ESP32.ino). Počítačová část využívá offline profil 409.1 pro 047906030N a data sériové 4326 a V3. Vydání je lokální, bez změny původního repozitáře a původní aplikace.

## Co jde udělat hned bez auta

1. Rozbal celý balíček do vlastní zapisovatelné složky ve Windows. Spusť FeliciaLog.exe. Otevře se místní stránka v prohlížeči. Okno programu ponech spuštěné. Pokud se prohlížeč neotevře, adresa je v okně programu.
2. Vyber **První záznam · volnoběh** a **Ukázka bez auta**. Ukázka nepoužívá COM. Vytváří zrychlenou sadu vymyšlených dat včetně skupin 015 a 016. Hodnoty z auta ukládáme do oddělených složek AUTO.
3. Přepínej veličinu nad grafem, zkontroluj hlavičky skupin a otevři složku záznamu. Ukázku lze zastavit. Tlačítko **Ukončit** zastaví relaci i program.

## Před prvním skutečným měřením

- Skutečné čtení vyžaduje firmware **FeliciaLogC3** z tohoto balíčku. Původní aplikace používá jiný protokol. Dokud převodník nepotvrdí přesnou zprávu FL1, nový program vysílá po USB jen otazník a konec řádku. Při rozpoznání původní verze 0.5.0 se zastaví.
- Soubory ve Firmware_ESP32C3 jsou výhradně pro ESP32-C3 se 4 MB flash. Sloučený obraz obsahuje i zavaděč a tabulku oddílů. Nepatří do motorové ECU ani do programátoru paměťových čipů. Program převodník sám nepřehrává. Před případným nahráním ověř konkrétní desku a port, odpoj K-line od auta a uschovej původní firmware a data.
- Použij stávající funkční převodník. UART1 TX je GPIO 4, RX GPIO 5, LED na GPIO 8 svítí při LOW. Rozhodují konstanty ve zdrojovém kódu a [návod k převodníku](https://github.com/lukasbertonecz007-gif/Diagnostika-Felicia-1.3MPI-arduino-/blob/77783b7e7a4066c4b408a469ce9657bc96559828/PREVODNIK_ESP32_ZPROVOZNENI.md). Zastaralý komentář 2/1 v původním souboru je s nimi v rozporu. Nic nepřepojuj na 2/1. Automobilová K-line vyžaduje předřazený převodník. Nepřipojuj palubní napětí na GPIO.
- Překlad používá Arduino ESP32 3.3.7, ESP32C3 Dev Module, [USB CDC On Boot](https://docs.espressif.com/projects/arduino-esp32/en/latest/tutorials/cdc_dfu_flash.html) zapnuté, USB 115200 a [UART](https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/serial.html) 9600 8N1 po pomalém připojení k adrese 01. Očekává se původní polarita a místní echo. Převodník se bez výzvy počítače nepřipojuje.
- Při vývoji nebyl použit skutečný port ani auto. Offline zkoušky nezaručují časování, elektrickou odezvu, verzi řídicí jednotky ani kvalitu spojení konkrétního auta.

## První návštěva auta

1. Auto bezpečně odstav venku. Zavři ostatní programy používající převodník. S připojeným a ověřeným převodníkem a zapnutým zapalováním zvol **Najít porty**. Vyber pouze jeho port. Žádné automatické zkoušení ostatních zařízení neprobíhá.
2. Vyber **Pouze identifikace** a **Spustit čtení**. První kontrolu proveď při stojícím motoru. Ověř celý vrácený text. Pro jiné číslo než 047906030N skončí i ostatní profily po identifikaci. Číslo jednotky nedokáže samo určit verzi čipu. Pokud nevíš, která je v autě, nech **Neznámá**.
3. U zahřátého motoru ve volnoběhu vyber **První záznam · volnoběh**. Výchozích 30 sekund je na každou skupinu, tedy přibližně dvě a půl minuty plus čas spojení. Postupně proběhne identifikace, čtení závad, 005, 004, 007, 011 a 012. Při chybě spojení nebo závadě nejdřív ulož a vyhodnoť záznam. Žádné mazání chyb.
4. Další profily střídají 004 a 007 pro vstřik a stav zatížení nebo 015 a 016 pro zásahy při klepání. Zvlášť jsou dostupné 001, 003, 004, 005, 007, 017 a 018. V těchto profilech čas platí pro celou relaci. Pokud se někdy pořizuje záznam za jízdy, [obsluhu má na starosti spolujezdec](https://register.ross-tech.com/vcds-lite/manual/datalogging.html).
5. Použij **Zastavit**. Při úvodním připojování může ukončení trvat několik sekund. Ponech kartu otevřenou. Když se karta déle než 45 sekund nehlásí, program požádá o zastavení a skončí. Při ztrátě potvrzení z PC ukončí C3 průběžné čtení na hranici bloků. Neprobíhají automatické pokusy o nové připojení.

## Co zůstane na disku

V podadresáři Zaznamy u programu dostane každá relace vlastní složku s místním datem. Uchovej všechny tři soubory pohromadě. Přenos zůstává na tomto počítači, aplikace nepoužívá cloud.

- **prenos.txt** obsahuje UTC čas příjmu na PC a zprávu z USB. U přijatých bloků obsahuje i čas ESP, číslo skupiny, pořadové číslo, typ a přesné bajty užitečných dat. Není to elektrický oscilogram ani záznam každého potvrzovacího bajtu.
- **mereni.csv** obsahuje jeden řádek na blok, oddělovač středník a desetinnou čárku. Pro hodnoty filtruj stav SAMPLE. ID, DTC, HEADER, ACK, SKIP a RAW jsou oddělené. Pole B_raw zachovávají datové bajty. Čas ms_esp je čas po příjmu délky bloku podle běhu ESP. Skupiny se pořizují postupně.
- **souhrn.json** obsahuje identifikaci, závady, konečný stav, původ měření a hash referenčních obrazů. INCOMPLETE označuje nedokončené uložení.

Protokol nejprve ověřuje identifikaci. Čte závady bez mazání. Zpracovává normované E7 a odpovědi s hlavičkou 02 a následnými čtyřmi bajty F4. Po 02 opakuje čtení téže skupiny. U neznámé hlavičky nebo délky se data nepřevádějí naslepo. U E7 jsou známé vzorce převedeny jen pro odpovídající pole, zbytek zůstává raw. Po opakované hlavičce místo těla relace skončí a přenos zůstane uložen.

Mapa se zvýrazní jen z páru otáček a E258 ve stejné ověřené odpovědi F4 při nenulových otáčkách. Počítá interpolovaný základ 11EAC ze série a V3, nikoli délku vstřiku po všech korekcích. 111BA_raw je referenční tabulková hodnota. E258 může být náhradní údaj. Při 007.4 = 0001 hlásí ECU plnou zátěž. Sériová lambda nedokládá přesnou směs při plném zatížení a 018.4 nedává mechanickou HÚ. [Měřené skupiny Simos 2P](https://milos.wrp.cz/rock/felicia/Simos_2P.pdf#page=27)

## Ovládání z příkazového řádku

- FeliciaLog.exe --demo vytvoří ukázku bez COM a skončí.
- FeliciaLog.exe --replay "cesta k prenos.txt" přepočte uložený přenos bez auta.
- FeliciaLog.exe --ports pouze vypíše dostupné porty.
- FeliciaLog.exe --port COMx --profile 0 provede po ručním doplnění ověřeného portu identifikaci. Volba --profile 2 --seconds 30 znamená první měření. Další volby popisuje --help. V konzoli ukončí při běžné komunikaci záznam Ctrl+C.

Lokální zdroje projektu obsahují build.ps1, prepare.py, pc, esp32 a tests. Sestavení závisí na ověřených datech sousedního projektu ECU, Arduino CLI, g++, Pythonu s pyserial a PyInstalleru. Sestavení nenahrává firmware do zařízení.
