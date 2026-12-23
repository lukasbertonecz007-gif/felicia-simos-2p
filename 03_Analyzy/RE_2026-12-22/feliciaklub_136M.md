# Feliciaklub a motor 136M

22. 12. 2026 · [Přehled motoru na Feliciaklubu](https://www.feliciaklub.cz/typy-motory-13-136m.html) · [Tabulka vaček JMJM](https://jmjm.cz/clanky-skoda-felicia-1300-mpi-casovani-rozvodu.php) · [Dřívější porovnání s dílenskou příručkou](../RE_2026-12-17/rysky_a_casovani_JMJM.md)

## Proč údaj o ventilech nerozhodne o G28

U 136M uvádí klub počátek sání 22° před HÚ a konec výfuku 17° po HÚ při měřicí vůli 0,43 mm. Toto jsou údaje kontrolního měření rozvodu. Jmenovité překrytí je 39° kliky. Úhlový střed těchto dvou okamžiků leží 2,5° před HÚ při střihu ventilů. Nejde o polohu, ve které by musel být shodný zdvih obou ventilů, ani o polohu hrany G28. Tabulka neudává současné měření hrany, pístu nebo jiskry. K 111BA nelze přičíst ani odečíst žádné z těchto čísel. [Kontrola převodu povelu](kontrola_vykladu_12.md)

## Dva kontrolní body pro porovnání kalibrací

Pro výběr otáček používám katalogové body Feliciaklubu, 106 Nm při 2 600 ot/min a 50 kW při 5 000 ot/min. Pro oba jsem zvolil stejný modelový tlak 92 kPa a předpoklady [srovnání čtyř souborů](adaptace_7014_7016.md). Tlak v bodě katalogového maxima neznáme. Nejde o výpočet momentu nebo výkonu.

| Ot/min | Varianta | Základ 11EAC | E0FE po rampě | E0E6 | Rozdíl E0E6 | E2C4 / E2C5 |
|---:|---|---:|---:|---:|---:|---:|
| 2 600 | 4326/7014 i 4329/7016 | 1 863 | 368 | 1 744 | 0 % | 173 / 171 |
| 2 600 | V3 i 50.TUN | 1 863 | 400 | 1 757 | +0,75 % | 173 / 171 |
| 5 000 | 4326/7014 i 4329/7016 | 1 910 | 368 | 1 901 | 0 % | 182 / 180 |
| 5 000 | V3 | 1 988 | 480 | 2 029 | +6,73 % | 182 / 180 |
| 5 000 | 50.TUN | 2 067 | 480 | 2 110 | +10,99 % | 182 / 180 |

E0E6 je interní povel dávky před přičtením kompenzace napětí. U 2 600 ot/min se mění pouze příspěvek přes 10C50, který je podmíněný aktivací plné zátěže. U 5 000 ot/min se mění i 11EAC. Výsledek E2C5 je před dalšími korekcemi výstupů, neurčuje absolutní úhel jiskry. Soubor 4329 je referenční 7016, shoda s celou pamětí auta není doložená.

Výpočet lze zopakovat tímto kódem z kořene projektu v Pythonu. Používá stejné řezy jako kontrola v `overit_adaptace_7016.py`. Pro každý bod se vytváří čistý model. Při posledních dvou krocích musí být vybrané hodnoty shodné.

```python
import sys, json
sys.path.insert(0, "04_Skripty")
from overit_adaptace_7016 import sources, LABELS, inv
from compare_virtual_4326_2026_12_17 import Comparison
images, _ = inv.load_inputs(json.loads(inv.CATALOG.read_text(encoding="utf-8")))
for rpm in (2600, 5000):
    for label, blob in zip(LABELS, sources()[1]):
        lab = Comparison(images, blob)
        history = []
        for i in range(10):
            v = lab.step(rpm=rpm, map_raw=184, tick=(i==0),
                         interval=round(7500000/rpm), short_interval=round(1920000/rpm))
            history.append([v[k] for k in ("base","ramp","E0E6","E2C4","E2C5")])
        assert history[-1] == history[-2] and v["active"] and v["E100"] == 0
        print(rpm, label, history[-1])
```
