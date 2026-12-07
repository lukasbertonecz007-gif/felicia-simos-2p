# Aritmetický audit raw instrukcí na offsetu 0x2CC0

Datum: 3. 11. 2026. Zkontroloval jsem souvislých 80 bajtů do 0x2D0F včetně ve všech třech 128KiB obrazech. Kódové bajty jsou ve vlastním 5WP4326, OK4326 a AC4329 totožné; SHA-256 řezu: B3471F0689DFE9533D7AF513DC5F924E6E2B4A9E24ACC6200AED588EFC222D9C.

Model přesně simuluje raw word operace C166 pro 10,240 případů: 40 vybraných hodnot D přes celé u16 hranice a 256 všech hodnot R6 v rozsahu byte. Neshody s algebraickým kandidátem: F776 0, mezivýsledek Q 0, F76E 0.

## Ověřená algebra pro testovaný rozsah

- A = 255 − R6 pro byte R6.
- F776 = ceil(D / 2), vytvořeno prvním MULU, SHL a ADDC.
- Q = floor((A × D + 256) / 512), tedy celočíselné zaokrouhlení half-up z A×D/512.
- F76E = (ceil(D/2) − Q) mod 65536.

Příklad hranice zaokrouhlení: A×D = 255 dává Q=0; 256 dává Q=1; 257 dává Q=1. Model obsahuje přímý průchod MDH/MDL a stackem: uloží výsledek low×0x80, spočítá high×0x80 a obnoví MDL do R5 a MDH do R10. R4 zůstává 0x80 napříč MULU, protože MULU GPR operand nemění.

## Hranice interpretace

To potvrzuje aritmetickou funkci tohoto úseku raw kódu, ne fyzickou jednotku. Není přiřazen úhel, stupně, doba v ms ani perioda timeru. C11A je oddělený helper s nově ověřenou raw formulí; tato kontrola z něj nedělá nominal-millisecond převod. Není to fyzická CPU/ECU emulace a neřeší přerušení, takt, periferie ani skutečný chod motoru.

Raw bajty, jednotlivé instrukční hranice, vstupní SHA, D testovací sada, okrajové příklady, limity a primární manuály jsou v phase_fraction_checks.json.

Zdroje: [Infineon C166 Family Instruction Set Manual](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf) a [Siemens/Infineon C167 Derivatives User's Manual](https://community.infineon.com/gfawx74859/attachments/gfawx74859/LegacyMicrocontrollers/6434/1/2594108.pdf).
