# PCB fotografie ECU — viditelné součástky a meze určení

Datum: 2026-10-24. Podklady: 8 fotografií z `C:\Users\Lukasbertone\Desktop\fotky PCB ECU klíma`. Zkoumal jsem jen obraz a veřejné dokumenty výrobců. PCB, ECU ani auto jsem neovládal ani elektricky neměřil.

## Co lze potvrdit z potisku a datasheetů

| Potisk čitelný na fotografii | Potvrditelná obecná role podle výrobce | Co z fotografie určit nelze |
|---|---|---|
| Infineon SAK-C167SR-LM, GA-T; další řádky Siemens '95 / 0424 | Hlavní 16bit MCU rodiny C166. Datasheet C167SR-LM uvádí ROMless provedení, 2 KiB interní RAM a 2 KiB XRAM. | Samotný potisk neurčuje ECU firmware ani přiřazení jednotlivých pinů k akčním členům. Čísla GA-T/0424 zde nepřekládám na revizi či datum bez výrobcova markovacího klíče. |
| HIP9010AB; P0144AADB | Renesas/Intersil engine-knock signal processor: dva vstupy senzorů, programovatelné filtry a SPI řízení. | Neprokazuje, které piny ECU jsou připojeny ke kterému senzoru ani nastavení ve firmware. |
| Infineon TLE4226G; VC538510N05 / 0540 | Šestikanálový low-side spínač: IN1–4 → 50 mA, IN5–6 → 500 mA; vstupy aktivní high, výstupy Q1–Q6 jsou nízkostranné spínače; má diagnostiku/status a ochrany. | Nelze z role samotné určit, zda tento ECU používá některý kanál pro relé, cívku, kontrolku, solenoid či jinou zátěž. Přiřazení „vstřikovač“ z pouhého typu driveru by nebylo podložené. |
| TI TPIC0107B; `5G.CJ39T` | Dvoukanálový inteligentní H-bridge pro reverzní DC motor, s řízením DIR/PWM, výstupy OUT1/OUT2 a status diagnostikou. TI uvádí automobilové příklady idle-speed/cruise-control aplikací, ale jde o typické použití součástky, ne důkaz funkce v této ECU. | Fotky neukazují připojený motor ani netlist; nelze tvrdit, jaký aktuátor tato deska řídí. |
| ST logo a potisk `93C56 6 K4J0F` (přesný suffix/lot nejasný) | Pravděpodobně EEPROM rodiny ST93C56/M93C56: 2 Kbit Microwire, organizace x8 nebo x16 podle zapojení pinu ORG. | Přesné suffixové provedení, nastavená organizace ani obsah paměti nejsou z fotky zjistitelné. Neodvozuji z toho imobilizér, adaptace ani kalibrace. |
| `DPS 326718`, `R7014A`, `L0206CNXX`, `F30V6 KG030` | **Neidentifikováno.** Potisk z fotografie je čitelný, ale v dohledaných primárních datasheetech výrobce jsem nenašel specifikaci ani ověřitelné označení tohoto dílu. | Žádná funkce mu není přiřazena. Sekundární internetové nabídky a fóra jej různě označují jako ECU driver, ale bez primárního zdroje je nepoužívám jako důkaz. Může jít o specifický automobilový/custom IC; to zůstává hypotéza. |
| Krystal s potiskem `8.0000` | Viditelný 8 MHz rezonátor/krystal. | Z fotografie samotné nelze potvrdit, ke kterému oscilátoru či vstupům je přesně zapojen ani zda jde o hlavní takt MCU. |

## TLE4226G a možná vazba na C167 CC0/CC3

Infineonův datasheet TLE4226G uvádí top-view pinout: IN1–IN4 jsou piny 1–4, IN5/IN6 piny 9/10; odpovídající výstupy Q1–Q4 jsou piny 24–21 a Q5/Q6 piny 16/15. Datasheet C167CR/C167SR uvádí, že CC0–CC3 jsou compare-output/capture-input alternativní funkce P2.0–P2.3, fyzické piny 47–50 pro P-MQFP-144-8.

Na dodaných fotografiích lze vidět měděné spoje a prokovy v okolí CPU i TLE4226G, ale ne celý signálový průchod. Některé stopy mizí do prokovů; opačná strana není vyfotografovaná a počet vrstev desky není ověřený. Celý spoj od konkrétního vývodu MCU ke konkrétnímu vstupu driveru nelze z těchto snímků spolehlivě ověřit. Proto **nepotvrzuji**, že CC0/CC3 vedou na IN1/IN2 nebo na jakýkoli kanál TLE4226G. Stejně tak z pouhé přítomnosti TLE4226G nepřiřazuji žádný výstup vstřikovači nebo zapalovací cívce.

K tomuto ověření by byl potřeba čitelný netlist/schéma nebo navazující elektrická kontinuita na odpojené desce; žádné měření nebylo provedeno.

## Zdroje výrobce

- [Infineon C167CR/C167SR Data Sheet V3.3, 2005-02](https://www.infineon.com/assets/row/public/documents/10/57/infineon-c167cr-ds-en.pdf) — derivative ROM table p. 6; Port 2 CC0–CC3 and package pins pp. 11–12; memory/core overview pp. 27–30.
- [Infineon TLE4226G Data Sheet, 2002-10-21](https://media.digikey.com/pdf/Data%20Sheets/Infineon%20PDFs/TLE4226G.pdf) — manufacturer-authored data sheet mirrored by DigiKey; device role p. 1, pin assignments p. 2, behavior p. 4.
- [Renesas HIP9010 Data Sheet FN3601 Rev.4.00](https://www.renesas.com/en/document/dst/hip9010-datasheet) — p. 1 identifies HIP9010AB and engine-knock role; p. 2 block diagram and analog/SPI pins.
- [ST M93C56-W product page](https://www.st.com/en/memories/m93c56-w.html) and [ST M93Cx6 data sheet DS1077 Rev.20](https://www.st.com/resource/en/datasheet/m93c56-w.pdf) — family capacity/interface and organization. The photograph’s older partial marking is not enough to assert a full order code.
- [TI TPIC0107B product guide](https://www.ti.com/download/aap/pdf/section4control.pdf) — manufacturer product description; [TI TPIC0107B data sheet SLIS067A, mirrored copy](https://www.cselettronica.com/datasheet/TPIC0107.pdf) — top-view pinout and H-bridge operation. The data sheet itself is a TI document; its available host is a third-party mirror.
