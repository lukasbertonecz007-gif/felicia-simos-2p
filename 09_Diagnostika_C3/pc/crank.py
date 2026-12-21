"""Offline analysis of physical signals on ONE clock, independent of K-line.

Edges in a capture must be genuine, synchronized observations. The trigger
shape is a classification aid only. No fixed 48/54 degree offset is assumed.
"""
import csv
import hashlib
import io
import json
import math
from bisect import bisect_left
from datetime import datetime
from pathlib import Path
from statistics import median

EVENTS=('g28_rise','g28_fall','tdc14','spark14')
UNITS={'time_us':1,'time_ms':1000,'time_s':1000000}


def parse(stream):
    head=stream.readline().strip().lower().lstrip('\ufeff')
    sep=';' if ';' in head else ','
    columns=[name.strip() for name in head.split(sep)]
    if columns[0] not in UNITS:
        raise ValueError('Chybí čas oscilogramu. CSV z K-line neobsahuje hrany G28.')
    names=columns[1:]
    indirect=names==['event','strobe_btdc_deg']
    events=names==['event'] or indirect
    if not events and names not in (['g28'],['g28','tdc14'],['g28','tdc14','spark14']):
        raise ValueError('Po čase musí být event nebo g28 a případně tdc14 a spark14.')
    raw={name:[] for name in EVENTS}
    raw['strobe']={}
    last=None
    states={}
    max_step=0
    for rownum,row in enumerate(csv.reader(stream,delimiter=sep),2):
        if not row:continue
        if len(row)!=len(columns):raise ValueError(f'Chybné sloupce na řádku {rownum}.')
        try:
            t=float(row[0].strip().replace(',','.'))*UNITS[columns[0]]
        except ValueError:
            raise ValueError(f'Neplatný čas na řádku {rownum}.') from None
        if not math.isfinite(t) or (last is not None and (t<last or (t==last and not events))):
            raise ValueError(f'Čas na řádku {rownum} nenavazuje.')
        if not events and last is not None:max_step=max(max_step,t-last)
        last=t
        if events:
            name=row[1].strip().lower()
            if name not in EVENTS or (raw[name] and raw[name][-1]==t):
                raise ValueError(f'Neznámá nebo duplicitní událost na řádku {rownum}.')
            if indirect:
                degree=row[2].strip().replace(',','.')
                if name=='tdc14' or (name!='spark14' and degree):
                    raise ValueError('Odečet stroboskopu patří jen k jiskře. Nemíchej dvě reference.')
                if name=='spark14':
                    try:advance=float(degree)
                    except ValueError:advance=None
                    if advance is None or not -90<advance<90:
                        raise ValueError(f'Chybí platný nezávislý odečet pro jiskru na řádku {rownum}.')
                    raw['strobe'][t]=advance
            raw[name].append(t)
        else:
            for name,value in zip(names,row[1:]):
                try:v=float(value.strip().replace(',','.'))
                except ValueError:v=None
                if v not in (0,1):
                    raise ValueError(f'Řádek {rownum} nemá digitální úroveň 0 nebo 1.')
                if name in states and states[name]!=v:
                    if name=='g28':raw['g28_rise' if v else 'g28_fall'].append(t)
                    elif v:raw[name].append(t)
                states[name]=v
    for name in ('tdc14','spark14'):
        if name in names and not raw[name]:
            raise ValueError(f'Kanál {name} nemá žádnou náběžnou hranu.')
    if indirect and not raw['strobe']:
        raise ValueError('Chybí okamžiky jisker a nezávislé odečty úhlu.')
    if raw['spark14'] and not raw['tdc14'] and not indirect:
        raise ValueError('Ke stopě jiskry chybí nezávislá značka tdc14.')
    return raw,max_step


def phase(delta,period):
    """Signed ° crank relative to the reference, positive BEFORE TDC."""
    return (360*delta/period+180)%360-180


def stats(values):
    return {k:round(fn(values),4) for k,fn in [('median',median),('min',min),('max',max)]}


def analyze(raw,max_step=0):
    edges=sorted([(t,1) for t in raw['g28_rise']]+[(t,0) for t in raw['g28_fall']])
    if len(edges)<19:raise ValueError('Chybí alespoň tři celé otáčky od stejné hrany G28.')
    if any(a[0]>=b[0] or a[1]==b[1] for a,b in zip(edges,edges[1:])):
        raise ValueError('Chybějící nebo zdvojená hrana G28.')
    # From the start of the unbroken interval, the six distances have
    # the topology medium, long, medium, short, short, long. Independent
    # of the logic polarity. Never pick an edge by its distance to TDC.
    starts=[]
    windows=((20,80),(90,165),(20,80),(.4,16),(.4,16),(90,165))
    for i in range(len(edges)-6):
        period=edges[i+6][0]-edges[i][0]
        widths=[(edges[k+1][0]-edges[k][0])*360/period for k in range(i,i+6)]
        if all(lo<=w<=hi for w,(lo,hi) in zip(widths,windows)):
            starts.append(i)
    if len(starts)<3:raise ValueError('Nenalezeny tři úplné otáčky se vzorem Simos 2P.')
    if starts[0]>5 or len(edges)-starts[-1]-7>5 or any(b-a!=6 for a,b in zip(starts,starts[1:])):
        raise ValueError('Neúplný vzor uvnitř záznamu. Vyber souvislý úsek bez výpadků.')

    def once(name,a,b):
        events=raw[name]
        left=bisect_left(events,a)
        if bisect_left(events,b)!=left+1:
            raise ValueError(f'Kanál {name} musí mít jednu značku na každou otáčku kliky.')
        return events[left]

    rows=[]
    indirect=bool(raw.get('strobe'))
    for i in starts:
        a,end,split,tooth,other,finish,b=[item[0] for item in edges[i:i+7]]
        period=b-a
        if 360*max_step>period:raise ValueError('Příliš hrubé vzorkování. Potřeba alespoň 360 vzorků na otáčku.')
        if abs(360*(split-a)/period-180)>12:
            raise ValueError('Nesouhlasí poloha druhého výřezu. Zkontroluj průběh G28.')
        item=dict(start_us=a,end_us=end,period_us=period,rpm=60000000/period,
                  width_deg=360*(end-a)/period,split_width_deg=360*(finish-split)/period,
                  tooth_deg=360*(other-tooth)/period)
        if raw['tdc14'] or indirect:
            if indirect:
                spark=once('spark14',a,b)
                advance=raw['strobe'][spark]
                ref=a+((spark-a)+period*advance/360)%period
                item.update(spark14_us=spark,input_strobe_deg=advance,estimated_tdc14_us=ref)
            else:
                ref=once('tdc14',a,b)
                item['tdc14_us']=ref
            end_phase=phase(ref-end,period)
            if abs(end_phase)>=90:
                raise ValueError('Značka neodpovídá páru 1/4. Zkontroluj synchronizaci a přiřazení válců.')
            item.update(start_before_deg=phase(ref-a,period),end_before_deg=end_phase)
            if raw['spark14'] and not indirect:
                spark=once('spark14',a,b)
                lead=phase(ref-spark,period)
                if abs(lead)>=90:
                    raise ValueError('Jiskra neleží v okolí HÚ páru 1/4. Ověř kanál a značku.')
                item.update(spark14_us=spark,spark_before_deg=lead)
        rows.append(item)
    summary={k:stats([r[k] for r in rows]) for k in rows[0] if k.endswith('_deg') or k=='rpm'}
    rpm=summary['rpm']
    if rpm['max']-rpm['min']>.02*rpm['median']:
        raise ValueError('Rozpětí otáček je přes 2 %. Vyber ustálený úsek.')
    for key in ('width_deg','split_width_deg','end_before_deg'):
        if key in summary and summary[key]['max']-summary[key]['min']>3:
            raise ValueError('Rozpětí šířky nebo polohy přesahuje 3°. Zkontroluj značky a stálost otáček.')
    summary.update(revolutions=len(rows),start_edge='rise' if edges[starts[0]][1] else 'fall',
                   end_edge='fall' if edges[starts[0]][1] else 'rise',
                   reference='strobe' if indirect else 'tdc14' if raw['tdc14'] else None,
                   measured_spark=bool(raw['spark14']),
                   max_sample_interval_us=max_step or None,
                   assumption='Odhad z časů při rovnoměrné rotaci. Kladné úhly před HÚ, záporné po HÚ.',
                   calibration_verified=False)
    return summary,rows


def read_capture(path):
    path=Path(path)
    if path.stat().st_size>64*1024*1024:raise ValueError('Vyber kratší ustálený úsek do 64 MB.')
    data=path.read_bytes()
    try:
        result,rows=analyze(*parse(io.TextIOWrapper(io.BytesIO(data),encoding='utf-8-sig')))
    except csv.Error as exc:
        raise ValueError('Chybná struktura CSV.') from exc
    result['input_sha256']=hashlib.sha256(data).hexdigest()
    return result,rows


def save_result(folder,summary,rows):
    out=Path(folder)/datetime.now().strftime('G28_%Y%m%d_%H%M%S_%f')
    out.mkdir(parents=True,exist_ok=False)
    (out/'vysledek.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    with (out/'otacky.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(rows[0].keys())
        for r in rows:writer.writerow([format(v,'.6f').replace('.',',') for v in r.values()])
    return out
