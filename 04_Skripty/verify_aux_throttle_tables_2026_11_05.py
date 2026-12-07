"""Read-only catalog of temperature and RPM/altitude throttle-request components."""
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
    curves = [
        (0x11514, 0xE08C, 0x1570C, 8, 'FD18.15=1', 'FD18&0x50==0'),
        (0x118F6, 0xE090, 0x1571C, 8, 'FD18.15=1', 'FD18&0x50==0x10'),
        (0x11488, 0xE08E, 0x1572C, 8, 'FD18.15=1', 'FD18&0x50==0x40'),
        (0x118F0, 0xE092, 0x1573C, 8, 'FD18.15=1', 'FD18&0x50==0x50'),
        (0x10E76, 0xE0A0, 0x1574C, 8, 'FD18.15=1', 'reserve value for E09E path'),
        (0x1151A, 0xE08C, 0x1579A, 8, 'FD18.15=0', 'FD18&0x50==0'),
        (0x1148E, 0xE090, 0x157AA, 8, 'FD18.15=0', 'FD18&0x50==0x10'),
        (0x10E70, 0xE0A0, 0x157C2, 8, 'FD18.15=0', 'reserve value for E09E path'),
        (0x118FC, 0xE0C6, 0x157F2, 0, 'both variants', 'negative/ramp step component'),
        (0x11902, 0xE0C8, 0x15800, 0, 'both variants', 'positive/ramp step component'),
    ]
    anchors = {
        0x156FC: '9A0C47F0',
        0x15700: 'E6FC7306 C2FD53E2 DA0164C2',
        0x1578E: 'E6FC7306 C2FD53E2 DA0164C2',
        0x9348: 'E6FCF908 C2FD4EE2 DA0164C2 E6FCFE08 C2FD5AE2 DA0154C3 E6FCA815 DA01DEC3 C084 5C54 F6F4A4E0',
        0x8F5C: 'F2F418FD 66F45000',
        0x8F7A: 'F2F68CE0 0D08 F2F68EE0 0D05 F2F690E0 0D02 F2F692E0 F0C6 F2FDA2E0 DA016ABF F064',
    }
    for table, destination, pc, shift, variant, selector in curves:
        encoded = 'E6FC'+(table-0x10000).to_bytes(2, 'little').hex()+' DA01A8C3 C084 '
        if shift:
            encoded += '5C84 '
        encoded += 'F6F4'+destination.to_bytes(2, 'little').hex()
        anchors[pc] = encoded
    tables = []
    for name, data in images.items():
        assert sha(data) == manifest[name]['sha256']
        for pc, encoded in anchors.items():
            raw = bytes.fromhex(encoded)
            assert data[pc:pc+len(raw)] == raw, (name, hex(pc))
        assert data[0x10673:0x1067A] == bytes.fromhex('06 18 2C 40 5B 75 AB')
    for table, destination, pc, shift, variant, selector in curves:
        per_image = {}
        for name, data in images.items():
            raw = data[table:table+6]
            axis = data[0x10673:0x1067A]
            per_image[name] = {'raw_hex': raw.hex().upper(), 'sha256': sha(raw), 'values_raw': list(raw),
                               'axes': [{'offset': 0x10673, 'encoding': 'u8', 'count': 6,
                                         'nodes_raw': list(axis[1:]), 'raw_hex': axis.hex().upper()}]}
        tables.append({'table_offset': table, 'table_offset_hex': f'0x{table:05X}', 'value_encoding': 'u8',
                       'dimensions': [6], 'cell_count': 6, 'lookup_mode': 'interpolating', 'per_image': per_image,
                       'destination': f'{destination:04X}', 'stored_scale': 1 << shift, 'variant': variant,
                       'selector': selector, 'callsite': f'0x{pc:05X}',
                       'role': 'Temperature-dependent internal opening request component' if shift else 'Temperature-dependent internal ramp-step component',
                       'output_unit': 'Internal component counts = interpolated byte*256' if shift else 'Internal ramp component counts = interpolated byte'})
    matrix_images = {}
    for name, data in images.items():
        raw = data[0x115A8:0x115B8]
        axes = []
        for address in (0x108F9, 0x108FE):
            axis = data[address:address+5]
            assert axis[0] == 4
            axes.append({'offset': address, 'encoding': 'u8', 'count': 4, 'nodes_raw': list(axis[1:]), 'raw_hex': axis.hex().upper()})
        matrix_images[name] = {'raw_hex': raw.hex().upper(), 'sha256': sha(raw), 'values_raw': list(raw), 'axes': axes}
    tables.append({'table_offset': 0x115A8, 'table_offset_hex': '0x115A8', 'value_encoding': 'u8',
                   'dimensions': [4, 4], 'cell_count': 16, 'lookup_mode': 'interpolating', 'per_image': matrix_images,
                   'destination': 'E0A4', 'stored_scale': 32, 'variant': 'producer path at9348',
                   'selector': 'Final use also depends on the previously documented E09A/E094 state gates',
                   'callsite': '0x09360', 'role': 'RPM/altitude-signal additive internal opening-request component',
                   'output_unit': 'Internal opening-request counts = interpolated byte*32'})
    standard = images['OK4326'][0x1151A:0x11520]
    ac = images['AC4329'][0x1151A:0x11520]
    assert list(standard) == [102, 64, 49, 27, 17, 0]
    assert list(ac) == [102, 64, 48, 25, 14, 0]
    temperature_nodes = list(images['OK4326'][0x10674:0x1067A])
    with (OUT/'1151A_temperature_comparison.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, delimiter=';')
        writer.writerow(['coolant_raw', 'coolant_degC', 'standard_raw', 'AC_raw', 'standard_component', 'AC_component', 'component_delta'])
        for temp, value, other in zip(temperature_nodes, standard, ac):
            writer.writerow([temp, temp*0.75-48, value, other, value*256, other*256, (other-value)*256])
    zero_curves = [table['table_offset_hex'] for table in tables
                   if all(not any(item['values_raw']) for item in table['per_image'].values())]
    result = {
        'date': '2026-11-05', 'image_manifest': manifest, 'raw_anchor_checks': len(anchors)*3,
        'tables': tables, 'new_objects': len(tables), 'new_cells': sum(t['cell_count'] for t in tables),
        'coolant_nodes_degC': [value*0.75-48 for value in temperature_nodes],
        'all_zero_curves': zero_curves,
        'selector_mapping': {'FD18&50==0': 'E08C', 'FD18&50==40': 'E08E', 'FD18&50==10': 'E090', 'FD18&50==50': 'E092'},
        'selector_role': 'FD18.4 is diagnosed A/C state, FD18.6 remains unnamed; the chosen component is added to E0A2 and used by E082 ramp',
        '115A8_axes': ['E24E, intended RPM/32', 'E25A, diagnosed altitude correction signal; physical numerical scale unassigned'],
        'corrected_pointer': '9360 E6FCA815 is immediate0x15A8 -> file115A8 underDPP0=4, not0x1598',
        'limits': ['These outputs are internal request/ramp components before nonlinear11E5C and mode overrides, not direct angles or durations.',
                   'Variant tables are not all active simultaneously; normal stored loader selects FD18.15=0 if that path executes.',
                   'Zero curves have neutral contents for their own lookup, not proof of no actuator request in the complete system.',
                   'The final motor/ECU state was not measured; raw code/state relationships are static.'],
        'inputs_unchanged': True, 'modified_bin_written': False, 'hardware_access': False,
    }
    for name, info in manifest.items():
        assert sha((ROOT/info['path']).read_bytes()) == info['sha256']
    (OUT/'aux_throttle_tables.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({key: result[key] for key in ('raw_anchor_checks', 'new_objects', 'new_cells', 'all_zero_curves', 'inputs_unchanged')}))

if __name__ == '__main__':
    main()
