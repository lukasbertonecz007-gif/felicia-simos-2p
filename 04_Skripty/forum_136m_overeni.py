"""Reproduce the two conditional branch tests and one diagnostic counterexample."""
from itertools import product
import json
import sys

from overit_adaptace_7016 import OUT, LABELS, inv, sources, export, hashof
from virtual_4326 import C167, s16
from simos_4091_decode import convert


def slices(r,n,t):
    # Independent calls. These do not describe the same register at the
    # same time and must not be added, even though both code paths use R6.
    idle=C167(r)
    idle.put(0xE002,n)
    idle.memory[0xE253]=t
    idle.put(0xFD18,0)
    idle.block(0x156FC,0x157D2)
    idle.block(0x8F1E,0x8F9C)
    assert idle.calls[-1]["table"]=="10E64" and idle.calls[0]["table"]=="1151A"
    assert idle.r[6]==idle.get(0xE0A2)+idle.get(0xE08C)
    assert idle.r[6]%256==0
    phase=[]
    for mode,flags,expected in [(0,0,"11570"),(4,0,"1156C"),(4,1<<12,"11568")]:
        c=C167(r)
        c.put(0xE002,n)
        c.memory[0xE253]=t
        c.put(0xFD42,mode)
        c.put(0xFD18,flags)
        c.r[6]=168
        c.block(0x86B6,0x8724)
        assert c.calls[-1]["table"]==expected
        v=c.get(0xE1DE)
        assert s16(c.r[6])-168==v-128
        phase.append(v-128)
    assert phase[1:]==[-114,-114]
    return [idle.get(0xE0A2)>>8,idle.get(0xE08C)>>8,idle.r[6]>>8,*phase]


def diagnostics(r,profile):
    c=C167(r)
    c.memory.update({0xE24E:70,0xE258:184,0xE2C5:170})
    for offset,raw in enumerate([128,128,120,128]):
        c.memory[0xE2E9+offset]=raw
    c.block(0x16CE8,0x16D08)
    outputs={}
    for g,start,end in [("015",0x19AC0,0x19AE0),("016",0x19A9C,0x19ABC),("018",0x19A2C,0x19A44)]:
        c.block(start,end)
        for i in ([3] if g=="018" else [3,4]):
            raw=c.memory[0xE679+i]
            f=profile["groups"][g]["fields"][i-1]
            assert f["type"]=="97" and f["parameter"]==38
            rule=profile["types"][f["type"]]
            outputs[g+"."+str(i)]=[raw,round(convert(rule,38,raw,[]),2)]
    assert outputs["015.3"]==outputs["018.3"]==[128,0.0]
    assert outputs["016.4"]==[120,-3.04]
    return outputs


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    check="--check" in sys.argv
    own,roms=sources()
    images=dict(zip(("own_4326",*LABELS),(own,*roms)))
    profile=json.loads((inv.OUTPUT.parent/"RE_2026-12-16/profil_4091cz.json").read_text(encoding="utf-8"))
    lines=[["obraz","ot_min","E253","C","10E64","1151A","dílčí_součet_děleno_256",
            "11570_delta_R6","1156C_delta_R6","11568_delta_R6"]]
    spans=[(0x86B6,0x8724),(0x156FC,0x157D2),(0x8F1E,0x8F9C),(0x16CE8,0x16D08),
           (0x19AC0,0x19AE0),(0x19A9C,0x19ABC),(0x19A2C,0x19A44)]
    for r in images.values():
        assert all(r[a:b]==own[a:b] for a,b in spans)
    for n,t in product([800,1152,1400,1696,2000,2600,2800,4000],[51,77,104,144,196]):
        vals={name:slices(r,n,t) for name,r in images.items()}
        assert vals["own_4326"]==vals["4326_7014"]==vals["50.TUN"]==vals["V3"]
        if n==1400 and t==196:
            assert vals["4326_7014"]==[54,0,54,-43,-114,-114]
            assert vals["4329_7016"]==[50,0,50,-55,-114,-114]
        for k,v in vals.items():
            lines.append([k,n,t,t*0.75-48,*v])
    export(OUT/"forum_pokles_otacek.csv",lines,check)
    export(OUT/"forum_korekce.json",dict(sha256={k:hashof(v) for k,v in images.items()},
           simulated_E2E9_to_E2EC=[128,128,120,128],
           simulated_raw_CF={k:diagnostics(r,profile) for k,r in images.items()}),check)
    print(len(lines)-1,"conditional cases and five diagnostic examples OK")


if __name__=="__main__":
    main()
