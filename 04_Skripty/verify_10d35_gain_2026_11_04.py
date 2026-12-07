"""Audit the numeric fixed-point scaling after lookup 0x10D35, no ECU IO."""
from pathlib import Path
import hashlib
import json
import random

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"03_Analyzy/RE_2026-11-04"


def word_sequence(a,v):
    # C0BC: unsigned MULU, read MDL then MDH; final return is MDH.
    product=a*(v<<8)
    q=(product>>16)&0xFFFF
    rolled=((q<<2)|(q>>14))&0xFFFF
    return 0xFFFF if rolled&3 else rolled


def main():
    manifest=json.loads((OUT/"discrete_phase_trim.json").read_text(encoding="utf-8"))["image_manifest"]
    code=bytes.fromhex("C08D 5C8D F2FC9AE0 DA01BCC0 F6F49CE0 1C24 F6F49CE0 6843 2D07 F68F9CE0")
    helper=bytes.fromhex("F04C 1B4D F2F40EFE F2F40CFE DB00")
    hashes={}
    for name,info in manifest.items():
        p=ROOT/info["path"];image=p.read_bytes()
        digest=hashlib.sha256(image).hexdigest().upper()
        assert digest==info["sha256"]
        assert image[0x9410:0x9410+len(code)]==code
        assert image[0x1C0BC:0x1C0BC+len(helper)]==helper
        hashes[name]=digest
    # Exhaust the entire intermediate q range, including the rotate's wrap.
    for q in range(65536):
        rolled=((q<<2)|(q>>14))&65535
        result=65535 if rolled&3 else rolled
        assert result==min(65535,4*q)
    # Check product/truncation boundaries and all possible lookup bytes.
    aa=[0,1,2,3,4,63,64,65,255,256,257,4095,16383,16384,32767,32768,65534,65535]
    pairs=[(a,v) for a in aa for v in range(256)]
    rng=random.Random(20261104)
    pairs += [(rng.randrange(65536),rng.randrange(256)) for _ in range(5000)]
    for a,v in pairs:
        actual=word_sequence(a,v)
        assert actual==min(65535,4*((a*v)//256))
        approx=min(65535,(a*v)//64)
        assert 0<=approx-actual<=3
    # Raw code 64 is approximately unity, with a deliberate two-bit loss.
    for a in range(65536):
        assert word_sequence(a,64)==a-(a%4)
    for name,info in manifest.items():
        assert hashlib.sha256((ROOT/info["path"]).read_bytes()).hexdigest().upper()==hashes[name]
    doc={"date":"2026-11-04","source_sha256_before_and_after":hashes,
         "caller_raw":"0x9410..0x942D","helper_raw":"0x1C0BC..0x1C0C9",
         "formula":"E09C=min(65535,4*floor(E09A*v/256)) in the map-using branch",
         "lookup_byte":"v is the u8 result of 2D lookup 0x10D35, before its subsequent modifiers",
         "approximate_numeric_gain":"v/64; exact arithmetic truncates before multiplying by 4",
         "raw64":"a-(a mod4), not an exact bit-preserving identity",
         "checks":{"rotate_saturation_q_values":65536,"product_cases":len(pairs),"raw64_base_values":65536,"passed":True},
         "limits":["This identifies numeric normalization, not the physical quantity E09A.",
                   "Does not label this table as fuel, ignition or A/C merely from its changed cells.",
                   "No interrupts or transient intermediate E09C writes are modeled.",
                   "Later code modifies E094/E098 and related controller state; this is one local stage.",
                   "Not physical ECU/engine execution."],
         "hardware_access":False,"modified_bin_written":False}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"gain_10D35_checks.json").write_text(json.dumps(doc,indent=2),encoding="utf-8")
    print(json.dumps(doc["checks"]))


if __name__=="__main__":main()
