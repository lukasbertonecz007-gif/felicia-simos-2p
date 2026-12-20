"""Rebuild the page hit index from a local PDF folder or the public EPOWERING catalog."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unicodedata
from urllib.parse import quote
from urllib.request import urlopen
from pypdf import PdfReader

CATALOG="https://epowering.cz/dilenske-prirucky/skoda-felicia"
OUT=Path(__file__).resolve().parents[1]/"03_Analyzy"/"RE_2026-12-16"
PATTERNS={
    "Simos":r"simos2p|j361|135m|136m",
    "rychlost":r"tachomet|rychlomer|snimacrychlost|signalrychlost|rychlostivozid|rychlostijizd|kmh|g22(?!\d)|g68(?!\d)",
    "otacky":r"otackomer|snimacotacek|g28(?!\d)|g40(?!\d)",
    "faze":r"setrvac|predstih|uhelzazeh|uhluzazeh|horniuvrat|polohyklikov",
    "vstupy":r"skrticiklap|teplotynasav|tlakunasav|spinacklimati|kompresorklimatiz|volicpak|volicipak",
    "ABS":r"j104|g4[4-7](?!\d)|antiblokovac|snimacotacekkola",
}
CHECKS=[
    ("40–43, 53–54","Simos 135M/136M a mechanický náhon. Bez absolutní reference zážehu."),
    ("10, 23–24, 33–34","Rozlišení náhonu a snímače otáček. Montážní poloha výřezu se zubem."),
    ("10","Také mechanický náhon. Motor AEE, odlišné řízení."),
    ("10","Jiná motorizace. Nelze přenášet údaje vstřiku."),
    ("181–185, 347–351, 389–394, 405–408, 435–438","J361, G28, výbava s klimatizací a samostatná větev ABS."),
    ("5, 59–60","Klimatizace. Propojení J361 je přesněji popsáno v elektrických schématech."),
    ("40, 42, 44","Přístrojový panel a mechanický náhon tachometru."),
    ("15–17","Přechod mezi schématy 31 a 43 podle data výroby."),
    ("3, 6–8","Čtení symbolů, spojení a křížových odkazů ve schématech."),
    ("25–26, 93–94","Mono-Motronic má jiné měřené skupiny a zapalování."),
    ("26–31, 56–57, 87","002.3, 007, 019, vynechané skupiny, kontrola G28."),
    ("15, 89–93","Motor 1.6 s jinou jednotkou 1AV."),
    ("32–41","Příprava směsi dieselu. Nepřenosná na zážehový motor."),
    ("57, 60","Otáčkoměr G5, spojení T52/6 a T10c/7."),
    ("5, 17, 21","Rozmístění prvků a vypsané kontakty J361."),
    ("81–94","Vlastní diagnostika ABS. Přenos rychlosti do motorové ECU nedoložen."),
    ("34, 69–70, 90","Hřídelka, pastorek a náhon rychloměru."),
]


def compact(text):
    plain=text.lower().translate(str.maketrans("øìèòïù¹¾","recndusz"))
    return re.sub("[^0-9a-z]","",unicodedata.normalize("NFKD",plain))


def run(folder,online):
    folder.mkdir(exist_ok=True,parents=True)
    if online:
        with urlopen(CATALOG,timeout=30) as f:
            page=f.read().decode("utf-8")
        urls=re.findall(r'changeView\("(https://epowering\.cz/data/[^"]+?\.pdf)"\)',page)
        if len(urls)!=len(CHECKS):
            raise ValueError("Catalog changed, review file order.")
        (folder/"index.html").write_text(page,encoding="utf-8")
    else:
        urls=re.findall(r'changeView\("(https://epowering\.cz/data/[^"]+?\.pdf)"\)',
                        (folder/"index.html").read_text(encoding="utf-8"))
    entries=[]
    hits={}
    for i,(url,(pages,note)) in enumerate(zip(urls,CHECKS,strict=True),1):
        source=quote(url,safe=":/,")
        path=folder/f"{i:02}.pdf"
        if online and not path.exists():
            with urlopen(source,timeout=60) as f:
                body=f.read()
            if not body.startswith(b"%PDF"):
                raise ValueError(source)
            path.write_bytes(body)
        h=hashlib.sha256(path.read_bytes()).hexdigest()
        pp=[p.extract_text() for p in PdfReader(path).pages]
        cells=[compact(p) for p in pp]
        short=[n for n,p in enumerate(pp,1) if len(p)<50]
        hits[str(i)]={k:[n for n,p in enumerate(cells,1) if re.search(pat,p)] for k,pat in PATTERNS.items()}
        hits[str(i)]["short_text"]=short
        entries.append([i,url.rsplit("/",1)[1],len(pp),len(short),pages,note,h,source])
    assert sum(r[2] for r in entries)==2056
    dst=OUT/"prirucky_17.csv"
    if dst.exists():
        with dst.open(encoding="utf-8-sig") as src:
            old=list(csv.reader(src,delimiter=";"))[1:]
        assert [(a[1],a[6]) for a in old]==[(a[1],a[6]) for a in entries],"Source files changed"
    with dst.open("w",encoding="utf-8-sig",newline="") as f:
        wr=csv.writer(f,delimiter=";",lineterminator="\n")
        wr.writerow(["číslo","soubor","stran","stran_pod_50_znaků","vybrané_strany_PDF","výsledek","SHA256","zdroj"])
        wr.writerows(entries)
    (OUT/"index_prirucek.json").write_text(json.dumps({"catalog":CATALOG,"patterns":PATTERNS,"page_hits":hits},
                                              ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(len(entries),sum(r[2] for r in entries),sum(r[3] for r in entries))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--folder",type=Path)
    opt=parser.parse_args()
    if opt.folder:
        run(opt.folder,False)
    else:
        with tempfile.TemporaryDirectory() as d:
            run(Path(d),True)
