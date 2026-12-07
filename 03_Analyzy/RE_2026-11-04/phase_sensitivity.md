# Přesný účinek zpracovaného fázového bajtu

4. 11. 2026. Navazuje na [raw aritmetiku z 3. 11.](../RE_2026-11-03/phase_fraction_checks.md). V tomto pokračování nevznikl změněný BIN ani žádný povel pro ECU.

Pro stavovou větev od `0x2CB8` je doložené:

```text
F76E = ceil(D/2) - floor((A*D + 256)/512)
A = 255 - R6
```

`A` je zpracovaná hodnota konkrétního slotu; není automaticky rovná neopravené buňce ROM. Uvedený výpočet předchází dalším omezením a plánování výstupu.

## Nové ověření

Pro šest syntetických period z běžného rozsahu RPM prošlo všech 256 byte hodnot A. **1 530 sousedních porovnání** potvrdilo:

- Zvýšení A nikdy nezvětší F76E.
- Krok rozdílu je vždy `floor(D/512)` nebo `ceil(D/512)` timerových počtů.
- Pro testované rozsahy nevzniká podtečení odčítání; výsledek leží mezi nulou a `ceil(D/2)`.

Bylo dále vyhodnoceno **306 syntetických variant** pro A=104,170,239 a změny −8 až +8. Žádné buňky skutečné tabulky nebyly přepsané. Model používá jen aritmetický úsek, jehož raw bajty byly znovu ověřené ve vlastním obrazu.

| Syntetická otáčková hodnota | D=floor(7 500 000/RPM) | A=170 → 171: změna vypočteného intervalu | Pouze při nominálních 4 µs/count |
|---:|---:|---:|---:|
| 1000 | 7500 | −15 počtů | −60 µs |
| 2000 | 3750 | −7 počtů | −28 µs |
| 4000 | 1875 | −3 počty | −12 µs |

Tím je doložený směr a kvantování účinku v dané větvi. Není tím prokázané, že stejně velká změna jedné ROM buňky vždy vyvolá tuto změnu výstupu: mezi tabulkou a slotem jsou interpolace, filtry a korekce; za výpočtem jsou další časovací limity.

## Co stále chybí pro ° před HÚ

Výpočet určuje zlomek interní periody. Pro absolutní úhel je navíc nutný její vztah ke klikové hřídeli, správná zachycená hrana a nulový referenční bod. Čas 4 µs je zatím nominální inference z diagnostiky, nikoli měřený takt. Proto CSV neoznačuje výsledek jako °BTDC a nepřevádí jej podle geometrie jiného motoru.

[CSV všech variant](phase_sensitivity.csv), [strojový audit a limity](phase_sensitivity.json), [reprodukční skript](../../04_Skripty/phase_sensitivity_2026_11_04.py).
