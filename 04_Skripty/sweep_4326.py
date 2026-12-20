"""Reproduce the full-load upward sweep using the existing immutable ROM files."""
import csv
import json
from hashlib import sha256

from compare_virtual_4326_2026_12_17 import Comparison, OUT, sources
from test_virtual_4326 import grid, tables, verify_sample
from virtual_4326 import inputs

EXTRA = {
    'AC4329': '5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056',
    'TUN_5WP4352': '268ff44e09c289ed3a6f39ba6a553b568f96aef7ebbee24053702d86d609b762'
}
RPM = range(1500, 6001, 4)
MAP = (86, 92, 98)
FIELDS = ('base', 'E291', 'E0F0', 'ramp', 'E0EC', 'E0E6', 'pulse', 'E2C4', 'E2C5', 'slot')


def simulate(images, rom, m, pressure):
    lab = Comparison(images, rom)
    last = ramp = 0
    data = []
    assert grid(m['1104A'],104) == 128 and rom[0x101A5] == 0 and rom[0x10193] == 91
    assert int.from_bytes(rom[0x10278:0x1027A], 'little') == 82
    # Ten initial evaluations at constant speed precede the first plotted sample.
    for j, rpm in enumerate([1500]*10 + list(RPM)):
        r = lab.step(rpm=rpm, angle=160, map_raw=pressure*2, tick=j == 0)
        verify_sample(r, rom, m)
        assert r['active'] and r['branch']=='CB3C' and r['E100']==0
        x = last * (rpm >> 5) // 256
        b = grid(m['114D4'], x, 67)
        assert r['E291'] == 256 * 455 // (2*(104+b+364)), (rpm, x, b, r['E291'])
        last = r['base'] * r['E291'] // 128
        target = grid(m['10C50'], rpm)*16
        ramp = min(ramp+82, max(ramp-82, target))
        assert r['E0F0']==last and r['ramp']==ramp
        if j>=10:
            data.append({k:r[k] for k in FIELDS})
    return data


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    images, inventory = inputs()
    roms, evidence = sources(images)
    main_names = list(roms)
    for label, digest in EXTRA.items():
        assert sha256(images[label]).hexdigest() == digest, (label,sha256(images[label]).hexdigest())
        roms[label] = images[label]
    evidence['sha256'].update(EXTRA)
    evidence.update(step_rpm=RPM.step, count=len(RPM), warmup=10, pressure_kpa=MAP,
                    parameters=dict(angle=160, coolant=171, intake=104, reference=184,
                                    mode=3, E144=4096, E13E=0, E0F2=0, E10C=0,
                                    voltage=138, knock=128, ac=False), results={})
    model = {k:tables(inventory, rom) for k,rom in roms.items()}
    records = []
    for p in MAP:
        runs = {k:simulate(images, rom, model[k], p) for k,rom in roms.items()}
        for n,rpm in enumerate(RPM):
            point = {k:v[n] for k,v in runs.items()}
            for field in ('E2C4','E2C5','slot'):
                assert len({point[k][field] for k in main_names})==1
            assert point['serie']['base']==point['V1']['base']==point['V2']['base']
            assert point['V2']['ramp']==point['V3']['ramp']
            if p==86 or rpm<=2880:
                assert point['V2']['pulse']==point['V3']['pulse']
            records.append(dict(MAP_kPa=p,rpm=rpm,**{k+'_'+f:row[f] for k,row in point.items() for f in FIELDS}))
        stats = {}
        for k,run in runs.items():
            y = [r['pulse'] for r in run]
            diff = [100*(r-s['pulse'])/s['pulse'] for r,s in zip(y, runs['serie'])]
            stats[k] = dict(min_T1=min(y), max_T1=max(y), max_T1_first_rpm=RPM[y.index(max(y))],
                            max_pct=round(max(diff),5), max_pct_first_rpm=RPM[diff.index(max(diff))],
                            differs=sum(d!=0 for d in diff), at4000=y[RPM.index(4000)], end=y[-1])
        evidence['results'][p] = stats
        print(p, stats['V3'],flush=True)
    assert [evidence['results'][92][k]['at4000'] for k in main_names] == [2033,2054,2074,2133]
    assert all(sha256(rom).hexdigest()==evidence['sha256'][k] for k,rom in roms.items())
    with (OUT/'prujezd.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    (OUT/'prujezd_kontrola.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
