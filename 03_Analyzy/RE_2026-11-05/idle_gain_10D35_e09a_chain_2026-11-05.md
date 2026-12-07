# `0x10D35` → `E09A/E09C/E094/E098` řetězec

Datum: 5. 11. 2026. Statická analýza vlastního 5WP4326, OK4326 a AC4329. BIN, EEPROM ani ECU nebyly měněny; běh motoru nebyl pozorován.

## Výsledek

`0x10D35` je v dekódované kódové cestě 3×8 u8 korekční tabulka s osami `E002` (raw RPM) a `E253` (raw chladicí kapalina). Její výstup může přes `E09C → E094 → E028 → E024` ovlivnit požadavek pro výpočet `E044`, který je v diagnostické skupině 003 pole 4 popsán jako duty-cycle ovladače škrticí klapky. Tabulka tedy leží v podmíněné cestě k povelu aktuátoru; sama o sobě není důkazem A/C funkce.

`E09A` není samostatná ROM konstanta. Kód jej skládá z `E084`, `E09E`, `E0A4` a podepsaného součtu `E0A8 + E0A6`, s omezenými pomocnými součty. `E0A8` diagnostika mapuje na idle-speed controller. V cestě do `E09A` je tedy `E0A8` vstupem, nikoliv přímým výstupem tabulky.

Našel jsem také podmíněnou zpětnou vazbu přes jinou větev: hodnota `E028` rozhoduje, zda kód smí přepsat `E0BC`; sousední výpočet pak z `E0BC` tvoří nové `E0A8`. Je to **nulový/nenulový řídicí test**, ne přičtení hodnoty `E028` do `E0A8`. Provedení ani pořadí těchto větví za běhu není z BIN prokázané.

## Zdroje a kontrola bajtů

| Obraz | SHA-256 |
|---|---|
| own 5WP4326 | `67BAA02CFBE5416D2473581156769A3996FFBA78FBD8342ED33129A7C96A6D06` |
| OK4326 | `C852F0D413A6C8B5BDB2DDA33B7C1FD7010CE78A486FBEC67E8CA70BEC179FA7` |
| AC4329 | `5016EE83EE804A98D2BBA5FEAB3D0C9E0C6F65E5FAE411E61BFEB1291B278056` |

Čtečky našly stejné bajty kódu v rozsazích `0x90F0–0x9659`, `0x9E4E–0x9EAF` a `0xD102–0xD353` ve všech třech obrazech. Kotvy jsou v [raw Perl výpisu OK4326](../RE_2026-10-22/disassembly/OK4326.disassembly.txt), [Ghidra listing helperů](../RE_2026-10-22/ghidra_final/OK4326/listing.tsv) a [novém cíleném read-only výpisu](throttle_probe/targeted_listing.tsv). Reprodukovatelný read-only kontrolní skript je vedle této zprávy: [audit skript](idle_gain_10D35_e09a_chain_2026-11-05.py).

U `0x93DA` jsou bajty `F2 FC CE 03`. Formát `F2 FC` je zde přímé čtení paměti do R12, nikoli immediate tvar `E6 FC`. Při podmíněném běžném `DPP0=4` ukazatel `0x03CE` čte little-endian word z file offsetu `0x103CE`; ve všech obrazech jsou tam bajty `EC 11`, tedy `0x11EC` = 4588. Jde o hodnotu čtenou z ROM, ne o přičtení čísla 974.

Nízké bitové operandy jsou převedeny podle [C166 bit-address errata](../RE_2026-10-23/offline_next/ERRATA_BIT_ADRESY.md), pravidla `FD00 + 2×Q`: staré výpisy `0x09.0/.1`, `0x0C.15/.6`, `0x14.0` a `0x26.4` odpovídají `FD12.0/.1`, `FD18.15/.6`, `FD28.0` a `FD4C.4`. Jsou to konkrétní testy těchto RAM bitů; jejich fyzický význam z nich nepojmenovávám. DPP0=4 je podmínka pro níže uvedené mapování ROM pointerů, ne tvrzení o neměnném stavu v každém kontextu.

## Raw tabulka `0x10D35`

Řádky osy na `0x109E0`: `E002 = [208, 420, 890]` raw RPM. Sloupce osy na `0x10661`: `E253 = [24, 44, 64, 91, 117, 144, 177, 211]` raw coolant.

| Obraz | 24 raw buněk, po 8 v řádku |
|---|---|
| own 5WP4326 = OK4326 | `FF FF FF C0 C0 A0 B3 C0` / `FF FF FF C0 C0 6D 7A 80` / `FF FF FF 6D 61 51 4D 4D` |
| AC4329 | `FF FF FF FF FF FF E0 C0` / `FF FF FF ED DA C0 8D 80` / `FF FF FF A0 73 5A 4D 4D` |

Rozdílné buňky jsou indexy `3,4,5,6,11,12,13,14,19,20,21` (11/24). To popisuje rozdíl obrazů, ne fyzikální účel kalibrace.

## Výpočet `E09A` a vstupní brány

Předchozí blok `0x9100–0x9378` ukládá výsledek regulačního výpočtu do `E084`, `E09E` a `E0A4`:

- `E084` dostane `E082`.
- `E09E` se podle podmínek nastaví z `E0A0`, nebo se upraví přes `C010` s `E271` a ROM hodnotou z pointeru `0x014E`.
- `E0A4` pochází z lookupu pointeru `0x15A8` (file offset `0x115A8` při DPP0=4). Při novém ověření bajtů na `9360` byl opraven údaj 1598. Vstupem jsou otáčky E24E a výškový korekční signál E25A, výsledek ×32. [Osy a přesný řetězec](aux_throttle_tables.md).

Následující blok začíná `0x937A`. Pokud `FD4C.4=0`, skočí na větev `0x950C`, která nuluje `E094` a `E098`. Pokud `FD4C.4=1`, `E0A6` dostane `E0AE` jen při `FD18.15=1` i `FD18.6=1`; ve všech ostatních případech dostane `E0AC`. Na `0x93A6–0x93D2` pak vznikne:

```text
s = sat_s16(E0A8 + E0A6)                    ; 01:BEEC
t = sat_u16(E084 + E09E)                    ; 01:BF6A
u = sat_u16(t + E0A4)                       ; 01:BF6A
E09A = bounded_add_u16_signed_correction(u, s) ; 01:BF46
```

Přesné chování helperů je určeno jejich instrukcemi v OK4326 Ghidra listing: `01:BEEC` sčítá znaménkově a sytí word rozsah, `01:BF6A` sytí unsigned součet při carry a `01:BF46` ošetřuje unsigned základ se signed korekcí do `0…0xFFFF`. Další podmínka na `FD28.0` je v `0x93D6–0x93E4`. Když je bit nastaven, `E09A` dostane ještě `sat_u16(E09A + ROM_u16[0x03CE])`, tedy v těchto obrazech příspěvek 4588; když je bit nulový, tato větev se přeskočí.

Význam bitů `FD4C.4`, `FD18.15/.6`, `FD28.0`, `FD12.0/.1` není z tohoto řetězce určen. Kódové aliasy v původním Perl výpisu `0x26.4`, `ADDRSEL1.15/.6`, `0x14.0`, `SP.0/.1` v této zprávě nejsou použity jako fyzikální názvy.

## `E09C`, `E094` a lokální stav `E098`

Po vstupní bráně kódu platí:

- Pokud jsou `FD12.0=0` **a** `FD12.1=0`, na `0x9430–0x9434` se přímo nastaví `E09C=E09A`.
- Pokud je alespoň jeden z bitů `FD12.0/.1` nastaven, proběhne lookup `0x10D35` na `0x9408–0x940C`. Raw buňka `v` se vynásobí `E09A`, vrátí se horní word a kód jej čtyřnásobí se saturací:

```text
q = floor(E09A × v / 256)
E09C = min(65535, 4 × q)
```

Další instrukce nejdříve přičítají `E086` a při `E251 != 0` také `u8[0x014F]<<8`; výsledek násobí `E26E` koeficientem z `0x1C0BC`, zdvojnásobí se se saturací a přičte se signed byte `F695<<8` pomocí `01:BF46`. Proto `E094` není prostá kopie tabulky `0x10D35`.

`E098` se v raw listing objevuje jen uvnitř tohoto bloku `0x94A8–0x9510`: v některých `FD12.0/.1` větvích se nastaví na `E094`, slouží jako předchozí hodnota pro lokální slew/limit s `E096` a může se aktualizovat společně s `E094`. Když jsou oba bity nulové, příslušný store do `E098` se přeskočí. Nevidím žádné další přímé čtení/zápis `E098` mimo blok; není doložené, že by samo bylo časová konstanta.

`E094` následně projde interpolacemi pointerů `0x0A86` a `0x1E5C`; výstup druhé se uloží jako `E028` (`0x9514–0x9528`). Podmíněná větev porovnává `E275<<8` s `E028` a aktualizuje `E024` (`0x953C–0x95D6`). Kód ovladače pak z `E024` a dalších kalibračních vstupů vytváří `E044` (`0xD1D6–0xD248`), aplikuje další korekci a ve větvi `0xD30C–0xD350` zapisuje vypočtenou hodnotu do `PW2`; větev zároveň nastavuje/maže `P8.1`. Tato D1xx/D3xx větev neobsahuje lokální `EXTR` prefix před zápisem `PW2`. Diagnostická vazba pro skupinu 003 pole 4 uvádí `(E044 XOR 0x8000)>>8` jako duty cycle ovladače škrticí klapky; to je popisek diagnostiky, zatímco kódová návaznost je statický důkaz programu.

Výsledkem je podmíněná cesta z tabulky do výstupní PWM větve, nikoli prokázaná jednotka raw tabulky v sekundách nebo čase vstřiku. Časová základna PWM ani fyzické zapojení P8.1 nejsou určeny.

## Návaznost na `E0A8` a přímý idle target

Diagnostický podklad [diagnostic_extended_signals.json](../RE_2026-11-04/diagnostic_extended_signals.json) mapuje `E0A8` jako „idle-speed controller“ v group 008 field 3 a group 009 field 1; zobrazení používá aritmetický posun doprava o 8 a XOR spodního bytu s `0x80`. Uváděná jednotka je procento, ale scaling není live ověřeno.

Kód `0x93A6–0x93AA` skutečně čte `E0A8` jako operand pro `E09A`; `0x93AA` načte také `E0A6`. Naopak kódová větev `0x937A–0x965A` `E0A8` nezapisuje. Zápisy `E0A8` jsou v druhém bloku `0x9E70` a `0x9E7C`; jiné větve jej nulují na `0x9E8E`/`0x9EA2`.

Možný nepřímý vliv je doložen pouze jako podmínka:

1. `E028` se čte na `0x9E12`. Pokud `R8 > E0BC` a současně `E028==0`, uloží se `E0BC=R8` (`0x9E0C–0x9E18`). Při `E028!=0` se tento zápis přeskočí.
2. `0x9E4E–0x9E7C` čte `E0BC` a z dalších hodnot tvoří `E0A8`.

Takže `E028`, jehož hodnota závisí na předchozích korekcích, může změnit větev, která aktualizuje `E0A8`. Neprokazuje to pořadí výpočtů ani běh konkrétního stavu. `0x10D35` nemá přímý store do `E0A8`.

Přímý požadavek volnoběhu `E0D0` je samostatný řetězec popsaný v [idle_targets.md](../RE_2026-11-04/idle_targets.md); `0x10D35` ani tento blok `E09A/E094` jej přímo nezapisují.

## Meze závěru

- Rozdíl AC4329 vs own/OK nedokazuje klimatizační funkci; bity bran nejsou zde fyzicky pojmenované.
- Jednotka `E09A`, `E09C`, `E094`, `E098` ani raw výstupu `0x10D35` není určena.
- Statické xrefy nedokazují, že se větev při konkrétním běhu ECU provede, v jakém pořadí se funkce volají ani jak motor zareaguje.
- Kód kolem `E044` zapisuje do `PW2` a přepíná `P8.1`; fyzické zapojení signálu není ověřeno. Není to důkaz, že `0x10D35` obsahuje dobu vstřiku nebo jiný čas v sekundách.
- Mapování pointerů na file offsety používá běžný DPP0=4 jen pro výslovně uvedené případy; nejde o globální invariant.
