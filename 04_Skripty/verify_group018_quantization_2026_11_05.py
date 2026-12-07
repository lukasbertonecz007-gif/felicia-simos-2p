"""Verify the full post-copy field4 transform of undocumented F4 group018."""
from pathlib import Path
import csv
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'03_Analyzy/RE_2026-11-05'
OLD = ROOT/'03_Analyzy/RE_2026-11-04'

def sha(data):
    return hashlib.sha256(data).hexdigest().upper()

def main():
    manifest = json.loads((OLD/'discrete_phase_trim.json').read_text(encoding='utf-8'))['image_manifest']
    images = {name: (ROOT/info['path']).read_bytes() for name, info in manifest.items()}
    anchors = {
        0x19A44: 'F3F4C5E2 F7F47DE6 C044 46F4EF00 DD08 C044 06F41100 BC24 F7F87DE6 EA00009E E7F84000 F7F87DE6 EA00009E',
        0x19E00: 'E178 F7F80BE4 E7FA2800 F7FA0AE4 EA0076A6',
    }
    for name, data in images.items():
        assert sha(data) == manifest[name]['sha256']
        for pc, encoded in anchors.items():
            raw = bytes.fromhex(encoded)
            assert data[pc:pc+len(raw)] == raw, (name, hex(pc))
        assert data[0x19A2C:0x19A70] == images['OK4326'][0x19A2C:0x19A70]
        assert data[0x19A9C:0x19AE4] == images['OK4326'][0x19A9C:0x19AE4]
    inverse = {}
    rows = []
    for raw in range(256):
        # CMP is signed, but MOVBZ guarantees0..255; ASHR sees a positive word.
        transmitted = ((raw+17) >> 2) if raw < 239 else 64
        assert transmitted == min(64, (raw+17)//4)
        assert 4 <= transmitted <= 64
        inverse.setdefault(transmitted, []).append(raw)
        rows.append({'E2C5_raw': raw, 'group018_field4': transmitted})
    assert len(inverse) == 61 and inverse[64] == list(range(239, 256))
    with (OUT/'group018_field4_quantization.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(rows)
    result = {
        'date': '2026-11-05', 'image_manifest': manifest, 'raw_anchor_checks': len(anchors)*3,
        'model_cases': 256, 'formula': 'min(64,floor((u8(E2C5)+17)/4))',
        'field_slot': 'E67D', 'group_entry': '019A2C',
        'branch': 'MOVBZ -> CMP immediate239 -> below: ADD immediate17/ASHR2; at-or-above: immediate64',
        'post_copy_overwrite': 'The initial E2C5->E67D store at19A48 is overwritten at19A5C or19A68 before exit',
        'transmitted_range': [4, 64], 'distinct_values': 61,
        'inverse_raw_ranges': {str(value): [min(raws), max(raws)] for value, raws in inverse.items()},
        'documented_retard_groups': '015/016 copy their final F6A2..F6A5 bytes directly and jump to19E00; no same quarter-scale transform',
        'unit': None, 'manual_scope': 'Local manual explicitly omits018; no named angle or global BTDC scale is assigned',
        'limits': ['The transmitted byte is a quantized/saturated indicator, not a lossless snapshot ofE2C5.',
                   'No physical ignition angle, timing reference or vehicle behavior follows from this conversion alone.'],
        'inputs_unchanged': True, 'hardware_access': False, 'modified_bin_written': False,
    }
    for name, info in manifest.items():
        assert sha((ROOT/info['path']).read_bytes()) == info['sha256']
    (OUT/'group018_quantization.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({key: result[key] for key in ('raw_anchor_checks', 'model_cases', 'distinct_values', 'inputs_unchanged')}))

if __name__ == '__main__':
    main()
