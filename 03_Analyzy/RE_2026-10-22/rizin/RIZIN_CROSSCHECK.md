# Rizin 0.9.1: nezávislé dekódování C166

Použil jsem oficiální statický Windows ZIP Rizin 0.9.1 z release `rizinorg/rizin`. ZIP má 115,391,593 bajtů. SHA-256 vypočtené lokálně je `2d14e0a6ecba1196dcd742d63de83bbaffed2a7a78ef5a0a9b4e92a0f73d1d28`, shodné s digestem u GitHub release assetu. Portable archiv je v `08_Nastroje/RE_2026-10-22/rizin/`; systémová instalace se neprovedla. Verze spuštěného programu: `rizin 0.9.1 @ windows-x86-64`, commit `c3a90e9226d977f58f4e9c75f78fa6b07afe13c7`.

Každý výpis používá `-n -N -a c166 -b 16 -m 0` a ručně zadaný offset. Tím se raw obraz mapuje 1:1 od adresy nula, nepoužijí se uživatelské skripty, importní metadata ani automatický xref průchod. Nepoužil jsem Rizin DPP/EXTP xrefy. Úplné řezy jsou v `OK4326_raw_disassembly.txt` a `OWN0_raw_disassembly.txt`; kontrolní údaje a hashe vstupů jsou v `rizin_manifest.json`.

## Potvrzené instrukční úseky

| Offset | Rizin dekódování | Význam ověřený z bajtů |
|---|---|---|
| `0x00000` | `JMPS 0x017A98` | Reset vector přechází na startovací kód. |
| `0x17A9E` | `MOV DPP0,#4`; `MOV DPP1,#5`; `MOV DPP2,#6` | Stejná inicializace je přítomná v OK4326 i vlastním dumpu. |
| `0x04142` | `CALLS 0x01C3A8` | Volání helperu je přítomné v obou obrazech. |
| `0x041A6` | `MOV R12,#0x099A` | Začátek výběru RPM osy; následující volání je vidět v surovém výpisu. |
| `0x041B6` | `MOV R12,#0x07A1` | Výběr u8 zatěžovací osy. |
| `0x041D0` | `MOV R12,#0x1EAC` | Výběr tabulky. |
| `0x041D4` | `CALLS 0x01C42C` | Volání bilineární helper rutiny je přítomné v obou obrazech. |

Při použití DPP0=4 z této startovací sekvence a vzorce z manuálu `physical = (DPP << 14) + (offset & 0x3FFF)` vychází z `0x099A`, `0x07A1` a `0x1EAC` fyzické adresy `0x1099A`, `0x107A1` a `0x11EAC`. Jde o ruční přepočet nad potvrzenými bajty; Rizinovy automatické adresní odkazy jsem nepoužil.

Opcode `48 5B` se v OK4326 i own_0 vyskytuje na `0x1C2CC`, `0x1C31E` a `0x1C51C`. `rz-asm -a c166 -b 16 -d 485B` i Rizin nad oběma obrazy vypisují `CMP R5,[R3]`. Infineonův formát `CMP Rwn,[Rwi] = 48 n:10ii` rozkládá druhý bajt `5B` na `n=5` a index `i=3`, takže starý text `CMP R5,[R12]` je chybný.

Rizin odhalil také chybu ve vlastním dekodéru: v OK4326 jsou na `0x04136` bajty `C2 FD 54 E2`. Rizin vypíše `MOVBZ RH6, ...`; word cíl uložený v poli `RR=FD` a potvrzený Ghidra výpisem je `R13`. Infineonův manuál definuje `MOVBZ reg,mem` jako zero-extend bajtu do word registru. Vlastní Rizin zdroj potvrzuje příčinu: `MOVBZ_reg_mem` je seskupený s byte-destination instrukcemi a volá `c166_instr_reg_mem(instr, true)`, takže Rizin vybírá byte alias `RH6`. V own_0 je offset 0x04136 ve FF vyplněném čtecím otvoru, takže tam se tato instrukce nevyskytuje. Tato neshoda znamená, že ani správný výstup Rizin pro `48 5B` z něj nedělá autoritu pro všechny operandy. Zdroj: [Rizin C166 disassembler](https://github.com/rizinorg/rizin/blob/v0.9.1/librz/arch/isa/c166/c166_disas.c).

Rizin C166 plugin byl přidán v 0.9.0 a v 0.9.1 je součástí oficiálního vydání. Zdroj obsahuje DPP/EXT analýzu; její adresní výstupy zde zůstávají mimo důkazní řetězec. Kód analyzeru zachází s EXTP page hodnotou jako s adresou obsahující i DPP registr, zatímco Infineon popisuje EXTP jako nahrazení použité DPP page. Bez samostatného ověření proto EXTP/DPP xrefy nepoužívat.

## Primární zdroje

- [Oficiální release Rizin 0.9.1](https://github.com/rizinorg/rizin/releases/tag/v0.9.1) a [release notes 0.9.0, které přidaly C166](https://github.com/rizinorg/rizin/releases/tag/v0.9.0); [PR #6321](https://github.com/rizinorg/rizin/pull/6321).
- [C166 analysis plugin ve zdrojích Rizin 0.9.1](https://github.com/rizinorg/rizin/blob/v0.9.1/librz/arch/p/analysis/analysis_c166.c) a [dekodér instrukcí](https://github.com/rizinorg/rizin/blob/v0.9.1/librz/arch/isa/c166/c166_disas.c).
- [Infineon C166 Family Instruction Set Manual V2.0, 2001-03](https://www.infineon.com/gated/c166-ism-v2.0-2001-03_7001a149-68a4-4ff4-8cd6-4982810f53b8); čitelná kopie téhož manuálu: [PDF hostovaný Keil](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf).
- [Infineon C167CR/C167SR datasheet](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf?ack=t&fileId=db3a304412b407950112b41daf9f30b4), který uvádí DPP0–DPP3 na `FE00`–`FE06` a jejich reset values.