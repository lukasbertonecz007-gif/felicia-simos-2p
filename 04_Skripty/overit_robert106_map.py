"""Use the two pressure inputs of 11EAC independently. No I/O to an ECU."""
import sys
from itertools import product

from overit_adaptace_7016 import OUT, LABELS, sources, export, hashof
from virtual_4326 import C167


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    own, variants = sources()
    images = dict(zip(("own_4326", *LABELS), (own, *variants)))
    code = bytes.fromhex("e6fc9a09 f2fd02e0 da01b4c2 8a1707b0 e6fca107 c2fd58e2 da0154c3 0d06 "
                         "e6fca107 c2fd1be0 da0154c3 e6fcac1e da012cc4 f6f4eee0")
    assert all(r[0x41A6:0x41DC] == code for r in images.values())
    assert all(r[0x1C264:0x1C564] == own[0x1C264:0x1C564] for r in images.values())
    out = [["obraz","ot_min","FD2E.11","E258_kPa","E01B_kPa","zvolený_zdroj","E0EE"]]
    samples = {}
    for label, rom in images.items():
        for rpm in (1400,2600,4000):
            high = {}
            for flag, direct, held in product((0,1),(80,128,160,184),(80,128,160,184)):
                c = C167(rom)
                c.put(0xE002,rpm)
                c.put(0xFD2E,flag<<11)
                c.memory.update({0xE258:direct,0xE01B:held})
                c.block(0x41A6,0x41DC)
                assert (0x41BA in c.trace)==(flag==0) and (0x41C8 in c.trace)==(flag==1)
                assert c.calls[-1]["table"]=="11EAC"
                y = c.get(0xE0EE)
                assert y==c.calls[-1]["value"]
                key = held if flag else direct
                assert y==high.setdefault(key,y)
                out.append([label,rpm,flag,direct//2,held//2,"E01B" if flag else "E258",y])
            assert len(set(high.values()))==4
            samples[label,rpm]=[high[k] for k in (80,128,160,184)]
    for rpm in (1400,2600,4000):
        assert samples["own_4326",rpm]==samples["4326_7014",rpm]==samples["4329_7016",rpm]
    assert samples["4329_7016",2600]==[783,1286,1609,1863]
    check="--check" in sys.argv
    export(OUT/"robert106_tlak.csv",out,check)
    export(OUT/"robert106_tlak.json",dict(cases=len(out)-1,pc="041A6..041DB",
          sha256={k:hashof(b) for k,b in images.items()},kPa=[40,64,80,92],
          E0EE={str(k):v for k,v in samples.items()}),check)
    assert sources()==(own,variants)
    print(len(out)-1,"pressure selections OK")


if __name__=="__main__":
    main()
