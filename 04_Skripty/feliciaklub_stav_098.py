"""Verify the display example against local ROMs. No connection to a vehicle."""
import json
from itertools import product
from sys import argv

from overit_adaptace_7016 import OUT, LABELS, inv, sources, export, hashof
from simos_4091_decode import convert


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    own, variants = sources()
    images = dict(zip(("own_4326", *LABELS), (own, *variants)))
    anchors = {
        0x18499: "0f0002850500850500880f00880300",
        0x19860: "47f662002d65",
        0x19930: "f2f4acf766f4ff037c24f7f87ae6f2f4a4f766f4ff037c24f7f87be6da01bea7f7f87ce6",
        0x19954: "f78e7de68a010380e11a75fa7de68a0d0240ea00009ee12875f87de6ea00009e",
        0x1A7BE: "e00c8a1a0300f04c7981f0c49a0003c0f04c7982f0c4f2f444e03d03f04c7984f0c49a0d0440f04c77f80800f0c4f04cdb00",
        0x19BD6: "da01bea7f7f87be6",  # 009.2
        0x199A0: "da01bea7f7f87ae6",  # 021.1
        0x19C44: "da0196a7f7f87de6",  # 007.4
        0x1A7A8: "9a090220e04c",
        0x19CD6: "f2f444e056f400807c84f7f87de6",
    }
    profile = json.loads((inv.OUTPUT.parent/"RE_2026-12-16/profil_4091cz.json").read_text(encoding="utf-8"))
    fields = profile["groups"]["098"]["fields"]
    assert [(f["type"], f["parameter"]) for f in fields] == [("85",5),("85",5),("88",15),("88",3)]
    report = {}
    for name,r in images.items():
        for pc,raw in anchors.items():
            assert r[pc:pc+len(raw)//2].hex() == raw, (name,hex(pc))
        report[name] = dict(sha256=hashof(r), HW=r[0x18000:0x18007].decode(),
                            SW=r[0x1007F:0x10083].decode(), ECU=r[0x18014:0x1801E].decode())
    assert report["4329_7016"]["SW"] == "7016" and report["50.TUN"]["SW"] == "7014"
    def field(i,b):
        desc = fields[i]
        rule = profile["types"][desc["type"]]
        v = convert(rule,desc["parameter"],b,desc["nodes"])
        return v if isinstance(v,str) else rule["format"] % v
    voltage = [field(0,x) for x in range(256)]
    assert voltage == [field(1,x) for x in range(256)]
    assert "4.29" not in voltage and voltage[219:221] == ["4.28","4.30"] and voltage[204]=="3.98"
    # Raw branch truth table, not a reachability claim about all combinations.
    flags = ["FD34.0","FD00.12","E044_nonzero","FD1A.4","FD02.8"]
    matches = []
    for A,B,C,D,E in product(range(2),repeat=5):
        third = (1-A) | B<<1 | (1-C)<<2 | D<<3
        fourth = (1-E) | D<<1
        if (field(2,third),field(3,fourth)) == ("0100","00"):
            matches.append(dict(zip(flags,(A,B,C,D,E))))
    assert matches == [dict(zip(flags,(1,0,0,0,1)))]
    result = dict(images=report, anchors={f"{k:05X}":v for k,v in anchors.items()},
                  status_0100_00=matches, raw_volts_4091cz={f"{i:02X}":voltage[i] for i in [204,219,220]},
                  raw_codes_for_4_29=[i for i,v in enumerate(voltage) if v=="4.29"])
    export(OUT/"feliciaklub_098.json",result,"--check" in argv)
    print("OK",result["raw_volts_4091cz"],matches)


if __name__ == "__main__":
    main()
