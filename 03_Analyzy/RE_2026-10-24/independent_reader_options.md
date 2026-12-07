# Samostatná čtecí cesta pro XGecu T48 ve Windows

Datum: 2026-10-24. Rozsah: pouze statická kontrola veřejného zdrojového kódu a dokumentace. Nic jsem neinstaloval, nespouštěl na programátoru ani neměnil v ovladačích.

## Závěr

**Ano, cesta existuje, ale není to bezrizikový hotový program ke spuštění.** Mainline `minipro` podporuje T48 a umí samostatný příkaz pro čtení, avšak jeho README dokumentuje Linux/BSD/macOS, ne nativní Windows build. Pro Windows existuje komunitní fork `KevinWelton/minipro-win`, který používá Windows WinUSB API přímo. Pokud je T48 nyní navázaný na WinUSB se stejným interface GUID jako XgPro, fork může použít stávající ovladač bez přepnutí přes Zadig. XgPro musí být před pokusem úplně ukončený: WinUSB nepodporuje souběžné klientské aplikace.

Omezení: fork nemá GitHub Releases ani hotový důvěryhodný EXE; poslední commit je z 1. 7. 2024. Jeho autor uvádí vlastní použití T48, ale současně píše o chybě Verify a potřebě novějšího firmware. Kompatibilita s firmwarem T48 00.01.39 ani správné čtení AMD AM27C010 v tomto forku nebyly doloženy ani spuštěním ověřeny. Přesný model se musí předem najít v jeho databázi čipů. `minipro` používá vlastní hostitelský kód, ale stále stejný T48, jeho firmware a čtecí elektroniku; nejde o nezávislou hardwarovou cestu.

## Co potvrzuje upstream minipro

Aktuální upstream README označuje stabilní verzi 0.7.4, uvádí kompatibilitu s T48 a popisuje native podporu Unixových systémů. Prerekvizity výslovně jmenují Linux nebo macOS a libusb; dokumentovaný build není nativní Windows build. Upstream manuál odděluje `-r/--read`, `-m/--verify`, `-w/--write`, `-E/--erase` a `-F/--update`. Čtení ukládá do raw BIN, pokud se nevybere jiný formát.

Zdrojový T48 backend odděluje příkazy: READ_CODE je 0x0D, WRITE_CODE 0x0C a ERASE 0x0E. Funkce `t48_read_block` sestaví READ příkaz a přijme payload; zápis a erase jsou v samostatných funkcích. To potvrzuje význam čtecího režimu v kódu, ale CLI samotné pořád obsahuje zápisové a mazací příkazy. Bezpečnostní obal by proto měl povolit jen výběr zařízení a `-r` výstupní soubor a ostatní příkazy vůbec nenabízet.

## Windows fork a kompatibilita ovladače

`KevinWelton/minipro-win` se sám popisuje jako fork upstreamu s úpravami pro Windows. README popisuje build pomocí `make`, Strawberry Perl/GCC a Git Bash; uvádí, že není potřeba Cygwin DLL. README také říká, že autor používal T48 s AT28C256, ale hlásí chybu Verify a poznamenává, že musel mít na T48 aktuální firmware, aby jej Windows build rozpoznal. Jde o zkušenost autora, nikoli kompatibilitní matici pro náš čip nebo firmware.

Windows transport v `usb_win.c` používá SetupAPI, `winusb.h`, `CreateFileA` a `WinUsb_Initialize`, ne libusb. Hledá interface GUID `{E7E8BA13-2A81-446E-A11E-72398FBDA82F}` (v kódu pojmenovaný TL866II+). Reverse-engineered poznámky k XgPro 13.16 uvádějí tutéž GUID i pro společný USB transport TL866II/T48/T56 a VID/PID `A466:0A53`. To silně naznačuje, že fork může použít již existující XgPro WinUSB binding bez výměny ovladače. Přesné přiřazení aktuálního DriverStore zařízení se zde nekontrolovalo, takže tato kompatibilita zůstává podmíněná shodou lokálního bindingu.

Libusb pro Windows také uvádí, že pokud zařízení již používá WinUSB, další ovladač před použitím libusb není nutný. Současně dokumentuje, že WinUSB nepodporuje více souběžných aplikací. Praktická podmínka tedy je ukončit XgPro a nepoužívat jej souběžně s čtečkou. `FILE_SHARE_READ | FILE_SHARE_WRITE` v kódu forku není důkaz bezpečného souběhu protokolových operací.

## AM27C010 a předběžná kontrola

Odkazovaný XGecu T48 support list (V12.78, 19. 1. 2025) uvádí v části AMD položku `AM27C010 @PLCC32`. XGecu Official Store odkazuje na `www.xgecu.com/MiniPro/T48_List.txt`; přímý host XGecu při tomto ověření timeoutoval, proto jsem obsah položky ověřil v zrcadleném PDF téhož seznamu. To potvrzuje podporu čipu T48/XgPro, **ne** přesnou položku v `minipro` databázi. Její obsah se z veřejně načteného manuálu ani z indexovaného kódu nepodařilo ověřit.

Dokumentované `-q/--programmer` umí vynutit typ programátoru při výpisu databáze a `-L/--search` filtruje názvy zařízení. Až bude k dispozici sestavený Windows fork, nehardwarový předběžný test může být `minipro -q T48 -L 27C010`; ten má potvrdit přesný název a PLCC32 variantu bez připojení k programátoru. Tento test jsem nespouštěl, protože fork není nainstalovaný ani sestavený.

## Bezpečné hranice případného pozdějšího čtení

Pokud bude čtečka později schválena, použít pouze explicitní čtecí volbu `-r` s přesným modelem z lokálního `-L` seznamu. Nepředávat `-w`, `-E`, `-F`, `-u` ani `-P`; `-e` znamená „při zápisu přeskočit erase“, není to read-only pojistka. Ověřit výstupní velikost 131 072 B a SHA-256 proti existujícím čtením. Neúspěch otevření zařízení se nemá řešit přeinstalací ovladače ani flashováním firmware bez samostatného rozhodnutí.

I čtecí příkaz fyzicky komunikuje s T48 a napájí/přepíná piny podle profilu čipu, takže jde o skutečné hardwarové čtení, nikoli o pasivní kontrolu souboru. V této rešerši takový příkaz ani USB operaci neprováděl.

## Zdroje

- [Upstream minipro README](https://gitlab.com/DavidGriffith/minipro/-/raw/master/README.md) — verze 0.7.4, podporované programátory a OS.
- [Upstream minipro manuál](https://gitlab.com/DavidGriffith/minipro/-/raw/master/man/minipro.1) — význam `-r`, `-w`, `-m`, `-E`, `-F`, raw BIN výstup.
- [Upstream T48 backend](https://gitlab.com/DavidGriffith/minipro/-/raw/master/src/t48.c) — oddělení READ_CODE/WRITE_CODE/ERASE a `t48_read_block`.
- [Windows fork README](https://github.com/KevinWelton/minipro-win/blob/main/README.md), [WinUSB transport](https://github.com/KevinWelton/minipro-win/blob/main/usb_win.c), [T48 backend](https://github.com/KevinWelton/minipro-win/blob/main/t48.c), [releases](https://github.com/KevinWelton/minipro-win/releases), [commit history](https://github.com/KevinWelton/minipro-win/commits/main/).
- [libusb Windows documentation](https://github.com/libusb/libusb/wiki/Windows) — WinUSB driver reuse and no concurrent applications; [Microsoft WinUSB architecture](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/winusb-architecture).
- [XGecu Official Store T48 page](https://xgecu.myshopify.com/collections/xgecu-t48-tl866ii-3g-programmer) — official link to T48 device support list; [mirrored T48 list V12.78 (Jan 19, 2025)](https://www.epromirok.hu/downloads/t48_list.pdf) — AMD `AM27C010 @PLCC32` entry.
- [OpenXgpro USB transport notes](https://github.com/Link4Electronics/OpenXgpro/blob/main/docs/02-usb-transport.md) — community reverse engineering of XgPro's GUID/VID/PID. This is useful for comparing interface identifiers, not an XGecu-issued compatibility guarantee.