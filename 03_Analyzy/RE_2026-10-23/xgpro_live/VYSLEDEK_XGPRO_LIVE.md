# Živá kontrola XGPro / T48 — 23. 10. 2026

**Vlastní nástroj funguje a na připojeném čipu provedl nové Read, uložení BIN a Verify.** Všechny uložené obrazy jsou přesně shodné s původním vlastním 5WP4326, včetně všech 32 dříve podezřelých 64B bloků FF.

## Co bylo skutečně provedeno

Původní obecné ovládání Windows dokázalo načíst část hlavního okna a otevřít Chip Read, poté selhalo snímání i textový přístup. Uživatel první čtení dokončil ručně. Z jeho aktuálního bufferu nástroj následně samostatně uložil první nový BIN.

Na výslovnou žádost uživatele vznikl `08_Nastroje/xgpro_readonly/xgpro_readonly.py`: účelový controller pro existující XGPro přes Win32 ovládací prvky. Ten potom **sám spustil další dvě čtení, uložil je do dalších dvou nových souborů a provedl dvě Verify**. Po dokončení zůstalo otevřené hlavní okno XGPro bez modálního dialogu.

Živá konfigurace: Xgpro 13.16, T48 [TL866-3G], firmware hlášený aplikací 00.01.39, AM27C010 @PLCC32, velikost 0x20000, 8 Bits, ALL, ZIF/SP.ADP a Pin Detect zapnutý. Napětí a programovací nastavení controller neměnil. Nebyl spuštěný Program, Erase ani aktualizace firmware.

## Zachycené výsledky

| Kontrola | Výsledek aplikace |
|---|---|
| Pin Detect | `Pins Detected Passed!` |
| Identifikace čipu | `ID: 0x 01 0E ......OK!` |
| Read, první automatický běh | `Read successful !`, `Reading FLASH ...Succeeded. Time : 1031ms`, `Read Finished!` |
| Read, druhý automatický běh | Úspěšné čtení a dokončovací log; celý snapshot v `read_completed_03.json` |
| Verify, první běh | `Verify Result: Successful!`, `Verifying FLASH ...Succeeded. Time : 1031ms`, `Verify Finished!` |
| Verify, druhý běh | `Verify Result: Successful!`, `Verifying FLASH ...Succeeded. Time : 1047ms`, `Verify Finished!` |

Tři exportované BIN soubory mají každý **131 072 B** a SHA-256:

`67baa02cfbe5416d2473581156769a3996ffba78fbd8342ed33129a7c96a6d06`

Všechny jsou byte-for-byte shodné s `01_Originalni_dumpy/AM27C010@PLCC32(0).BIN`. XGPro zobrazoval ChkSum `0x0125EEF6`; stejnou hodnotu dává prostý součet bajtů těchto souborů. Toto pole není ověření checksum algoritmu ECU.

Přesné názvy souborů a jejich hashe jsou v `live_verification.json`. Poslední samostatný export je `4326_live_20261023_215205_8172936a.BIN`.

Proti `OKSkodn___S.4326` nadále zůstává přesně 2 037 odlišných bajtů v oněch 32 blocích. Horní polovina od 0x10000 i sledovaná hlavní mapa 0x11EAC–0x120AB se s referencí shodují.

## Co tento výsledek znamená

Opakovaná data FF se objevují také při čtení, které přímo spustil controller a samostatně exportoval z XGPro. Nejde tedy jen o název souboru nebo o to, že by se při kontrole porovnávala jiná kopie bez skutečného nového Read.

Uživatel navíc potvrdil, že auto s tímto konkrétním původním čipem normálně startovalo a jezdilo. Tato informace je zaznamenané svědectví uživatele; při této kontrole se motor nespouštěl. Samotný pravidelný FF vzor proto nadále není dostatečný důvod označit čip jako vadný nebo automaticky přebírat bajty z internetové reference.

Read i Verify probíhaly stejným T48, stejným adaptérem a profilem. Soustavnou chybu této společné čtecí cesty tím nelze absolutně vyloučit. Pin Detect není měření odporu kontaktů. Původní volba Skip Blank zůstala zapnutá: [příručka XGecu, zrcadlená kopie](https://probots.co.in/technical_data/XGecu%20T48%20Universal%20Programmer__Guide.pdf) popisuje její vliv na přeskočené zápisy FF a navazující verify-after-programming (§4.8), zatímco samostatný Verify popisuje odděleně (§4.10). Z uvedených hlášení nepřidáváme absolutní záruku nezávislého prověření každého FF bajtu.

Přesná interpretace zbývající odlišnosti programu, fyzikální jednotky a funkce všech map a checksum algoritmus ECU zůstávají další reverse-engineeringovou prací. Ověření programu na motoru ani potvrzení vhodnosti úpravy pro ladění neproběhlo.

## Ověření controlleru

Prošlo 32 kontrolních testů. Zahrnují jiný proces/hash, změněný profil a rozsah, vypnutý Pin Detect, cizí modál, znovu použitý handle, změnu rodiče tlačítka, ID 1 přejmenované na Program, zakázané příkazy Program/Erase/Reflash a zastaralý záznam o Read. Před každým příkazem controller znovu kontroluje konkrétní kontext a identitu prvků.

Uložení probíhá v ověřeném kontextu čerstvě přečteného bufferu, do nového jména v této složce. Originální BIN soubory nebyly přepsány. Stejná konfigurace XGPro byla reálně vyzkoušena; jiné verze, jiné jazyky nebo jiné chip profily nástroj nepřijímá.

Úplná historie povolených akcí je v `controller_audit.jsonl`; úplné nativní snapshoty obsahují skutečné texty a stavy ovládacích prvků. Souhrn a hashe jsou v `live_verification.json`.
