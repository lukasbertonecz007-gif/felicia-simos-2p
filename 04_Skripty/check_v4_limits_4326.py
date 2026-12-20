"""Recheck V4 against V3 just below WOT and at the two rated 136M speeds."""
import csv
import json

from virtual_v4_4326 import OUT, disc, setup, steady, write_rows


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    ctx = setup()
    report = json.loads((OUT/'testy.json').read_text(encoding='utf-8'))
    assert ctx[-1]['sha256'] == report['sha256']
    with (OUT/'zatez.csv').open(encoding='utf-8-sig',newline='') as f:
        previous = list(csv.DictReader(f))
    assert len(previous) == report['steady_points']
    pairs = []
    for r in previous:
        if int(r['earlier_T1']) == 0:
            continue
        n,p = int(r['rpm']),round(float(r['kPa'])*2)
        edge = disc(ctx[2]['serie']['10CE0'],n)
        below = steady(ctx,n,p,angle=edge-1)
        assert below['wot'] == 0 and int(r['wot']) == 1
        pairs.append(dict(rpm=n,kPa=p/2,below_deg=below['throttle_deg'],
                          comparison_deg=float(r['throttle_deg']),
                          below_earlier_T1=below['earlier_T1'], wot_earlier_T1=int(r['earlier_T1']),
                          below_earlier_deg=below['earlier_deg'], wot_earlier_deg=float(r['earlier_deg'])))
    assert len(pairs) == report['changed_points']
    rated = [steady(ctx,n,p) for n in (2600,5000) for p in range(160,209)]
    assert all(r['wot'] and r['V3_pulse']==r['V4_pulse'] for r in rated)
    write_rows('pod_prahem.csv',pairs)
    write_rows('jmenovite_otacky.csv',rated)
    print('below WOT',len(pairs),sum(x['below_earlier_T1']!=0 for x in pairs),
          'same shift',sum(x['below_earlier_T1']==x['wot_earlier_T1'] for x in pairs))
    print('rated',len(rated),[(x['rpm'],x['kPa'],x['earlier_deg']) for x in rated if x['earlier_T1']])
    print([(x['rpm'],x['serie_pulse'],x['V3_pulse'],x['V4_pulse'],x['V3_slot'],x['V4_slot'])
           for x in rated if x['kPa']==92])


if __name__ == '__main__':
    main()
