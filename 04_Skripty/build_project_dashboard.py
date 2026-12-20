"""Refresh the standalone inventory view and the GitHub overview image."""

import csv
import json
import re
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "03_Analyzy/RE_2026-12-03"
HTML = ROOT / "docs/prehled-map.html"
IMAGE = ROOT / "docs/img/stav-map.png"
STATES = {"plně ověřeno": "verified", "částečně podloženo": "partial"}
COLORS = {
    "background": "#111816",
    "text": "#edf5ef",
    "muted": "#a4b9ab",
    "green": "#64cf92",
    "amber": "#e8ad62",
    "line": "#33463b",
}


def evidence_links(evidence):
    links = []
    for entry in evidence:
        candidate = (SOURCE / entry).resolve()
        if not candidate.is_relative_to(ROOT) or not candidate.is_file():
            continue
        path = candidate.relative_to(ROOT).as_posix()
        label = candidate.stem.replace("_", " ")
        links.append((label, "../" + quote(path, safe="/")))
    return links


def read_data():
    raw = json.loads((SOURCE / "inventar_kalibraci.json").read_text(encoding="utf-8"))
    with (SOURCE.parent / "RE_2026-12-15/winols_16.csv").open(encoding="utf-8-sig", newline="") as stream:
        tips = {r["table"]:r for r in csv.DictReader(stream, delimiter=";")}
    if len(tips) != 16 or set(tips) - {row["offset"] for row in raw["inventory"]}:
        raise ValueError("Check WinOLS cross-references against the current inventory")
    maps = []
    for row in sorted(raw["inventory"], key=lambda entry: int(entry["offset"], 16)):
        selection = row.get("selection_and_corrections", "")
        if isinstance(selection, dict):
            selection = f'{selection["variant"]} → {selection["destination"]}'
        tip = tips.get(row["offset"])
        match = ""
        if tip:
            match = f'{tip["tip"]} · {tip["classification"]}'
            if tip["delta_bytes"] != "0":
                match += f' · +{tip["delta_bytes"]} B od {tip["start"]}'
        maps.append({
            "offset": row["offset"],
            "status": STATES[row["status"]],
            "role": row.get("role") or "Úloha uvedená v inventáři.",
            "dimensions": row.get("dimensions", ""),
            "encoding": row.get("encoding", ""),
            "lookupMode": row.get("lookup_mode", ""),
            "axes": row.get("axis_units") or row.get("axes", ""),
            "axisOffsets": row.get("axes", ""),
            "calls": row.get("calls", ""),
            "tip": match,
            "selection": selection,
            "formula": row.get("unit_and_formula", ""),
            "missing": row.get("missing", ""),
            "evidence": evidence_links(row.get("evidence", [])),
        })
    if len({item["offset"] for item in maps}) != len(maps):
        raise ValueError("Inventory contains duplicate addresses")
    with (SOURCE / "nepokryte_useky_kalibrace.csv").open(encoding="utf-8-sig", newline="") as stream:
        gaps = [row for row in csv.DictReader(stream, delimiter=";") if row["all_zero"] == "False"]
    return {
        "maps": maps,
        "gaps": len(gaps),
        "gapBytes": sum(int(row["bytes"]) for row in gaps),
    }


def write_dashboard(data):
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    document = HTML.read_text(encoding="utf-8")
    pattern = r'(<script type="application/json" id="map-inventory">).*?(</script>)'
    updated, count = re.subn(pattern, lambda match: match[1] + payload + match[2], document, flags=re.DOTALL)
    if count != 1:
        raise ValueError("Expected one embedded inventory in the dashboard")
    HTML.write_text(updated, encoding="utf-8", newline="\n")


def font(size, bold=False):
    windows = Path("C:/Windows/Fonts") / ("segoeuib.ttf" if bold else "segoeui.ttf")
    if windows.exists():
        return ImageFont.truetype(str(windows), size)
    fallback = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(fallback, size)


def write_image(data):
    maps = data["maps"]
    verified = sum(item["status"] == "verified" for item in maps)
    partial = len(maps) - verified
    percent = f"{100 * verified / len(maps):.1f}".replace(".", ",")
    columns = 23
    rows = (len(maps) + columns - 1) // columns
    grid_y, cell, step = 267, 25, 30
    footer_y = grid_y + rows * step + 14
    image = Image.new("RGB", (1180, max(550, footer_y + 42)), COLORS["background"])
    draw = ImageDraw.Draw(image)

    def label(x, y, value, size, color="text", bold=False):
        draw.text((x, y), value, font=font(size, bold), fill=COLORS[color], anchor="lt")

    label(52, 33, "SIEMENS SIMOS 2P  /  5WP4326", 19, "green", True)
    label(52, 67, "Mapa kalibrací Felicie", 50, bold=True)
    label(52, 150, f"{verified} / {len(maps)}", 66, bold=True)
    label(54, 222, "plně ověřených tabulkových adres", 22, "muted")
    draw.line((786, 147, 786, 494), fill=COLORS["line"], width=2)
    label(826, 150, percent + " %", 54, "green", True)
    label(827, 211, "pokrytí identifikovaného inventáře", 19, "muted")
    label(826, 281, str(partial), 41, "amber", True)
    label(827, 332, "částečně podložených adres", 19, "muted")
    label(826, 401, str(data["gaps"]), 41, bold=True)
    label(827, 451, "nepřiřazených nenulových úseků", 19, "muted")

    for index, item in enumerate(maps):
        row, column = divmod(index, columns)
        x, y = 54 + column * step, grid_y + row * step
        color = "green" if item["status"] == "verified" else "amber"
        draw.rounded_rectangle((x, y, x + cell, y + cell), radius=5, fill=COLORS[color])
        if color == "amber":
            draw.ellipse((x + 10, y + 10, x + 15, y + 15), fill=COLORS["background"])
    label(54, footer_y, "Jedno políčko odpovídá jedné tabulkové adrese.", 17, "muted")
    IMAGE.parent.mkdir(parents=True, exist_ok=True)
    image.save(IMAGE, optimize=True)


def main():
    data = read_data()
    write_dashboard(data)
    write_image(data)
    print(f"Generated dashboard and overview for {len(data['maps'])} addresses.")


if __name__ == "__main__":
    main()
