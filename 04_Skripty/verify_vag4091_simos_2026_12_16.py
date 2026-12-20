"""Verify the stored F4 path in local data. Reads files as bytes, no program or ECU execution."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

import pefile

from simos_4091_decode import ROOT, PROFILE, command_range, convert, decode, parse_payload
from verify_lookup_coverage_2026_12_15 import OWN, inputs
from verify_forum_4326_2026_12_15 import angle, expect, headers, target

OUT = PROFILE.parent
CZ = "c5911de9156f75ed5091807987d9257fd362dc0e083a57c1138861f0b9101eff"
US = "dab711075e889ffd3576ed27ba7734d77eb6dfc144fe5d7a75a1f4c0a87a3ba7"
PDF = "70cae5bf68e51c2562995861311d7e7ddae35437515c453ed502388a6464c7ca"
GROUP_NAMES = {
    1:"Podmínky seřízení|Otáčky|Voda|Lambda sonda|Podmínky",
    2:"Provozní stav|Otáčky|E258|Rychlost E251|Provozní stav",
    3:"Poloha klapky|Otáčky|E258|Klapka|Střída pohonu",
    4:"Doba vstřiku|Otáčky|E258|Vstřik|Pole 4",
    5:"Teploty a napětí|Otáčky|Napětí E252|Voda E253|Sání E254",
    6:"Korekce výšky|Otáčky|E258|Klapka|Koeficient E25A",
    7:"Stav motoru|Klapka|Adaptace E0AC|Adaptace E0AE|Provozní stav",
    8:"Stabilizace volnoběhu|Otáčky|Cílové otáčky|Regulátor|Pole 4",
    9:"Regulace volnoběhu|Regulátor|Stav klapky|Voda|Otáčky",
    10:"Lambda a odvětrání|Regulace lambda|Lambda sonda|Střída ventilu|Korekce",
    11:"Adaptace směsi|Vstřik|Volnoběh|Částečná zátěž|Stav ventilu",
    12:"Regulace lambda|Otáčky|E258|Regulace lambda|Lambda sonda",
    13:"Rychlost a spotřeba|Otáčky|E258|Rychlost E251|Spotřeba E28C",
    14:"Korekce po slotech|F6A2|F6A5|F6A3|F6A4",
    15:"Korekce klepání A|Otáčky|E258|F6A2 · dvojice 1/4|F6A5 · dvojice 2/3",
    16:"Korekce klepání B|Otáčky|E258|F6A3 · dvojice 2/3|F6A4 · dvojice 1/4",
    17:"Signál snímače klepání|F676 · dvojice 1/4|F67C · dvojice 2/3|F678 · dvojice 1/4|F67A · dvojice 2/3",
    18:"Časování zážehu|Otáčky|E258|Korekce F6A2|Časování 018.4",
    19:"Stavové bity klapky|Otáčky|Volba FD18.6|Klimatizace FD18.4|Kompresor FD18.5",
    20:"Stav regulace lambda|Otáčky|E258|Voda|Stav regulace",
    21:"Nastavovač klapky|Stav klapky|Minimum|Nouzová poloha|Maximum",
    97:"Potenciometry klapky|E056|E054|E05A|E058",
    98:"Stav nastavení klapky|Klapka|Nastavovač|Stav klapky|Stav nastavení",
    99:"Lambda a teplota|Otáčky|Voda|Regulace lambda|Stav regulace",
}


def digest(b):
    return sha256(b).hexdigest()


def static_file(path, expected):
    b = path.read_bytes()
    if digest(b) != expected:
        raise ValueError(f"{path.name}: jiná verze souboru, vyžaduje novou kontrolu")
    return b


def check_pe(b):
    pe = pefile.PE(data=b)
    assert pe.FILE_HEADER.Machine == 0x14C
    meta = next(t.entries for group in pe.FileInfo for e in group for t in getattr(e,"StringTable",[]))
    assert meta[b"FileVersion"] == b"409.1" and meta[b"ProductName"] == b"VAG-COM"
    return pe


def pe_evidence(cz, us):
    pe = check_pe(cz)
    check_pe(us)
    base = pe.OPTIONAL_HEADER.ImageBase
    assert base == 0x400000
    def file_offset(addr):
        return pe.get_offset_from_rva(addr-base)
    def view(addr, n):
        p = file_offset(addr)
        return cz[p:p+n]
    def cstring(addr):
        return view(addr,32).split(b"\0",1)[0].decode("cp1250").strip()
    def u32(addr):
        return int.from_bytes(view(addr,4),"little")
    def call(pc):
        assert view(pc,1)==b"\xe8",hex(pc)
        return pc+5+int.from_bytes(view(pc+1,4),"little",signed=True)

    # Anchors for the ordinary measuring-block branch only. No binary is loaded as code.
    anchors = {
        0x40EFB2:"80 F9 F4 74 52", 0x40EFC0:"80 F9 02 74 38",
        0x412A80:"BA838D5200 05A8975D00 0FB63A 42 8978F8 0FB63A 42 8978FC 0FB63A 8938",
        0x412AB3:"050C010000 837DFC04 7D04 3BD6 72C8", 0x412ACC:"C78481DC23000001000000",
        0x412B1F:"C605828D5200E7 B9838D5200",
        0x412B3E:"8A58FC 8819 8A18 41 050C010000 8819 8A9C3503FFFFFF 41 8819 41 46 3BF2 7CE1",
        0x40F757:"803D808D52000F", 0x40F772:"6A03 FFB6AC230000 688C8D5200",
        0x416BDD:"833D5C85480000", 0x416BF6:"837D0C01", 0x416C4A:"837D0C02",
        0x416C9E:"8B7508 8A06", 0x416CC0:"0FB6C8 8D0449 C1E004 8B9014724700",
        0x416CE3:"398810724700 8DB810724700", 0x416D39:"8B8018724700 85C0 740A",
        0x4458D7:"8B442404 85C0 7D02 F7D8 C3", 0x416D53:"48 59 83F80F",
        0x416D5E:"FF2485BE6E4100", 0x416D78:"0FB64602 57 50 0FB64601 50",
        0x41700C:"DB442408 56 8B742410 51 51 DC4618 DA4C2410 DC4E10 DD1C24 FF7628",
        0x41704B:"558BEC 8B450C 56 C1E008 0B4508 8B7510 51 51 89450C DB450C DC4618 DC4E10",
        0x4171D9:"DB442408 56 8B742410 51 51 DC4618 DA4C2410 DC4E10 DC05D0634600",
        0x417228:"6A08 B380", 0x417232:"845C2410 7414 845C2414",
        0x4173F9:"8BB1A8975D00 4E F7FE 0FB6BC08AD975D00",
        0x41741E:"0FAFFA 8BC7 99 F7FE 894510", 0x41742C:"DB4510 DA4518 2D8B000000 740D 48 7405 83E807 7508 DA650C",
        0x41865B:"DB4508 894508 51 DB4508 DEC9 DC0D20644600",
    }
    for pc,expected in anchors.items():
        expect(cz,file_offset(pc),expected)
    assert [call(p) for p in (0x40F002,0x40F015,0x40F022,0x40F77F,0x416D4E)] == [
        0x412A5F,0x412AEA,0x40F361,0x416BD7,0x4458D7]
    for mode,branch,op,fn in [(2,0x416D78,0x416D83,0x41700C), (3,0x416D8D,0x416D98,0x41704B),
                              (9,0x416DF3,0x416DFE,0x4171D9), (11,0x416E05,0x416E0E,0x41721E),
                              (15,0x416E40,0x416E52,0x4173DE)]:
        assert u32(0x416EBE+4*(mode-1)) == branch and call(op)==fn
    assert [cstring(k) for k in (0x476634,0x476630,0x47634C)]==["1","0",""]
    assert struct.unpack("<d",view(0x466420,8))[0]==0.025
    assert struct.unpack("<d",view(0x4663D0,8))[0]==1
    types = {}
    for t in (0x80,0x81,0x84,0x85,0x86,0x87,0x88,0x89,0x8A,0x8C,0x8F,0x90,0x92,0x93,0x96,0x97,0x98):
        a = 0x477210+48*t
        code,mode,func,_,gain,bias,unit,label,pattern,_=struct.unpack("<IIIIddIIII",view(a,48))
        assert code==t and mode in (2,3,9,11,15,99)
        assert func==(0x418644 if t==0x98 else 0)
        types[f"{t:02X}"]={"type":f"{t:02X}", "va":f"{a:08X}", "file_offset":f"{file_offset(a):06X}",
                           "mode":mode,"gain":gain,"bias":bias,"unit":cstring(unit),
                           "format":cstring(pattern),"label_id":label}
    for t,fmt,unit in [("8F","%1.1f","°"),("97","%1.2f","CF")]:
        r=types[t]
        assert (r["mode"],r["gain"],r["bias"],r["format"],r["unit"])==(2,.01,-128,fmt,unit)
    assert types["98"]["gain"]==0.025
    assert types["80"]["gain"]==1 and types["86"]["gain"]==1
    assert types["8A"]["gain"]==0.001 and types["8C"]["mode"]==15 and types["88"]["mode"]==11
    # Search for plain matches only. Absence does not imply a different runtime formula.
    ranges = [(0x40EFA3,0x40F027),(0x40F757,0x40F7A5),(0x412A5F,0x412AEA),
              (0x412AEA,0x412B70),(0x416BD7,0x416EFE),(0x41700C,0x41704B),
              (0x41704B,0x417094),(0x4171D9,0x41721E),(0x41721E,0x41727D),
              (0x4173DE,0x41747A),(0x418644,0x4186A7),(0x478CE0,0x478D10),(0x478E60,0x478E90)]
    checks = {f"{a:08X}-{b:08X}":{"sha256":digest(view(a,b-a)), "match_in_us":view(a,b-a) in us}
              for a,b in ranges}
    assert not any(c["match_in_us"] for c in checks.values())
    return types,checks


def groups_from_rom(rom):
    headers(rom)
    groups={}
    expect(rom,0x197A4,"F4800400 4981 3D09")
    for group,caption in GROUP_NAMES.items():
        hp = target(rom,0x19554,0x19600,group,8)
        dp = target(rom,0x1985A,0x1990C,group,6)
        if group in (1,98):
            assert hp==0x197A4
            hp=0x197AC if group==1 else 0x197BE
        expect(rom,hp,"E6FC")
        base=0x10000+int.from_bytes(rom[hp+2:hp+4],"little")
        size=rom[base]
        expect(rom,base+1,"00 02")
        expect(rom,hp+4,"E6FD77E6")
        expect(rom,hp+8,"E0FE DA01F2A6" if size==15 else f"E6FE{size:02X}00 DA01F2A6")
        name,*labels=caption.split("|")
        fields=[]
        p=base+3
        for label in labels:
            typ,param,n=rom[p:p+3]
            nodes=list(rom[p+3:p+3+n])
            assert n==(17 if typ in (0x8C,0x93) else 0)
            fields.append({"type":f"{typ:02X}","parameter":param,"nodes":nodes,
                           "name":label,"descriptor":f"{p:05X}"})
            p+=3+n
        assert p==base+size and len(fields)==4
        if fields[1]["type"]=="98":
            expect(rom,dp+8,"F3FA58E2 F7FA7BE6")
            assert fields[1]["parameter"]==217
        groups[f"{group:03d}"]={"name":name,"header":f"{base:05X}","header_code":f"{hp:05X}",
                                 "value_code":f"{dp:05X}","fields":fields}
    return groups


def verify_signals(rom):
    for pc,s in {
        0x19CF8:"F3F651E2 F7F67CE6",0x19B18:"F3F651E2 F7F67CE6",
        0x19B20:"F3F48CE2 F7F47DE6",
        0x19C28:"F2F4ACE0 56F40080 7C84 F7F87BE6 F2F4AEE0 56F40080 7C84 F7F87CE6",
        0x19C74:"F3F84EE2 F7F87AE6 F3FA52E2 F7FA7BE6 F3F653E2 F7F67CE6 F3F454E2 F7F47DE6",
        0x1597A:"E6FC5706 C2FD54E2 DA01BAC4 E6FC290D DA0132C5 F7F8CEE2",
        0x19AE4:"F3F8A2F6 F7F87AE6 F3FAA5F6 F7FA7BE6 F3F6A3F6 F7F67CE6 F3F4A4F6 F7F47DE6",
        0x16CE8:"F3F2E9E2 F7F2A2F6 F3F8EAE2 F7F8A3F6 F3F8EBE2 F7F8A4F6 F3F8ECE2 F7F8A5F6",
        0x19A70:"F2F476F6 7C84 F7F87AE6 F2F47CF6 7C84 F7F87BE6 F2F478F6 7C84 F7F87CE6 F2F47AF6 7C84 F7F87DE6",
        0x199EE:"F3F84EE2 F7F87AE6 9A0C0460 E11A F7FA7BE6 0D02 F78E7BE6 "
                "9A0C0440 E118 F7F87CE6 0D02 F78E7CE6 9A0C0550 E118 F7F87DE6 EA00009E F78E7DE6",
        0x964C:"4A330C04 9A0C03F0 4A310C96 DB00 6E0C",
        0x8F5C:"F2F418FD 66F45000 2D0A 46F44000 2D0A 46F41000 2D0A 46F45000 2D0A",
        0x8F7A:"F2F68CE0 0D08 F2F68EE0 0D05 F2F690E0 0D02 F2F692E0",
        0x156FC:"9A0C47F0",0x1570C:"E6FC1415",0x1572C:"E6FC8814",0x1573C:"E6FCF018",
        0x1574C:"E6FC760E",0x1579A:"E6FC1A15",0x157AA:"E6FC8E14",
    }.items():
        expect(rom,pc,s)
    assert rom[0x18014:0x1801E]==b"047906030N"
    return angle(rom)


def test_model(profile,ec):
    groups=profile["groups"]
    assert len(groups)==24 and sum(len(g["fields"]) for g in groups.values())==96
    assert {f["type"] for g in groups.values() for f in g["fields"]}==set(profile["types"])
    h=groups["018"]["fields"][3]
    assert (h["type"],h["descriptor"],h["parameter"])==("8F","1843A",38)
    assert parse_payload("07 42 F4 19 50 80 21 03")==parse_payload("19 50 80 21")
    for bad in ("07 42 02 19 50 80 21","07 42 F4 19 50 80 21 04","19 50 80"):
        try:
            parse_payload(bad)
        except ValueError:
            continue
        raise AssertionError("Invalid input accepted")
    assert sum(row["fields"][1]["type"]=="98" for row in groups.values())==10
    for row in groups.values():
        for f in row["fields"]:
            rule=profile["types"][f["type"]]
            for b in range(256):
                a=f["parameter"]
                v=convert(rule,a,b,f["nodes"])
                # Closed forms for this ROM family, checked separately from the table interpreter.
                known={"80":b*32,"81":b*100/256,"84":b/2,"85":b*a/256,"86":b,
                       "87":b*5,"89":b*a/100,"8A":b/50,"8C":(b*3)//4-48,
                       "8F":(b-128)*38/100,"90":b/4,"92":1+(b-128)*39/10000,
                       "96":(b*256)*0.00555555,"97":(b-128)*38/100,"98":b*217/40}
                if f["type"] in known:
                    assert abs(v-known[f["type"]])<1e-10,(f["type"],a,b,v)
                elif f["type"]=="88":
                    assert v==format(b&a,f"0{a.bit_length()}b")
                elif f["type"]=="93":
                    assert len(f["nodes"])==17 and -a<=v<=f["nodes"][-1]-a
                else:
                    raise ValueError(f["type"])
    raw=ec["E2C5_to_018_field4"]
    result=[]
    for q in sorted(set(raw)):
        ix=[i for i,n in enumerate(raw) if n==q]
        assert command_range(q)==[min(ix),max(ix)] and ix==list(range(min(ix),max(ix)+1))
        # A four-byte F4 is expanded to four triples. Check order, parameter and the last byte.
        payload=bytes([25,80,128,q])
        triples=bytes(v for f,b in zip(groups["018"]["fields"],payload,strict=True)
                      for v in (int(f["type"],16), f["parameter"], b))
        assert triples[9:]==bytes([0x8F,38,q])
        model=decode(profile,18,payload)
        value=model["fields"][3]["display_model"]
        exact=(q-128)*38
        assert value==f"{exact/100:.1f}" and value!="-37.5"
        result.append([min(ix),max(ix),q,f"{q:02X}",f"{exact/100:.2f}",value])
    assert len(result)==61 and len({r[-1] for r in result})==61
    assert sum(r[1]-r[0]+1 for r in result)==256
    assert not command_range(3) and not command_range(65)
    for fd in range(256):
        payload=bytes([25, (fd>>6)&1, (fd>>4)&1, (fd>>5)&1])
        model=decode(profile,19,payload)
        assert int(model["FD18_and_50"],16)==fd&0x50
    assert [decode(profile,5,bytes([0,0,0,v]))["fields"][3]["display_model"]
            for v in (51,104,132,172)] == ["-10","30","51","81"]
    assert [decode(profile,11,bytes([0,0,v,0]))["fields"][2]["display_model"]
            for v in (0,128,255)] == ["0.50","1.00","1.50"]
    assert [decode(profile,18,bytes([25,80,128,v]))["fields"][3]["display_model"]
            for v in (4,29,30,33,35,64)] == ["-47.1","-37.6","-37.2","-36.1","-35.3","-24.3"]
    return result


def inventory_labels(folder):
    found={}
    files=list((folder/"Labels").glob("*.lbl"))
    for f in files:
        text=f.read_bytes().decode("cp1252",errors="replace")
        if re.search(r"047[\s-]*906[\s-]*030|5WP\s*4\s*326|simos\s*2p",f.name+" "+text,re.I):
            raise ValueError("A new label may be relevant. Review it first.")
        if re.search(r"felicia|simos",text,re.I):
            found[f.name]={"sha256":digest(f.read_bytes()),
                           "group_018_4_lines":[i for i,line in enumerate(text.splitlines(),1)
                                              if re.match(r"^0?18,4,",line)]}
    return {"lbl_count":len(files),"mentions_felicia_or_simos":found}


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser=argparse.ArgumentParser()
    parser.add_argument("--release",type=Path,default=Path.home()/"Downloads"/"VAG com 409 1 ke stazeni"/"Release4091us")
    parser.add_argument("--pdf",type=Path,default=Path.home()/"Downloads"/"MPI_Simos_2P.pdf")
    args=parser.parse_args()
    assert static_file(args.pdf,PDF)==static_file(ROOT/"02_Stazene_podklady"/"MPI_Simos_2P.pdf",PDF)
    us=static_file(args.release/"VagCom.exe",US)
    cz=static_file(args.release.parent/"VagCom-cz.exe",CZ)
    types,spans=pe_evidence(cz,us)
    images,inv=inputs()
    groups=groups_from_rom(images[OWN])
    ec=verify_signals(images[OWN])
    for image in images.values():
        assert groups_from_rom(image)==groups and verify_signals(image)==ec
    profile={"source":"VagCom-cz.exe 409.1 / Simos 2P 047906030N","types":types,"groups":groups}
    rows=test_model(profile,ec)
    proof={"sha256":{"cz":CZ,"us":US,"pdf":PDF,**inv["sha256"]},"CZ_VA_end_exclusive":spans,
           "labels":inventory_labels(args.release),"normal_018_raw_inputs":256,"distinct_018_values":len(rows),
           "tests_019_low_byte":256,"field_input_combinations":len(groups)*4*256,
           "US_conversion_verified":False,"physical_TDC_verified":False,"live_capture":False}
    OUT.mkdir(exist_ok=True)
    PROFILE.write_text(json.dumps(profile,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (OUT/"overeni_4091.json").write_text(json.dumps(proof,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    with (OUT/"018_pole_4.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        w=csv.writer(stream,delimiter=";",lineterminator="\n")
        w.writerow(["E2C5_od","E2C5_do","q_dec","q_hex","prevod_stupne","displej_model_4091cz"])
        for row in rows:
            w.writerow([str(v).replace(".",",") for v in row])
    print("CZ 409.1",len(groups),"groups",len(types),"types",len(rows),"distinct values. Labels:",proof["labels"]["lbl_count"])


if __name__=="__main__":
    main()
