"""Read-only proof of the phase-branch pulse-width timer domain and repeat table."""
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
    ref = images['OK4326']
    common = {
        0x7C84: 'E6FC981D DA01C4C3 F0C4 F3F896F6 D08D 5C4D DA0146BF F6F458F7',
        0x7CA0: 'E6FC881D DA01C4C3 F0C4 F3F896F6 D08D 5C4D DA0146BF F6F458F7',
        0x7CBA: 'F2FC58F7 C2FDB601 5C8D DA01BCC0 F6F45AF7 F2FC58F7 C2FDB501 5C8D DA01DEC0 F6F45CF7',
        0x7CFA: 'C2F4C801 F6F462F7 E6FC8C1E DA01C4C3 F6F464F7 1F27',
        0x8E10: 'F2F4AE02 F6F460F7',
        0x5F8C: 'F3F69500 F7F696F6',
        0x2C22: '02F458F7 9D02 E6F4FFFF 42F45AF7 9D02 F2F45AF7 42F45CF7 FD02 F2F45CF7 F084',
        0x2C72: 'F6F56EF7 2058 9D01 E005 F6F56CF7',
        0x2D0C: 'F6F56EF7 2058 9D01 E005 F6F56CF7',
    }
    consumers = {
        0x3588: 'F2F26CF7 02F27EF7 F6F28AFE',
        0x35C8: 'F2F36EF7 02F37EF7 F023 2035 42F36AF7 9D03 F025 02F26AF7 F6F28AFE',
        0x36D8: 'F2F272F7 02F27EF7 F6F288FE',
        0x3718: 'F2F374F7 02F37EF7 F023 2036 42F370F7 9D03 F026 02F270F7 F6F288FE',
        0x362C: '024564F7',
        0x3696: '024562F7',
        0x377C: '024464F7',
        0x37E6: '024462F7',
    }
    for name, data in images.items():
        assert sha(data) == manifest[name]['sha256']
        for pc, encoded in common.items():
            raw = bytes.fromhex(encoded)
            assert data[pc:pc+len(raw)] == raw, (name, hex(pc))
        assert data[0x7C54:0x7D14] == ref[0x7C54:0x7D14]
        assert data[0x10095] == 0
        assert int.from_bytes(data[0x102AE:0x102B0], 'little') == 0
        assert data[0x101B5] == 255 and data[0x101B6] == 31
    for name in ('OK4326', 'AC4329'):
        for pc, encoded in consumers.items():
            raw = bytes.fromhex(encoded)
            assert images[name][pc:pc+len(raw)] == raw, (name, hex(pc))
    offsets = (0x11D88, 0x11D98, 0x11E8C)
    tables = []
    for offset in offsets:
        per_image = {}
        for name, data in images.items():
            axis = data[0x105EC:0x105F5]
            assert axis == bytes.fromhex('08 31 3F 4D 5C 6B 7A 8A 99')
            raw = data[offset:offset+16]
            values = [int.from_bytes(raw[i:i+2], 'little') for i in range(0, 16, 2)]
            per_image[name] = {
                'raw_hex': raw.hex().upper(), 'values_raw': values, 'sha256': sha(raw),
                'axes': [{'offset': 0x105EC, 'encoding': 'u8', 'count': 8,
                          'nodes_raw': list(axis[1:]), 'raw_hex': axis.hex().upper()}],
            }
        assert len({item['raw_hex'] for item in per_image.values()}) == 1
        tables.append({'table_offset': offset, 'table_offset_hex': f'0x{offset:05X}',
                       'dimensions': [8], 'cell_count': 8, 'value_encoding': 'u16le',
                       'lookup_mode': 'interpolating', 'per_image': per_image,
                       'role': 'Repeated-transition interval F764' if offset == 0x11E8C else 'Base pulse-width term F758',
                       'output_unit': 'T1 timer counts before later state/limit effects'})
    # The current loader value F760=0 removes the adaptive period term.
    # The default limits enclose every u16 base value, including saturation cases.
    for value in range(65536):
        lower = value*31//256
        upper = min(65535, value*255//128)
        limited = max(lower, min(value, upper))
        assert limited == value
    width_cases = 0
    for table in tables[:2]:
        for width in table['per_image']['OK4326']['values_raw']:
            phase = width+100
            assert phase < 65536
            leading = max(0, phase-width)
            for anchor in (0, 65000, 65535):
                first = (anchor+leading) & 65535
                second = (anchor+phase) & 65535
                assert (second-first) & 65535 == width
                width_cases += 1
    fields = ['battery_V', 'table', 'value_T1_counts', 'nominal_ms_if_T1_4us', 'role']
    with (OUT/'phase_pulse_voltage_reference.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter=';')
        writer.writeheader()
        for table in tables:
            item = table['per_image']['OK4326']
            for voltage, value in zip(item['axes'][0]['nodes_raw'], item['values_raw']):
                writer.writerow(dict(zip(fields, [voltage/10, table['table_offset_hex'], value, f'{value*0.004:.3f}', table['role']])))
    result = {
        'date': '2026-11-05', 'image_manifest': manifest,
        'common_raw_anchor_checks': len(common)*3,
        'reference_only_consumer_checks': len(consumers)*2,
        'tables': tables, 'default_limit_identity_cases': 65536,
        'synthetic_fixed_anchor_width_cases': width_cases,
        'F758_producer': 'sat_u16(interpolated table word + 16*s8(F696))',
        'default_loader_fields': {'ROM10095_F696': 0, 'ROM102AE_F760': 0,
                                  'ROM101B6_lower_factor': '31/256', 'ROM101B5_upper_factor': '255/128'},
        'base_path': 'F758 + adaptive term -> bounded R8/R9 -> phase minus width -> F76C/F772 -> CC5/CC4 compared against T1',
        'repeat_path': 'C3C4 table11E8C -> F764 -> ADD CC5,F764 or ADD CC4,F764, without rescaling',
        'repeat_condition': 'E24E < ROM101B4=41 and E253 < ROM10110=91 enables FD4E.1; further state guards apply',
        'repeat_other_interval': {'ROM101C8_F762': 35, 'unit': 'T1 counts', 'nominal_us_if_T1_4us': 140},
        'axis_inheritance': '105EC voltage axis persists across value-only lookup and scalar helpers; no new axis write before C3C4(11E8C)',
        'limits': [
            'Base tables are timer-count terms, not guaranteed final pulse durations across all scheduler states.',
            'F76A/F770 minimum spacing, initial phase clipping, late recovery and repeated transitions can change realized intervals.',
            'T1 count in seconds still depends on the active CPUclock; ms columns are nominal at4us/count.',
            'The physical coil/load and connector were not traced or measured; a dwell interpretation remains a hardware-level inference.',
            'Whole compare consumers use complete references where own contains FF holes.',
        ],
        'inputs_unchanged': True, 'modified_bin_written': False, 'hardware_access': False,
    }
    for name, info in manifest.items():
        assert sha((ROOT/info['path']).read_bytes()) == info['sha256']
    (OUT/'phase_pulse_domain.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({key: result[key] for key in ('common_raw_anchor_checks', 'reference_only_consumer_checks',
                     'default_limit_identity_cases', 'synthetic_fixed_anchor_width_cases', 'inputs_unchanged')}))

if __name__ == '__main__':
    main()
