"""Check which local maps fit the historical 16x16 / ~5900 rpm description."""
import json
import sys

from overit_adaptace_7016 import OUT, LABELS, inv, sources, export, hashof
from virtual_4326 import Helper
from verify_transient_e102_2026_12_04 import interpolate


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    own, variants = sources()
    images = dict(zip(("own_4326", *LABELS), (own, *variants)))
    rows = json.loads((inv.OUTPUT/"inventar_kalibraci.json").read_text(encoding="utf-8"))["inventory"]
    selected = {r["offset"]: r for r in rows if r["dimensions"]=="16×16"}
    assert set(selected)=={"111BA","11EAC","121D8"}
    summary = {"images":{k:hashof(r) for k,r in images.items()},"tables":{}}
    out = [["tabulka","obraz","druhá_osa_raw","v_5856","v_5900","v_6000","v_6200"]]
    for tag, row in selected.items():
        p = int(tag,16)
        size = {"u8":1,"u16le":2}[row["encoding"]]
        fn = 0x1C3DE if size==1 else 0x1C42C
        x,y = row["axis_readback"]
        nodes = y["reference_nodes"]
        assert x["format"]=="u16le" and y["format"]=="u8"
        assert len(nodes)==len(x["reference_nodes"])==16 and x["reference_nodes"][-1]==5856
        start=p+15*16*size
        stop=p+256*size
        assert int(row["byte_span_exclusive"],16)==stop
        call=int(row["calls"],16)
        summary["tables"][tag]=dict(rpm_axis=x["offset"],y_axis=y["offset"],
            rpm=x["reference_nodes"],second=nodes,call=row["calls"],format=row["encoding"],
            last_row=[f"{start:05X}",f"{stop-1:05X}"])
        for label,rom in images.items():
            assert rom[call-4:call+4] == bytes.fromhex("e6fc")+(p-65536).to_bytes(2,"little")+bytes.fromhex("da01")+(fn-65536).to_bytes(2,"little")
            for axis in (x,y):
                a=int(axis["offset"],16)
                raw=bytes.fromhex(axis["raw_by_image"]["OK4326"])
                assert rom[a:a+len(raw)]==raw
            last=[int.from_bytes(rom[j:j+size],"little") for j in range(start,stop,size)]
            for value in range(256):
                tests=[]
                for n in (5856,5900,6000,6200):
                    h=Helper(rom)
                    h.run(0x1C2B4,int(x["offset"],16)-65536,n)
                    h.run(0x1C354,int(y["offset"],16)-65536,value)
                    h.reads.clear()
                    result=h.run(fn,p-65536)
                    assert h.reads and all(start<=addr<stop for addr in h.reads)
                    assert result==interpolate(value,nodes,last)
                    tests.append(result)
                assert len(set(tests))==1
                out.append([tag,label,value,*tests])
    summary["lookups"]=(len(out)-1)*4
    summary["same_inputs_including_own_and_ref"]=len(out)-1
    check="--check" in sys.argv
    export(OUT/"darklord_16x16.json",summary,check)
    export(OUT/"darklord_16x16.csv",out,check)
    print(summary["lookups"],"lookups OK")


if __name__=="__main__":
    main()
