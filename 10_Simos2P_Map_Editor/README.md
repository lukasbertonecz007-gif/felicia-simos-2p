# Simos 2P Map Editor 1.1

Český offline editor pro Škodu Felicia 1.3 MPI, Siemens Simos 2P. Spusť **Simos 2P Map Editor.exe** na 64bitových Windows 10 nebo 11 s .NET Framework 4.8 a Microsoft Edge WebView2 Runtime. Většina aktuálních instalací Windows je už obsahuje. Pokud WebView2 chybí, je k dispozici [instalátor od Microsoftu](https://developer.microsoft.com/microsoft-edge/webview2/). K běžnému spuštění není potřeba Python, Node.js ani TunerPro.

## Rychlé vyzkoušení

1. Po spuštění je otevřená pracovní kopie **série 7014** a vpravo je jako reference vybraná **V5**. Klikni na **Rozdíl**. Na základní dávce `11EAC` se liší právě devět buněk. Znaménko znamená otevřená verze minus vybraná reference. Pro kladný přírůstek V5 otevři v horní nabídce V5 a jako referenci nastav sérii 7014.
2. Vyzkoušej **3D**. Tažením otáčíš plochou, kolečkem měníš přiblížení. Kliknutím na bod zobrazíš jeho hodnotu. Dvojklik do plochy vrátí pohled. U křivky s jedinou osou je druhý rozměr 3D pohledu jen šířka pásu.
3. **Jízda** otevře výběr ZIP nebo CSV. Pokud je EXE ve své složce tohoto projektu, máš přímou volbu záznamu 21. 12. 2026. Na notebooku vyber původní FeliciaDiag ZIP ručně. Soukromá jízda není zabalená v programu.
4. **Otevřít BIN** načte vlastní soubor podle obsahu. Lze také přetáhnout soubor na ikonu EXE v Průzkumníku. V rozevírací nabídce **Porovnat s** lze přes položku **Jiný BIN** načíst vlastní porovnávací soubor. Kliknutí na pruh verze vpravo přepne na rozdíly.

![Editor](Nahled.png)

## Co zbývá ověřit

Tlačítko **12 adres** nad mapou zobrazí všechny otevřené položky a ukáže, u kterých se liší právě porovnávané obrazy. Hodnota Δ je počet odlišných buněk. Klikni na požadovanou adresu a potom na žlutý řádek s chybějícím důkazem. Dostaneš přesný popis os, čtení a podmínek větve. Přes spodní počítadlo v katalogu lze všech 12 položek také vyfiltrovat.

- **111BA** vyžaduje fyzickou referenci G28 vůči horní úvrati.
- **10D24, 10D29 a 10D31** mají nejasný navazující účinek.
- **10D71, 125DA, 10FA8 a 11406** mají nedoloženou aktivaci větve.
- **11514, 11488, 118F0 a 10E76** patří k alternativní sadě požadavku klapky.

[Podrobný veřejný přehled](https://github.com/lukasbertonecz007-gif/felicia-simos-2p/blob/main/docs/otevrene-adresy.md)

## Soukromé porovnání

1. Přes **Místní BIN → Připnout BIN** vyber jeden vlastní soubor na místním disku a pojmenuj ho. Vyžaduje podporované rozložení, známou první programovou polovinu a správné CRC. Připnutý obraz slouží pouze ke čtení.
2. Horní tlačítko s vybraným názvem otevře obraz jako hlavní a zvýrazní rozdíly proti jeho referenci. Přes **Vše** přejdeš na celý katalog. V pohledu **Tabulka** vidíš uložené hodnoty, v **Rozdílu** vidíš hlavní obraz minus referenci. U 4352 je referencí archivní 50.TUN.
3. Opačný směr porovnání získáš otevřením jiného obrazu a výběrem místního souboru v **Porovnat s**. Převzetí buněk ze soukromé reference je vypnuté. Soukromý hlavní obraz má vypnuté úpravy, kopírování buněk, uložení a export.
4. V knihovně vlevo nahoře lze odkaz změnit nebo odpojit. Odpojení původní BIN nemaže. Když se soubor přesune nebo změní, aplikace požádá o opětovný výběr.

V profilu Windows pod `%LOCALAPPDATA%\Simos2PMapEditor\local-reference.json` zůstává pouze místní cesta, název a kontrolní otisk. Tento odkaz ani připojený soubor se do distribuce nepřidávají. Na jiném PC musíš soubor znovu vybrat. Při pořizování snímků obrazovky dávej pozor na soukromé hodnoty.

## Katalog a úpravy

Katalog zahrnuje 184 adres. U 172 je doložená softwarová funkce v sériové referenci 4326. Trojúhelník označuje zbývajících 12 s neúplným důkazem. Klikni dole na počítadlo pro vyfiltrování těchto adres. Tlačítko **ⓘ** zobrazuje funkci, adresy os, převod, podmínky, volání a otevřené otázky. Vyhledávač přijímá i adresu bez 0x nebo část popisu. Hvězdička upravuje rychlý výběr v aktuální relaci.

Hodnoty buněk jsou uložená celá čísla **RAW**. Barva se mění podle rozsahu aktuální tabulky. Neoznačuje bezpečnou nebo rizikovou oblast. Doložené osy se zobrazují v přepočtených jednotkách, zbytek v RAW. Osy nelze přepisovat. U `111BA` zůstává mechanická nula vůči HÚ neověřená. Hodnoty `11EAC` jsou základ dávky před dalšími korekcemi. Procentní změna hodnoty není procentní změna výkonu.

- Klikni na buňku nebo táhni obdélník. Druhý roh lze určit i se Shiftem. Dvojklik nebo Enter zaměří číselné pole. U úzkého okna je panel hodnot dostupný přes ikonu vpravo nahoře.
- Volba **Nastavit** vloží stejné číslo do celého výběru, **Posun ±** přičte nebo odečte kroky a **Změna %** použije relativní změnu se zaokrouhlením. Potvrď **Použít**. Tlačítka − a + mění výběr okamžitě o jeden krok RAW. Při překročení rozsahu se odmítne celý blok.
- Pravým tlačítkem v tabulce lze kopírovat výběr, vložit obdélník čísel nebo převzít hodnoty reference. Při různých osách se přenos a výpočet rozdílů vypnou, například u `12498` mezi sériemi.
- Zlatý roh značí odchylku od začátku historie. **Vrátit** obnoví výběr vůči tomuto stavu. Ve spodním řádku je počet změněných buněk proti poslednímu souboru. Historie ukládá adresy, původní i nové hodnoty a čas každého použitého kroku.
- Zkratky jsou **Ctrl+O** otevřít, **Ctrl+S** uložit kopii, **Ctrl+Z / Ctrl+Y** zpět a znovu, **Ctrl+H** historie, **Ctrl+A / Ctrl+C / Ctrl+V** výběr a přenos, **1 až 4** změna pohledu, **/** hledání a **F1** průvodce.

## Profily a integrita

| Vestavěný obraz | Označení | SW | CRC |
|---|---|---|---|
| Série 7014 | 5WP4326 | 7014 | A3CB |
| Série 7016 | 5WP4329 | 7016 | 6006 |
| V3 | 5WP4326 | 7014 | 878B |
| V5 | 5WP4326 | 7014 | DF05 |
| 50.TUN | 5WP4352 | 7014 | D54B |

Podporovány jsou úplné 128KiB soubory 047906030N odpovídající některému z těchto rozložení. U 4352 je předlohou konkrétní archivní 50.TUN. Nejde o univerzální profil pro všechny Simosy. Neznámá délka, identita nebo rozložení os se odmítá. Při rozdílech mimo známé oblasti tabulek a kontrolní slovo je přístup jen ke čtení. To zahrnuje dříve zjištěný neúplný výpis 4326. Shoda identifikačního textu ani samotné CRC nedokazují úplnost čipu.

**Uložit kopii** vyžaduje nový název a originál nepřepisuje. Vytvoří BIN a sousední `.bin.history.json` s otiskem uloženého BINu. Při dalším otevření stejného souboru je možné obnovit historii i po ukončení aplikace. Při přesunu přenes oba soubory společně. Nesouhlasící historie se odmítne.

CRC se počítá pro rozsah `10000–125E9` včetně a ukládá se do `125EA–125EB` v pořadí little-endian. Při nesouladu vstupu se zobrazí varování. Přepočet v nové kopii neopravuje chybějící data. Editor nic neposílá do auta ani do programátoru. Před nasazením úprav je nutné samostatně ověřit správný hardware, směs, klepání a chování motoru pod kontrolovaným zatížením.

## Jízdní překryv

Program přijímá ZIP s `prubeh.csv`, `casovani_018.csv` nebo `mereni.csv` a samostatné CSV včetně `Porovnani_jizdy.csv`. U ZIPu ověřuje vybraný soubor také podle `sha256.json`, pokud je přítomen. Jednoduché vlastní CSV má sloupce `rpm;map_kPa`, tlak je absolutní. Neplatné řádky, známé ukázky, vzorky pod 600 ot/min a vzorky bez společného údaje otáček a tlaku vynechá.

Pokrytí je k dispozici u 14 map s odpovídajícími osami. U ostatních se překryv otevře na `11EAC`. Číslo v buňce je počet vzorků, které mohou použít daný uzel. Jeden vzorek může zasahovat více buněk. U odečtů F4 zahrnuje možný interval 32 ot/min. Tečky ukazují uzly aktuálního vzorku. Přehrávání postupuje vzorek po vzorku pevným tempem bez dopočítávání mezer. Jde o geometrický překryv. Nelze z něj potvrdit aktivní režim, skutečný předstih, AFR ani výkon. U původní jízdy 7016 editor načetl 4 795 bodů.

## XDF pro TunerPro

Export obsahuje všech 184 tabulek. Adresy jsou fyzické offsety v BINu, osa X jsou sloupce, osa Y řádky. Křivky mají jeden řádek. Hodnoty Z zůstávají RAW. Popisky os jsou statické pro konkrétní verzi. V XDF jsou názvy bez diakritiky a částečně podložené položky mají [partial]. Pro verze V3 a V5 použij definici 4326/7014. Pro 7016 vyber zvlášť 4329/7016.

Definice sama neobsahuje BIN ani algoritmus CRC. Úpravy uložené v TunerPro znovu ověř v editoru před použitím. [Práce s BIN a XDF v TunerPro](https://www.tunerpro.net/WebHelp/source/editingbins.htm). Struktura a hodnoty exportu byly programově porovnány s pěti obrazy. Grafické načtení přímo v TunerPro zatím nemáme potvrzené.

## Lokální sestavení a testy

Zdrojová složka v projektu obsahuje `build.ps1`, `src` a `tests`. Sestavení z kořene složky editoru potřebuje úplný okolní projekt s referenčními BINy, Python 3.13 s Pillow, kompilátor Roslyn v .NET SDK, .NET Framework a lokální balíček NuGet Microsoft.Web.WebView2 1.0.2739.15. Spusť `.\build.ps1`. Pro testy je navíc potřeba Node.js a příkaz `python -B -X utf8 tests/check.py`. Integrační test vytváří samostatné soubory v nové dočasné složce. Výsledný EXE obsahuje referenční obrazy, proto je určen pro vlastní lokální použití.

Ikony a součásti WebView2 jsou uvedené ve složce `licenses`. Program je lokálně sestavený a není digitálně podepsaný.
