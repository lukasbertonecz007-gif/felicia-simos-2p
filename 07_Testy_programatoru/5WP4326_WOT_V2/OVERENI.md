# 5WP4326 WOT Fuel V2

7. 12. 2026. **[Zkušební BIN V2](5WP4326_WOT_FUEL_V2_TEST.BIN)** má 131 072 B. Základem je úplný OK4326 se shodnými kalibračními daty jako ve vlastním 5WP4326. V1 použila polovinu přírůstků z 50.TUN po zaokrouhlení dolů. V2 používá celou referenční křivku palivového přídavku `10C50`. Přenos se týká jediné kalibrační tabulky. [Původ V1 a reference](../5WP4326_WOT_V1/OVERENI.md) · [Rozbor 50.TUN](../../03_Analyzy/RE_2026-11-05/50TUN_rozbor.md)

| Uzel v ot/min | Série | V1 | V2 |
|---:|---:|---:|---:|
| 2240 | 23 | 23 | 24 |
| 2528 | 23 | 24 | 25 |
| 2880 | 23 | 24 | 26 |
| 3168 | 23 | 25 | 27 |
| 3488 | 23 | 25 | 28 |
| 4000 | 23 | 26 | 29 |
| 4448 | 23 | 26 | 30 |
| 5216 | 23 | 27 | 31 |
| 5856 | 23 | 27 | 31 |

Přídavek se uplatní v ustálené větvi plné zátěže s `FD2E.1=0`. Nejvýše přidá **1,5625 procentního bodu k násobiteli** proti V1. Při neutrálním nastavení ostatních členů v horních uzlech je to poměr `287/283`, tedy přibližně **+1,41 % k výslednému násobiteli**. Ve stejném modelovém bodě při 4000 ot/min a 92 kPa jde povel F742 ze **2148 na 2170 počtů T1**. Skutečná směs a změna výkonu vyžadují provozní údaje. [Palivový výpočet a podmínky modelu](../../03_Analyzy/RE_2026-12-04/palivo_ustalena_plna_zatez_4326.md)

BIN se proti OK4326 i V1 liší v devíti buňkách na `10C57–10C5F` a ve dvou bajtech kontrolního součtu. **CRC `E253`** souhlasí po zpětném načtení uloženého souboru a dvěma výpočty. Kontrola interpolace pokryla všech 65 536 vstupních hodnot otáček. [Reprodukční skript](../../04_Skripty/build_5wp4326_wot_fuel_v2.py)

```text
SHA-256  286e26a3f7e52eb4a9bf994a55139fff05b153db377ac4c5751a9a8c425dee2d
```

Pro porovnání pocitu použij V1 a V2 se stejnou hruškou, palivem, převodem, rozsahem otáček a zahřátím motoru. Krátké srovnání má smysl na uzavřeném úseku. Pokud motor začne cukat, klepat nebo vadnout, uber plyn a vrať se k V1. [Haltech k zatěžování při zkouškách](https://support.haltech.com/portal/en/kb/articles/applying-load-to-the-engine)
