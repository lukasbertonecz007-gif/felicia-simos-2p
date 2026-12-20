"""Refresh the static offline F4 decoder using the checked profile and Python arithmetic."""
import json
import re
from simos_4091_decode import PROFILE, ROOT, convert


PAGE = ROOT / "docs" / "diagnostika-4091.html"
SAMPLES = {1:"19 AB 21 00",2:"19 50 00 04",3:"19 50 0A 80",4:"19 50 14 02",
           5:"19 88 AB 68",6:"19 50 0A 14",7:"0A 80 80 04",8:"19 18 80 03",
           9:"80 00 AB 19",10:"80 21 20 80",11:"14 00 80 01",12:"19 50 80 21",
           13:"19 50 00 00",14:"80 80 80 80",15:"19 50 80 80",16:"19 50 80 80",
           17:"20 1E 24 28",18:"19 50 80 21",19:"19 00 01 00",20:"19 50 AB 07",
           21:"00 E8 DA AF",97:"E8 00 AF 9E",98:"BF DC 00 00",99:"19 AB 80 07"}


def build():
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    groups, values = {}, {}
    for key, group in profile["groups"].items():
        out = {k:v for k,v in group.items() if k != "fields"}
        groups[key] = out
        out["sample"] = SAMPLES[int(key)]
        out["fields"] = []
        for field in group["fields"]:
            rule = profile["types"][field["type"]]
            row = []
            for b in range(256):
                val = convert(rule,field["parameter"],b,field["nodes"])
                row.append(val if isinstance(val,str) else rule["format"] % val)
            code = field["type"] + f'-{field["parameter"]}'
            if code in values:
                assert values[code] == row
            values[code] = row
            out["fields"].append({"name":field["name"],"type":field["type"],"a":field["parameter"],
                                  "unit":rule["unit"],"table":code,"addr":field["descriptor"]})
    payload = json.dumps({"groups":groups,"values":values},ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    page = PAGE.read_text(encoding="utf-8")
    pattern = r'(<script type="application/json" id="model">).*?(</script>)'
    page, n = re.subn(pattern,lambda m:m[1]+payload+m[2],page,flags=re.S)
    assert n == 1
    PAGE.write_text(page,encoding="utf-8",newline="\n")
    print(len(groups),"groups,",len(values),"distinct conversions")


if __name__ == "__main__":
    build()
