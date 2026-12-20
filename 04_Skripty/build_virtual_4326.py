"""Embed previously verified calibration data and traces in a standalone local viewer."""
import json
import re
from pathlib import Path
from virtual_4326 import OUT

PAGE=Path(__file__).resolve().parents[1]/"docs"/"virtualni-ecu.html"


def build():
    def load(name):
        return json.loads((OUT/(name+".json")).read_text(encoding="utf-8"))
    sequences=load("prubehy")
    for seq in sequences.values():
        for r in seq:
            r.pop("trace")
            r.pop("tx_trace_set")
            r.pop("reference_pcs")
            r["lookups"]=[t["table"] for t in r["lookups"]]
    profile=dict(maps=load("tabulky"),scenarios=sequences)
    body=json.dumps(profile,separators=(",",":"),ensure_ascii=False).replace("<",r"\u003c")
    page,n=re.subn(r'(<script type="application/json" id="data">).*?(</script>)',
                   lambda m:m[1]+body+m[2],PAGE.read_text(encoding="utf-8"),flags=re.S)
    assert n==1
    PAGE.write_text(page,encoding="utf-8",newline="\n")
    print(len(sequences),sum(map(len,sequences.values())),len(profile["maps"]))


if __name__=="__main__":
    build()
