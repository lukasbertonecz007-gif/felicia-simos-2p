"""Reproduce the 111BA trace, relative phase tests and controlled scenario results."""
import csv
import json
import random
from hashlib import sha256

from virtual_4326 import C167,Lab,OUT,OWN,REF,SLICES,inputs,word,s16
from verify_lookup_coverage_2026_12_15 import runs
from verify_spark_command_chain_2026_12_04 import phase_times,weighted_temperature_byte,track_command
from verify_transient_e102_2026_12_04 import interpolate,expected
from verify_full_load_exit_fuel_2026_12_04 import normal_fuel


TABLES="111BA 10FB6 11EAC 10C50 10CE0 1104A 114D4 11448 112BA 11052 11A88 11A40 11A64 1151A 1148E 10E64 10E70 113BA 121D8 11142 11152 11162 11172 11182 11192 111A2 111AA 111B2".split()
SCENARIOS={
    "volnobeh":dict(rpm=800,map_raw=80,angle=10,mode=2,interval=9375,short_interval=2400),
    "volnobeh_AC":dict(rpm=800,map_raw=80,angle=10,mode=2,interval=9375,short_interval=2400,ac=True),
    "jizda":dict(rpm=2400,map_raw=108,angle=36,interval=3125,short_interval=800),
    "plna_zatez":dict(rpm=4000,map_raw=184,angle=160),
    "korekce_slotu":dict(rpm=4000,map_raw=184,angle=160,knock=124),
    "chladny":dict(rpm=1800,map_raw=148,angle=46,coolant=84,intake=64,interval=4167,short_interval=1067),
}


def tables(inv,rom):
    maps={}
    for r in inv["inventory"]:
        a=r["offset"]
        if a not in TABLES:
            continue
        sz=2 if r["encoding"]=="u16le" else 1
        values=[int.from_bytes(rom[i:i+sz],"little") for i in
                range(int(a,16),int(r["byte_span_exclusive"],16),sz)]
        maps[a]=dict(nodes=[x["reference_nodes"] for x in r["axis_readback"]],values=values,
                     axes=r["axes"],width=sz,calls=r["calls"],discrete=r["lookup_mode"]=="discrete")
    assert set(maps)==set(TABLES)
    return maps


def grid(m,x,y=None):
    nx=m["nodes"][0]
    v=m["values"]
    if y is None:
        return interpolate(x,nx,v)
    ny=m["nodes"][1]
    k=len(ny)
    return interpolate(x,nx,[interpolate(y,ny,v[i:i+k]) for i in range(0,len(v),k)])


def spark(rom,m):
    def samples(nodes,limit):
        return sorted({0,limit}|{a+d for a in nodes for d in (-1,0,1) if 0<=a+d<=limit})
    xs,ys=m["nodes"]
    c=C167(rom)
    used=set()
    knots=cases=0
    for rpm in samples(xs,8160):
        for pressure in samples(ys,255):
            c.put(0xE002,rpm)
            c.put(0xE258,pressure)
            c.put(0xFD16,3)
            c.block(0x41EC,0x42EE)
            assert c.calls[-1]["table"]=="111BA"
            v=c.memory[0xE2C4]
            assert v==grid(m,rpm,pressure)
            used.update(c.calls[-1]["bytes"])
            if rpm in xs and pressure in ys:
                i,j=xs.index(rpm),ys.index(pressure)
                assert v==rom[0x111BA+16*i+j]
                knots+=1
            cases+=1
    assert knots==256 and used=={f"{p:05X}" for p in range(0x111BA,0x112BA)}
    return cases,knots


def phases(rom):
    c=C167(rom)
    count=0
    for interval in [1,5,511,512,1912,1875,7500,9375,65535]:
        for short in (False,True):
            for a in range(256):
                result=c.compare(a,interval,short)
                assert result==phase_times(a,interval,coefficient=502 if short else 128)
                count+=1
    # Identifiability check. A global angular offset cancels out of all measured time differences.
    # 15000 ticks per revolution is an artificial constant-speed clock.
    t=c.compare(180,7500)
    assert t==1113 and c.compare(181,7500)==1099
    example=[{"assumed_reference_before_TDC":v,"computed_edge_before_TDC":round(v-t*360/15000,3)}
             for v in [35,45]]
    return count,example


def conditional_paths(images):
    results={}
    for label,rom in images.items():
        c=C167(rom)
        c.put(0xFD34,1)
        c.put(0xFD12,0)
        held=set()
        # Enter the timer function after its scheduling conditions, with throttle closed.
        for rpm8 in range(256):
            c.put(0xE24E,rpm8)
            c.put(0xFD30,0)
            c.put(0xF6E8,0)
            c.block(0x9712,0x9748)
            ticks=c.get(0xF6E8)
            assert c.calls[-1]["table"]=="10D31" and ticks==4*c.calls[-1]["value"]
            n=len(c.calls)
            c.block(0x9712,0x9748)
            assert c.get(0xF6E8)==ticks and len(c.calls)==n
            c.put(0xF6E8,0)
            c.put(0xFD30,1)
            c.block(0x9712,0x9748)
            assert c.get(0xF6E8)==0 and len(c.calls)==n
            held.add(ticks)
        # Try every signed byte with the low-speed test and closed throttle both satisfied.
        for x in range(256):
            c.put(0xE24E,x<<8)
            c.put(0xFD1A,4)
            c.block(0x151BC,0x151DA)
            assert not c.get(0xFD1A)&4 and 0x151D4 not in c.trace
        # No 48D0/49D2 or 893A when the above path has cleared the bit.
        c.put(0xFD16,0x800)
        for a,b in [(0x48C8,0x48FA),(0x49CA,0x49E8),(0x8932,0x8952)]:
            c.block(a,b)
        assert not {0x48D0,0x49D2,0x893A}.intersection(c.trace)
        c.put(0xFD32,0x100)
        c.put(0xE253,171)
        for x in range(256):
            c.memory[0xE01D]=x
            c.block(0x7622,0x7662)
        assert 0x763E not in c.trace
        c.put(0xFD42,0)
        c.block(0x86C2,0x86C6)
        assert 0x8718 not in c.trace
        # FD18.15=0 as in the cold loader. Select each normal input byte.
        c.put(0xFD18,0)
        c.calls.clear()
        for temp in range(256):
            c.memory[0xE253]=temp
            c.memory[0xE254]=temp
            c.block(0x15660,0x15684)
            c.block(0x156FC,0x157D2)
            c.block(0x1597A,0x15992)
            assert c.memory[0xE2CD]==63
            assert c.memory[0xE2CE]==[0,70,160,211][sum(temp>=k for k in (104,132,172))]
        fetched=sorted({x["table"] for x in c.calls})
        assert fetched==["10D29","10D71","10D75","10E70","1148E","1151A"]
        results[label]={"timer_minmax_ticks":[min(held),max(held)],"temperature_calls":fetched,
                        "151D4_visits":c.trace.count(0x151D4),"763E_visits":c.trace.count(0x763E)}
    return results


def verify_sample(r,rom,maps):
    rpm,p,w,i=r["rpm"],r["map_raw"],r["coolant"],r["intake"]
    a=grid(maps["10FB6"],rpm,w) if r["mode"]==2 else grid(maps["111BA"],rpm,p)
    assert a==r["E2C4"] and grid(maps["11EAC"],rpm,p)==r["base"]
    state=grid(maps["11A88"],w,i)
    v=grid(maps["11A40" if state<128 else "11A64"],p,rpm>>5)
    assert weighted_temperature_byte(v,state)==r["E2CC"]
    req=min(255,max(0,a+(r["E2CC"]-128 if r["mode"]==3 else 0)))
    assert track_command(a,req<<8)>>8==r["E2C5"]
    assert r["q"]==min(64,(r["E2C5"]+17)//4)
    press=grid(maps["11448"],184,p)*grid(maps["112BA"],rpm>>5)//256
    pulse=normal_fuel(r["base"],r["E291"],32768,32768,32768,0,4096,0,press,
                      r["ramp"],None,r["E100"],0,128,144,288)
    assert pulse["F742_before_E124"]==r["pulse"]
    assert pulse["G"]==r["E0EC"] and pulse["E0E6"]==r["E0E6"]
    idle=grid(maps["1148E" if r["ac"] else "1151A"],w)+grid(maps["10E64"],rpm)
    assert r["idle_component"]==min(65535,idle<<8)
    assert phase_times(r["slot"],r["D"])==r["offset_D"]
    assert phase_times(r["slot"],r["P"],coefficient=502)==r["offset_P"]


def main():
    if not __debug__: raise RuntimeError("Run without -O")
    images,inv=inputs()
    rom=images[OWN]
    maps=tables(inv,rom)
    for lo,hi in ((0x41EC,0x41FC),(0x4244,0x42EE),(0x111BA,0x112BA),
                  (0x10AF6,0x10B18),(0x1081D,0x1082E),(0x2CC0,0x2D1A),(0x2D50,0x2DAA)):
        assert all(v[lo:hi]==rom[lo:hi] for v in images.values())
    cases,knots=spark(rom,maps["111BA"])
    time_cases,hypotheses=phases(rom)
    examples={}
    def sequence(lab,plans):
        results=[]
        for args in plans:
            r=lab.step(**args)
            verify_sample(r,rom,maps)
            results.append(r)
        return results
    for name,args in SCENARIOS.items():
        examples[name]=sequence(Lab(images),[dict(args,tick=j==0) for j in range(8)])
    wot=examples["plna_zatez"]
    assert [r["ramp"] for r in wot[:5]]==[82,164,246,328,368]
    assert (wot[-1]["base"],wot[-1]["E291"],wot[-1]["E0E6"],wot[-1]["pulse"])==(1898,117,1889,2033)
    assert examples["volnobeh"][-1]["idle_component"]!=examples["volnobeh_AC"][-1]["idle_component"]
    assert examples["korekce_slotu"][-1]["slot"]+4==wot[-1]["slot"]
    assert examples["korekce_slotu"][-1]["q"]==wot[-1]["q"]
    load=sequence(Lab(images),[dict(angle=ang,tick=k==3) for k,ang in enumerate([20,148,149,149,149,149,149,149,148,148,148,148,148])])
    assert [r["active"] for r in load]==[False]*3+[True]*5+[False]*5
    assert load[2]["pending"]==1 and load[-1]["ramp"]==0
    examples["prechod"]=load
    rng=random.Random(4326)
    lab=Lab(images)
    for n in range(350):
        args=dict(rpm=rng.randint(448,5900),map_raw=rng.randint(28,208),angle=rng.randint(0,170),
                  coolant=rng.randint(24,205),intake=rng.randint(40,175),mode=rng.choice([2,3]),
                  knock=rng.randint(90,128),ac=bool(n%2),tick=n%4==0)
        state={0xE002:args["rpm"],0xE24E:args["rpm"]>>5,0xE253:args["coolant"],
               0xFD00:64 if lab.last else 0,0xFD34:int(args["mode"]==2),0xFD28:0,0xFD48:0,
               0xE06C:args["angle"]<<8,0xE102:0,0xE106:0,0xE100:0}
        state.update(lab.last or {})
        target,_=expected(rom,state,args["angle"]<<8)
        row=sequence(lab,[args])[0]
        assert row["E100"]==s16(target[0xE100])
        assert row["slot"]==min(255,max(0,row["E2C5"]+args["knock"]-128))
    missing=runs({p for a,b in SLICES for p in range(a,b) if rom[p]!=images[REF][p]})
    proof={"sha256":inv["sha256"],"conditions":conditional_paths(images),"111BA_direct_cases":cases,"exact_knots":knots,
           "timer_cases":time_cases,"random_cases":350,"synthetic_reference_example":hypotheses,
           "code_ranges":[[f"{a:05X}",f"{b:05X}",sha256(images[REF][a:b]).hexdigest()] for a,b in SLICES],
           "reference_only_end_exclusive":[[f"{a:05X}",f"{b:05X}"] for a,b in missing],
           "TDC_verified":False,"verified":inv["counts"]}
    OUT.mkdir(exist_ok=True,parents=True)
    for name,data in [("overeni",proof),("prubehy",examples),("tabulky",maps)]:
        (OUT/f"{name}.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    with (OUT/"scenare.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        keys=[k for k,v in wot[-1].items() if not isinstance(v,list)]
        writer=csv.writer(stream,delimiter=";",lineterminator="\n")
        writer.writerow(["scenario","step"]+keys)
        for name,seq in examples.items():
            for i,r in enumerate(seq,1):
                writer.writerow([name,i]+[r[k] for k in keys])
            print(name,*(seq[-1][k] for k in ("base","pulse","E2C4","E2C5","slot","q","offset_D","idle_component")))
    print(cases,knots,time_cases,proof["reference_only_end_exclusive"])


if __name__=="__main__":
    main()
