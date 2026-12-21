"""Verify a returned Felicia ZIP locally without extracting or executing its contents."""
from pathlib import Path
from collections import Counter
import csv
import json
import hashlib
import io
import zipfile
import argparse

from capture import cell
from metrics import ALLOWED, Decoder, PROFILES, TRIP_DECODER
import vag4091
import road


class CSVHash:
    """Rebuild large CSVs incrementally, including the UTF-8 signature."""
    def __init__(self):
        self.hash=hashlib.sha256(b'\xef\xbb\xbf')

    def write(self,text):
        self.hash.update(text.encode('utf-8'))
        return len(text)


def inspect(path, export=None, vag_csv=None, timing_csv=None):
    counts=Counter()
    wot=0
    limits={}
    faults=set()
    raw_replies=0
    rom=Counter()
    recovered=Counter()
    rows=[]
    main_groups=set()
    identity=[]
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        long=road.CSV_NAME in names
        cap=(1024 if long else 128)*1024*1024
        if (len(set(names))!=len(names) or sum(i.file_size for i in z.infolist())>cap
            or any(i.file_size>16*1024*1024 for i in z.infolist()
                   if i.filename not in (vag4091.CSV_NAME,road.CSV_NAME,road.TIMING_NAME))):
            raise ValueError('Duplicitní položky nebo příliš velký archiv.')
        hashes=json.loads(z.read('sha256.json'))
        if set(names)!=set(hashes)|{'sha256.json'}:
            raise ValueError('Neúplný seznam souborů')
        for k,v in hashes.items():
            with z.open(k) as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=v:
                    raise ValueError('Nesouhlasí otisk '+k)
        meta=json.loads(z.read('jizda.json'))
        if meta['format']!='FeliciaAuto/1' or meta['source'] not in ('AUTO','DEMO'):
            raise ValueError('Neznámý formát')
        if meta.get('decoder') not in (None,TRIP_DECODER):raise ValueError('Neznámý dekodér')
        current=meta.get('decoder')==TRIP_DECODER
        has_vag='vag_format' in meta
        mode=meta.get('road_mode')
        if long!=('road_format' in meta) or long!=(mode is not None):
            raise ValueError('Chybí průběh jízdy nebo označení režimu.')
        if long and (meta['road_format']!=road.FORMAT or mode not in road.PLANS or not has_vag):
            raise ValueError('Neznámý formát jízdy.')
        expected=road.groups(mode) if long else sorted(ALLOWED)
        has_timing=road.TIMING_NAME in hashes
        if has_timing!=('timing_format' in meta) or (has_timing and
                (not long or 18 not in expected or meta['timing_format']!=road.TIMING_FORMAT or
                 meta.get('mechanical_tdc') is not None or meta.get('spark_btdc') is not None)):
            raise ValueError('Nesouhlasí popis časování 018')
        target=io.StringIO(newline='') if timing_csv is not None else CSVHash()
        timing=road.Timing(meta['source'],target) if has_timing or timing_csv is not None else None
        if has_vag!=(vag4091.CSV_NAME in hashes):
            raise ValueError('Chybí označení nebo soubor VAG')
        if has_vag and (meta['vag_format']!=vag4091.FORMAT or not current or
                        meta.get('planned_groups')!=expected):
            raise ValueError('Neznámý plán nebo formát VAG')
        vh=CSVHash() if vag_csv is None else None
        vag=vag4091.VagLog(meta['source'],vh) if has_vag or vag_csv is not None else None
        if long:
            th=CSVHash()
            timeline=road.Timeline(meta['source'],th)
            gaps=[]
            last=None
            index=0
        for attempt,row in enumerate(meta['attempts'],1):
            name=row['folder']
            profile=row['profile']
            if profile not in PROFILES:raise ValueError('Neznámý profil')
            if long:
                start=end=None
                if row['waiting']:
                    if profile not in (7,8) or index:raise ValueError('Neplatné čekání na motor')
                else:
                    plan=road.PLANS[mode]
                    if (profile,row['requested_seconds'])!=plan[index%len(plan)]:
                        raise ValueError('Neočekávaný blok jízdy')
                    if row['reason']=='OK':index+=1
            # First validate exactly what the original program saved. Replay
            # legacy RAW responses separately, without changing its verdict.
            dec=Decoder(profile if current else None)
            replay=dec if current else Decoder(profile)
            raw=name+'/prenos.txt'
            table=name+'/mereni.csv'
            if raw not in hashes or table not in hashes:
                if meta['result']=='OK':raise ValueError('Chybí část měření')
                continue
            frames=[]
            begun=matched=False
            before=sum(rom.values())
            for line in z.read(raw).decode('utf-8-sig').splitlines():
                stamp,sep,line=line.partition('\t')
                if line.startswith('FL1|BEGIN|'):
                    if (begun or not line.startswith(f'FL1|BEGIN|{profile}|')
                        or (long and line!=f"FL1|BEGIN|{profile}|{row['requested_seconds']}")):
                        raise ValueError('Nesouhlasí profil v '+name)
                    begun=True
                if line=='FL1|ID|MATCH':matched=begun and dec.match
                if not sep or not line.startswith('FL1|RX|'):continue
                try:
                    data=dec.process(line)
                    decoded=data if current else replay.process(line)
                except ValueError:
                    replay.chain=None
                    raw_replies+=1
                    continue
                if decoded['status']=='SAMPLE':
                    g=decoded['g']
                    if not matched or g not in PROFILES[profile][1]:
                        raise ValueError('Chybí identifikace nebo nesouhlasí skupina v '+name)
                    if decoded['basis']=='ROM':rom[g]+=1
                    if data['status']=='RAW':recovered[g]+=1
                    if vag:vag.add(attempt,stamp,decoded)
                    if timing:timing.add(attempt,stamp,decoded)
                    if export is not None:
                        rows.append((attempt,stamp,decoded,data['status']))
                if data['status']=='RAW':raw_replies+=1
                if data['status'] not in ('SAMPLE','RAW'):continue
                frames.append((stamp,str(data['ms']),data['g'],str(data['seq']),data['type'],data['raw'],data['status']))
                if decoded['status']!='SAMPLE' or all(f['u']=='raw' for f in decoded['fields']):continue
                if long:
                    timeline.add(attempt,stamp,decoded)
                    if start is None:start=stamp
                    end=stamp
                if data['status']=='SAMPLE':counts[g]+=1
                if not row['waiting']:main_groups.add(g)
                if g==7 and decoded['fields'][3]['v']=='0001':wot+=1
                for field in decoded['fields']:
                    k=f"{field['name']} [{field['u']}]"
                    v=field['v']
                    if isinstance(v,(int,float)) and field['u']!='raw':
                        lo,hi=limits.get(k,(v,v))
                        limits[k]=(min(v,lo),max(v,hi))
            faults.update(dec.faults)
            if dec.identity and dec.identity not in identity:identity.append(dec.identity)
            records=csv.DictReader(io.StringIO(z.read(table).decode('utf-8-sig')),delimiter=';')
            saved=[(r['cas_utc'],r['ms_esp'],int(r['skupina']),r['poradi'],r['typ_hex'],r['payload_hex'],r['stav'])
                   for r in records if r['stav'] in ('SAMPLE','RAW')]
            if frames!=saved:raise ValueError('Neshoda TXT a CSV v '+name)
            if current and row['rom_samples']!=sum(rom.values())-before:
                raise ValueError('Neshoda počtu převodů podle ROM v '+name)
            if long:
                gap=road.gap_ms(last,start)
                if (start,end,gap)!=(row['first_utc'],row['last_utc'],row['gap_ms']):
                    raise ValueError('Neshoda časů v '+name)
                if gap is not None:gaps.append(gap)
                if end:last=end
        if long and th.hash.hexdigest()!=hashes[road.CSV_NAME]:
            raise ValueError('Průběh jízdy nesouhlasí s přenosem')
        if has_timing:
            fingerprint=(target.hash.hexdigest() if timing_csv is None else
                         hashlib.sha256(target.getvalue().encode('utf-8-sig')).hexdigest())
            if (fingerprint!=hashes[road.TIMING_NAME] or timing.valid!=meta['timing_valid']
                    or timing.unknown!=meta['timing_unknown']):
                raise ValueError('Časování 018 nesouhlasí s přenosem')
        if has_vag:
            fingerprint=vh.hash.hexdigest() if vh else hashlib.sha256(vag.data()).hexdigest()
            if fingerprint!=hashes[vag4091.CSV_NAME]:
                raise ValueError('Tabulka VAG nesouhlasí s přenosem')
            missing=sorted(set(expected)-main_groups)
            if missing!=meta['missing'] or (not long and missing and meta['result']=='OK'):
                raise ValueError('Nesouhlasí chybějící skupiny VAG')
            if long and meta['result']=='OK' and (not meta['user_stop'] or not main_groups or
                  not meta['engine_seen'] or meta['interruptions'] or len(identity)!=1):
                raise ValueError('Nepotvrzený konec jízdy')
    if sum(counts.values())!=meta['samples'] or {str(k):v for k,v in counts.items()}!=meta['groups']:
        raise ValueError('Nesouhlasí počty vzorků.')
    if current and sum(rom.values())!=meta['rom_samples']:raise ValueError('Neshoda součtu podle ROM')
    if export is not None:
        export_csv(export,meta['source'],rows)
    if vag_csv is not None:
        with Path(vag_csv).open('xb') as f:f.write(vag.data())
    if timing_csv is not None:
        with Path(timing_csv).open('xb') as f:f.write(target.getvalue().encode('utf-8-sig'))
    result=dict(source=meta['source'],result=meta['result'],time=meta['started'],version=meta['version'],
                samples=meta['samples'],groups=dict(counts),missing=meta['missing'],DTC=sorted(faults),
                rom_groups=dict(rom),recovered_from_raw=dict(recovered),after_replay=dict(counts+recovered),
                vag_csv_verified=has_vag,groups_outside_recording=sorted(ALLOWED-main_groups),
                still_missing=sorted(set(meta['missing'])-main_groups),ecu_ids=identity,
                dtc_state=meta['dtc'],WOT_007_4=wot,raw_only=raw_replies,observed_ranges=limits)
    if long:
        result.update(road_mode=mode,road_csv_verified=True,interruptions=meta['interruptions'],
                      session_gaps_ms=gaps,main_groups=sorted(main_groups))
    if timing:
        result.update(timing_csv_verified=has_timing,timing_valid=timing.valid,
                      timing_unknown=timing.unknown,mechanical_tdc=None,spark_btdc=None)
    return result


def export_csv(path,source,rows):
    """Create a separate table after validation. Never overwrite the source."""
    with Path(path).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['zdroj','relace','čas UTC','ms ESP','skupina','pořadí','typ','bajty hex',
                    'původní stav','převod','poznámka']+
                   [f'{col} {i}' for i in range(1,5) for col in ('pole','hodnota','jednotka','bajt')])
        for attempt,stamp,r,status in rows:
            data=[source,attempt,stamp,r['ms'],f"{r['g']:03d}",r['seq'],r['type'],r['raw'],
                  status,r['basis'],r['note']]
            for m in r['fields']:
                value=m['v']
                if isinstance(value,str) and set(value)<=set('01'):value='0b'+value
                data.extend([m['name'],value,m['u'],m['b']])
            w.writerow([cell(x) for x in data])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('zip',type=Path)
    p.add_argument('--csv',type=Path,help='Nové CSV včetně doložitelných starších odpovědí RAW')
    p.add_argument('--vag-csv',type=Path,help='VAG 409.1 · samostatný soubor s jedním řádkem na pole')
    p.add_argument('--timing-csv',type=Path,help='Intervaly E2C5 ze skupiny 018 bez odhadu HÚ')
    opt=p.parse_args()
    print(json.dumps(inspect(opt.zip,opt.csv,opt.vag_csv,opt.timing_csv),indent=2,ensure_ascii=False))
