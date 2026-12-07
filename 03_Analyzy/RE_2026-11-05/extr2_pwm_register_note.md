# EXTR#2: druhý PWM registr je PP2 v ESFR

5. 11. 2026. Ponechány původní BINy, instalovaný modul i nezměněný automatický výpis. Výklad registru se zde opravuje podle raw instrukcí a primární dokumentace.

| Offset | Raw bajty | Správný účinek |
|---|---|---|
|17E38|D190|EXTR#2, dva následující instrukční přístupy do rozšířené SFR oblasti|
|17E3A|E61A0000|reg1A→F034/PT2, vynulování PWM counteru|
|17E3E|E61EFF7C|reg1E→F03C/PP2, perioda31999|

[C166 ISA, strany39/77](https://www.keil.com/dd/docs/datashts/infineon/c166ism.pdf) určuje rozsah počtem instrukcí; vícecyklová instrukce se počítá jako jedna. Dvě následné MOV jsou tedy obě pod EXTR. [C167UM, tabulka16-2](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf) rozlišuje PW2=FE34, PT2=F034 a PP2=F03C.

Aktuální [Ghidra výpis](throttle_probe/targeted_listing.tsv) na17E3A správně ukazuje F034, ale na17E3E vypisuje FE3C. To neodpovídá celé sekvenci definované ISA. [Strojový audit](throttle_controller.json) zachovává i původní automatický řádek vedle správných adres. V souboru c166.sinc je pro vyšší hodnoty contextCounter používán zápis na inst_start, zatímco ukončení používá inst_next; možný vztah k této odchylce je implementační hypotéza, nikoli zde ověřená oprava modulu.

Runtime zápisy D32A/D34C nemají tento lokální prefix a používají normální PW2 naFE34. Odchylka inicializačního popisku proto nebrání rozboru jejich raw aritmetiky. Při odlišných dynamických kontextech by bylo třeba přístupy znovu vyhodnotit.
