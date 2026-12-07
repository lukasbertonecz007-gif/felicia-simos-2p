# XGPro: lokální nástroj pro čtení a ověřování

Nástroj ovládá existující XGPro přímo přes Win32 zprávy a skutečné identifikátory jeho ovládacích prvků. Nepotřebuje snímek obrazovky ani souřadnice myši.

Ověřená konfigurace: **Xgpro 13.16 v `D:\Xgpro\Xgpro.exe`, T48, AM27C010 @PLCC32, 128 KiB, 8 bitů, ALL, ZIF/SP.ADP, Pin Detect zapnutý**. Identita EXE je připnutá SHA-256. Jinou konfiguraci, jazyk menu nebo verzi nástroj odmítne.

Umí načíst stav aplikace, otevřít/spustit/zavřít Read a Verify a uložit aktuální buffer jako nový BIN. Příkazy Program, Erase, Reflash firmware, Read ID, výběr jiného čipu a změny napětí nejsou v nabídce CLI. Chybové, přepisovací ani neznámé potvrzovací dialogy nástroj sám nepotvrzuje. Přímý USB protokol ani zápis do paměti procesu nepoužívá.

## Spuštění

Python 3 na Windows, bez dalších balíčků. V PowerShellu:

```powershell
$xgTool = 'C:\Users\Lukasbertone\Desktop\Škoda felicia ECU DUMP\08_Nastroje\xgpro_readonly\xgpro_readonly.py'
python -B $xgTool inspect
```

`inspect` vypíše JSON se stavem oken, profilem, rozsahem, Pin Detect a logem aktuální operace. Volitelný `--output` uloží úplný snapshot do nového souboru v `03_Analyzy\RE_2026-10-23\xgpro_live`. Existující snapshot nepřepisuje.

## Čtení

```powershell
python -B $xgTool open-read
python -B $xgTool start-read
python -B $xgTool inspect
```

Počkej, až stav skutečně ukáže `Read successful !`, log `Reading FLASH ...Succeeded.` a `Read Finished!`. Pak:

```powershell
python -B $xgTool close-read
```

Úspěšné čtení a jeho checksum nástroj zaznamená pro aktuální proces. Read operaci při chybě automaticky neopakuje.

## Uložení nového BIN

Uložení a Verify jsou dostupné pouze po úspěšném čtení nástrojem v téže relaci, do deseti minut a při shodném checksumu bufferu.

```powershell
python -B $xgTool open-save
python -B $xgTool prepare-save
python -B $xgTool save-new
python -B $xgTool ack-save
```

Postup používá ověřené File → Save v kontextu čerstvě přečteného bufferu, vlastní dialog `Save to File`, formát `Binary (BIN)` a volbu `DEFAULT` pro toto jediné FLASH zařízení. Vytvoří nové jméno s časem a náhodnou příponou pouze ve výstupní složce. Před samotným Save As znovu ověří proces, modalitu, prvky, název, formát a neexistenci cíle. Soubor po vytvoření musí mít přesně 131 072 B; uloží se i jeho SHA-256 a součet bajtů.

`ack-save` umí zavřít pouze přesnou informační zprávu o úspěšném uložení právě tohoto souboru. Není to obecné tlačítko OK pro libovolné okno.

## Porovnání čipu s bufferem

```powershell
python -B $xgTool open-verify
python -B $xgTool start-verify
python -B $xgTool inspect
```

Po skutečném `Verify Result: Successful!` a `Verify Finished!`:

```powershell
python -B $xgTool close-verify
```

Verify porovnává čip s aktuálním bufferem, nikoli s internetovou referencí. Úspěšný Read/Verify sám nedokazuje správnost motorových map, checksum algoritmu ECU ani vhodnost ladění.

Při zdejší kontrole zůstala původní volba `Skip Blank` zapnutá. Příručka XGecu popisuje její vliv v kontextu zápisu FF bloků a navazujícího ověření po programování; samostatný Verify je popsán zvlášť. Z hlášení aplikace proto neodvozujeme absolutní záruku nezávislého ověření každého FF bajtu.

## Kontroly nástroje

Před každým odesláním příkazu znovu ověřuje aktuální proces, hash EXE, HWND, třídu/titul okna, vlastníka dialogu, ID/text/třídu tlačítka, jeho rodičovství a stav enabled. Změněný kontext operaci zastaví. Souběžné instance controlleru jsou vzájemně zamčené. Snapshoty a historie příkazů jsou v `03_Analyzy\RE_2026-10-23\xgpro_live`.

Z tohoto adresáře lze spustit kontroly bez operací na hardware:

```powershell
python -B -m unittest -v test_guards.py
```

**Ověřeno 23. 10. 2026:** 32 kontrolních testů prošlo. Na skutečném XGPro/T48 bylo úspěšně provedeno Read, uložení nového 128KiB BIN i Verify. Uložené soubory odpovídají původnímu 4326 se SHA-256 `67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06`. Důkazy a přesná omezení jsou ve zprávě `03_Analyzy\RE_2026-10-23\xgpro_live\VYSLEDEK_XGPRO_LIVE.md`.
