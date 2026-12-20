"""Offline interpretation of four stored Simos 2P F4 bytes. Standard library only."""
import argparse
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "03_Analyzy" / "RE_2026-12-16" / "profil_4091cz.json"


def parse_payload(text):
    """Four hex bytes, optionally with length, counter, F4 and the final 03."""
    data = bytes.fromhex(text)
    if len(data) == 4:
        return data
    if len(data) in (7, 8) and data[0] == 7 and data[2] == 0xF4:
        if len(data) == 8 and data[-1] != 3:
            raise ValueError("Za sedmibajtovým blokem musí být koncový bajt 03.")
        return data[3:7]
    raise ValueError("Zadej čtyři hex bajty nebo blok 07 nn F4 aa bb cc dd [03].")


def convert(rule, a, b, nodes):
    """Numeric result before text formatting, or a bit string for type 88."""
    if not 0 <= a <= 255 or not 0 <= b <= 255:
        raise ValueError("Vstup mimo rozsah bajtu.")
    mode, gain, bias = rule["mode"], rule["gain"], rule["bias"]
    if mode == 2:
        return (b + bias) * a * gain
    if mode == 3:
        return (((b << 8) | a) + bias) * gain
    if mode == 9:
        return 1 + (b + bias) * a * gain
    if mode == 11:
        return "".join(str((b >> i) & 1) if a & (1 << i) else " " for i in reversed(range(8))).strip()
    if mode == 15:
        if rule["type"] not in ("8C", "93") or len(nodes) != 17 or sorted(nodes) != nodes:
            raise ValueError("Nepodporovaná převodní křivka.")
        q, r = divmod(b, 16)
        return nodes[q] + (nodes[q+1] - nodes[q]) * r // 16 - a
    if mode == 99 and rule["type"] == "98":
        return a * b * gain
    raise ValueError(f"Nepodporovaný typ {rule['type']}.")


def command_range(q):
    """Return possible E2C5 inputs. No physical angle is inferred."""
    if 4 <= q <= 64:
        return [max(0, 4*q-17), 255 if q == 64 else 4*q-14]
    return None


def decode(profile, number, payload):
    name = f"{number:03d}"
    if name not in profile["groups"] or len(payload) != 4:
        raise ValueError("Neznámá skupina nebo počet bajtů.")
    group = profile["groups"][name]
    results = []
    for field, b in zip(group["fields"], payload, strict=True):
        rule = profile["types"][field["type"]]
        a = field["parameter"]
        value = convert(rule, a, b, field["nodes"])
        rendered = value if isinstance(value, str) else rule["format"] % value
        results.append({"field":field["name"], "type":field["type"], "A":a, "B":b,
                        "display_model":rendered, "unit":rule["unit"]})
    result = {"group":name,"input_hex":payload.hex(" ").upper(),"fields":results}
    if group["fields"][1]["type"]=="98":
        result["E258_internal_kPa"] = payload[1]/2
        result["E258_note"] = "Interní tlak může pocházet i z náhradní hodnoty. Typ 98 sám nedokládá měření hmotnosti vzduchu."
    if number == 18:
        result["E2C5_range"] = command_range(payload[3])
        result["warning"] = ("Model diagnostického pole, skutečný předstih vůči HÚ neověřen."
                             if result["E2C5_range"] else "Pole 4 je mimo doložený rozsah 04 až 40 hex.")
    if number in (2,13):
        result["warning"] = "E251 je diagnostické pole km/h. Přívod signálu do sériové Felicie 1.3 MPI není doložen."
        if number == 13:
            result["warning"] += (" Koeficient 1026C je nulový. Z pole 4 nelze odečíst skutečnou spotřebu."
                                  if payload[3]==0 else " Nenulové pole 4 neodpovídá prověřené výpočetní cestě těchto ROM.")
    if number == 7:
        result["warning"] = "007.2 a 007.3 jsou oddělené adaptace. Výběr E0AE vyžaduje současně FD18.15 a FD18.6."
    if number == 19:
        if any(b > 1 for b in payload[1:]):
            result["warning"] = "Ve sledovaném kódu jsou pole 2–4 vždy 00 nebo 01."
        else:
            mask = (payload[1]<<6) | (payload[2]<<4)
            result["FD18_and_50"] = f"{mask:02X}"
            result["component_if_same_state"] = {0:"E08C",16:"E090",64:"E08E",80:"E092"}[mask]
            result["warning"] = "Skupina neobsahuje FD18.15. Samotná maska neurčuje sadu kalibrací."
    return result


def main():
    parser = argparse.ArgumentParser(description="Offline model F4 pro Felicii 1.3 MPI, bez přístupu ke K-line.")
    parser.add_argument("group", help="Desítkové číslo skupiny 001–021 nebo 097–099.")
    parser.add_argument("data", nargs="+", help="Čtyři bajty hex nebo 07 nn F4 aa bb cc dd [03].")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{1,3}", args.group):
        parser.error("Číslo skupiny musí být desítkové.")
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    try:
        result = decode(profile, int(args.group), parse_payload(" ".join(args.data)))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
