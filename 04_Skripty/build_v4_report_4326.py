"""Rebuild the data in the offline 4326 V4 comparison page."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '03_Analyzy/RE_2026-12-19/virtualni_V4'
PAGE = ROOT / 'docs/v4-4326.html'


def build():
    if not __debug__:
        raise RuntimeError('Assertions required')
    proof=json.loads((OUT/'testy.json').read_text(encoding='utf-8'))
    assert not proof['fuel_differences_V4_V3']
    assert proof['power_kW'] is None and proof['physical_TDC'] is None
    data={}
    keys=('rpm kPa throttle_deg step water_raw air_raw slot_trim fast pause opening threshold '
          'serie_pulse V3_pulse V4_pulse serie_slot V3_slot V4_slot serie_delay V3_delay V4_delay '
          'serie_correction V3_correction V4_correction earlier_deg earlier_T1 fuel_pct_vs_serie')
    for group,qty in [('zatez','steady_points'),('plyn','transient_steps'),('kontroly','additional_cases')]:
        with (OUT/(group+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream))
        assert len(rows)==proof[qty]
        data[group]={}
        for i,row in enumerate(rows):
            key={'zatez':row['kPa'],'plyn':row.get('case'),'kontroly':str(i)}[group]
            row_out={k:float(row[k]) for k in keys.split() if k in row}
            if key=='pres_oblasti':
                for k in ('only_111BA','only_1191C'):
                    row_out[k]=int(row[k])
            for name in ('serie','V3','V4'):
                assert all(name+'_'+field in row_out for field in ('pulse','slot','delay','correction'))
            assert row_out['V3_pulse']==row_out['V4_pulse']
            assert row_out['V3_slot']==row_out['serie_slot']
            assert row_out['V3_delay']-row_out['V4_delay']==row_out['earlier_T1']
            data[group].setdefault(key,[]).append(row_out)
    assert all(len(v)==17 for v in data['zatez'].values())
    assert len(data['plyn'])==proof['transient_cases']
    compact=json.dumps(data,ensure_ascii=True,separators=(',',':'),allow_nan=False)
    assert '<' not in compact
    page,count=re.subn(r'(<script type="application/json" id="body-data">).*?(</script>)',
                       lambda m:m[1]+compact+m[2],PAGE.read_text(encoding='utf-8'),flags=re.S)
    assert count==1
    PAGE.write_text(page,encoding='utf-8',newline='\n')
    print(PAGE,len(page.encode('utf-8')), 'bytes')


if __name__=='__main__':
    build()
