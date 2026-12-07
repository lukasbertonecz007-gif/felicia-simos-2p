"""Verify all exported Ghidra bytes and selected independently decoded opcodes."""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / '03_Analyzy' / 'RE_2026-10-22' / 'ghidra_final'

def main() -> None:
    results = []
    for alias in ['own_0','OK4326','AC4329']:
        original=(OUT/'inputs'/(alias+'.bin')).read_bytes()
        rows=list(csv.DictReader((OUT/alias/'listing.tsv').open(encoding='utf-8'),delimiter='\t'))
        assembled=bytearray()
        instruction_rows={}
        for row in rows:
            offset=int(row['offset'],16)
            raw=bytes.fromhex(row['hex'])
            if offset != len(assembled) or raw != original[offset:offset+len(raw)]:
                raise RuntimeError(f'Byte/address mismatch {alias}:{offset:06x}')
            assembled.extend(raw)
            if row['decode'] != '.byte': instruction_rows[offset]=row
        if bytes(assembled)!=original: raise RuntimeError(f'Incomplete byte coverage: {alias}')
        checks={}
        for offset,hexstring,decode in [
            (0,'FA01987A','jmps'),(0x41a6,'E6FC9A09','mov r12,#0x99a'),
            (0x41b6,'E6FCA107','mov r12,#0x7a1'),
            (0x41d0,'E6FCAC1E','mov r12,#0x1eac'),
            (0x41d4,'DA012CC4','calls 0x01c42c'),
            (0x17a9e,'E6000400','mov 0xfe00,#0x4'),
            (0x17aa2,'E6010500','mov 0xfe02,#0x5'),
            (0x17aa6,'E6020600','mov 0xfe04,#0x6'),
            (0x1c2cc,'485B','cmp r5,[r3]')]:
            r=instruction_rows.get(offset)
            passed=r is not None and r['hex']==hexstring and r['decode'].startswith(decode)
            checks[f'{offset:06X}']={'pass':passed,'actual':r,'expected_decode_prefix':decode}
            if not passed: raise RuntimeError(f'Probe failed {alias}:{offset:06X}')
        status=(OUT/alias/'status.txt').read_text(encoding='utf-8')
        if 'analysis_timed_out=false' not in status: raise RuntimeError(f'Analysis timeout: {alias}')
        stdout=(OUT/'logs'/(alias+'.import.stdout.txt')).read_text(encoding='utf-8',errors='replace')
        results.append({'alias':alias,'reconstructed_length':len(assembled),
            'sha256':hashlib.sha256(assembled).hexdigest(),'all_exported_bytes_match':True,
            'decoded_instruction_count':len(instruction_rows),'probes':checks,
            'status':status,'log4j_configuration_warning':'No logging configuration' in stdout})
    report={'results':results,'scope':'Byte/address coverage and nine selected decode probes per image only',
        'not_proven':['all instruction semantics','all map identities or physical units',
                      'persistent DPP context','correct ECU read','checksum','safe calibration'],
        'initial_project_note':'Sibling ghidra and ghidra_v2 directories are preliminary attempts; use ghidra_final projects and exports only. The own-image FF block is never seeded as a known reference function.'}
    (OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'images':len(results),'exported_bytes_per_image':131072,
                     'selected_decode_probes_per_image':9,'all_pass':True},indent=2))

if __name__ == '__main__': main()
