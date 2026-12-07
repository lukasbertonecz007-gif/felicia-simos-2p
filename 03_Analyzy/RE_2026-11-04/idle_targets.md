# Mapy základního požadavku volnoběhu

4. 11. 2026. Z programu a diagnostiky je nyní doložený řetězec:

```text
teplotní word tabulka -> E0D2/D8/DA/DC -> výběr podle FD18
-> E0E0 -> čtvrtotáčková rampa E0DE -> E0D0
-> skupina 008, pole 2 (požadované volnoběžné otáčky)
```

Vstupem všech šesti základních tabulek je teplota chladicí kapaliny `E253`. Hodnoty jsou **u16 little-endian v RPM**, před rampou, minimy a dalšími přídavnými korekcemi. Osa má count 6 na `0x10673`; raw uzly 24, 44, 64, 91, 117, 171 odpovídají teplotám **−30; −15; 0; 20,25; 39,75; 80,25 °C**.

## Výchozí konfigurační větev

| Teplota podle raw konvence | `0x11DE0` → E0D2 | `0x11DEC` → E0DA |
|---:|---:|---:|
| −30 °C | 1150 RPM | 1136 RPM |
| −15 °C | 1050 RPM | 1056 RPM |
| 0 °C | 940 RPM | 944 RPM |
| 20,25 °C | 900 RPM | 944 RPM |
| 39,75 °C | 820 RPM | 944 RPM |
| 80,25 °C | **790 RPM** | **944 RPM** |

Tato větev vzniká při `FD18.15=0`. V následném výběru `FD18 & 0x50` se při výsledku 0 volí E0D2, při 0x10 E0DA. Bit `FD18.4` je podle diagnostické skupiny 019 stav klimatizace; bit kompresoru `FD18.5` **v této masce není**. Druhý maskovaný bit 6 zde nemá přiřazený fyzikální význam.

Při `FD18.15=0` producent zároveň nastaví E0D8/E0DC na nulu. Nelze proto všechny kombinace bitů považovat za běžné provozní režimy nebo je volit jen podle názvu souboru „klíma“.

## Proč ji označujeme jako výchozí

Vlastní 4326, OK4326 i AC4329 mají na souborové adrese `0x1004D` hodnotu `0x80`. Loader v `0x5DE6` při normálním `DPP0=4` kopíruje tuto konfigurační hodnotu do E2BE. Na `0x5E24` testuje bit 0 a volá `00:6032` s parametrem 0/1. Helper při nule vymaže E2BE.0 a `FD18.15`, při nenule je nastaví. Hodnota 0x80 má bit 0 nulový, takže **tato inicializace vybírá FD18.15=0**.

To popisuje uloženou konfiguraci a tento loader, nikoli měření každého runtime stavu. Pozdější diagnostické nebo jiné změny stavu nejsou tímto vyloučené.

## Alternativní větev FD18.15=1

| Tabulka | Cíl | Raw RPM podle stejných šesti teplotních uzlů |
|---|---|---|
| `0x11E24` | E0D2 | 1160,1120,1056,992,912,800 |
| `0x11B36` | E0D8 | 850,850,850,850,850,855 |
| `0x11E30` | E0DA | 1039,1004,946,889,817,717 |
| `0x11B2A` | E0DC | 1160,1120,1056,992,912,800 |

Výběr z těchto čtyř RAM cílů na `0xA060` používá masku 0x50: výsledky 0/0x40/0x10/0x50 vybírají postupně E0D2/E0D8/E0DA/E0DC. Lidský název variantního bitu 15 a bitu 6 není domyšlený. Všechny tyto tabulky i osy jsou shodné v porovnávaných třech obrazech.

## Napěťově závislé minimum — zde blokované teplotním guardem

`0x11E18` je další word tabulka, tentokrát **diskrétní**, s napěťovou osou `0x1071C`:

| Napětí | 10,8 V | 11,1 V | 11,6 V | 11,8 V | 12,4 V | 12,9 V |
|---|---:|---:|---:|---:|---:|---:|
| Minimum | 900 RPM | 850 RPM | 800 RPM | 780 RPM | 780 RPM | 780 RPM |

Program ji vyhodnotí do R9, ale použití k zvýšení E0D0 na `0xA158–0xA168` vyžaduje unsigned `E253 < ROM[0x1017C]`. V porovnávaných třech obrazech je tato konstanta **0**. Žádný z 256 možných u8 vstupů E253 podmínku nesplní. Tato konkrétní cesta tedy podle uloženého teplotního prahu minimum do E0D0 nezapíše. Nejde o tvrzení, že tabulka nemá žádný jiný možný spotřebitel nebo že se její lookup vůbec neprovádí.

## Přesné meze

Základ z tabulky nemusí být konečný požadavek ani změřené otáčky: program přidává další hodnoty, rampuje změny, může vynucovat jiná minima a saturační limity. Tyto soubory neobsahují úpravu cílových otáček ani povel pro zápis do auta.

[51 raw kontrol a všech sedm datových definic](idle_targets.json), [diagnostický důkaz jednotky E0D0](diagnostic_extended_signals.md), [stav A/C bitů](runtime_signal_bindings.json), [reprodukční skript](../../04_Skripty/verify_idle_targets_2026_11_04.py).
