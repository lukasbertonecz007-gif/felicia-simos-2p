"""Classify four counted address lists; do not treat addresses as map values."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "03_Analyzy/RE_2026-11-04"
STARTS = [0x10404, 0x1047C, 0x104F4, 0x1056C]
BLOCK_SIZE = 120


def main():
    paths = {
        "own4326": ROOT/"01_Originalni_dumpy/AM27C010@PLCC32(0).BIN",
        "OK4326": ROOT/"02_Stazene_podklady/OKSkodn___S.4326",
        "AC4329": next((ROOT/"01_Originalni_dumpy").glob("*5WP4329*.BIN")),
        "TUN_5WP4352": ROOT/"02_Stazene_podklady/felda50mpi_898_7z/Felda50MPI/50.TUN",
    }
    images = {name:p.read_bytes() for name,p in paths.items()}
    hashes = {name:hashlib.sha256(b).hexdigest() for name,b in images.items()}
    assert all(len(b)==0x20000 for b in images.values())
    caller = bytes.fromhex("C2F4F6E3 F054 5C45 2054 5C35 E6FC0404 00C5 DA01A86C C2F4F6E3 F4A42781 F7FAF6E3 F7FAF03F DB00")
    loop = bytes.fromhex("98DC 0D07 98EC F02E F0F2 66FFFF3F C9FE 28D1 48D0 EDF7 DB00")
    for b in images.values():
        assert b[0x600A:0x600A+len(caller)]==caller
        assert b[0x16D28:0x16D28+len(loop)]==loop
        assert b[0x18127:0x1812B]==bytes([1,2,3,0])
    records = []
    for index,start in enumerate(STARTS):
        assert start==0x10404+BLOCK_SIZE*index
        per_image = {}
        for name,b in images.items():
            block=b[start:start+BLOCK_SIZE]
            n=int.from_bytes(block[:2],"little")
            assert 2+2*n<=BLOCK_SIZE
            addresses=[int.from_bytes(block[i:i+2],"little") for i in range(2,2+2*n,2)]
            padding=block[2+2*n:]
            assert padding==bytes(len(padding))
            per_image[name]={"count":n,"source_addresses_hex":[f"0x{x:04X}" for x in addresses],
                             "logical_destination_hex":[f"0x{x&0x3FFF:04X}" for x in addresses],
                             "count_and_records_raw_hex":block[:2+2*n].hex().upper(),
                             "padding_zero_bytes":len(padding),"block_sha256":hashlib.sha256(block).hexdigest()}
        assert per_image["own4326"]["count"]==0 and per_image["OK4326"]["count"]==0
        assert per_image["AC4329"]["source_addresses_hex"]==per_image["TUN_5WP4352"]["source_addresses_hex"]
        diffs=sum(x!=y for x,y in zip(images["OK4326"][start:start+120], images["AC4329"][start:start+120]))
        records.append({"list_index":index,"file_offset":f"0x{start:05X}","block_bytes":120,
                        "different_bytes_OK_vs_AC":diffs,"per_image":per_image})
    ok,ac=images["OK4326"],images["AC4329"]
    diff=[i for i,(x,y) in enumerate(zip(ok,ac)) if x!=y]
    list_diff=sum(r["different_bytes_OK_vs_AC"] for r in records)
    assert len(diff)==383 and list_diff==298
    assert [r["per_image"]["AC4329"]["count"] for r in records]==[38,37,35,37]
    for name,p in paths.items():
        assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[name]
    result={"date":"2026-11-04","source_sha256_before_and_after":hashes,
            "lists":records,"OK_vs_AC_total_different_bytes":len(diff),
            "difference_contribution_of_address_lists":list_diff,
            "remaining_calibration_different_bytes":sum(0x10000<=i<0x125EA for i in diff)-list_diff,
            "crc_word_different_bytes":sum(0x125EA<=i<0x125EC for i in diff),
            "other_ID_different_bytes":sum(not 0x10000<=i<0x125EC for i in diff),
            "caller_formula":"logical R12=0x0404+120*u8(E3F6); states0..3 follow table[1,2,3,0] if initialized in that range",
            "routine_formula":"count=LE16([R12+]); repeat count times: source=LE16([R12+]); destination=source&0x3FFF; MOVB [destination],[source]",
            "limits":["The entries are addresses consumed by a byte-copy loop, not sampled live RAM values.",
                      "Physical destination and the purpose of the mirror/copy interface are not established.",
                      "Source/destination addresses are logical C166 data operands; DPP and external-bus interpretation remain separate.",
                      "With count zero only the counted loop is skipped; the helper's preceding fixed snapshot still executes if called.",
                      "These four metadata lists are not added to the grid-lookup map count."],
            "hardware_access":False,"modified_bin_written":False}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"ac_copy_lists.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({"address_lists":4,"AC_counts":[38,37,35,37],"difference_bytes_from_lists":list_diff,"other_calibration_diffs":result["remaining_calibration_different_bytes"],"source_hashes_unchanged":True}))


if __name__=="__main__":
    main()
