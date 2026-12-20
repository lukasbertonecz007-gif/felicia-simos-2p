"""Verify a returned Felicia ZIP locally without extracting or executing its contents."""
from pathlib import Path
from collections import Counter
import csv
import json
import hashlib
import io
import zipfile
import argparse

from metrics import Decoder


def inspect(path):
    counts=Counter()
    wot=0
    limits={}
    faults=set()
    raw_replies=0
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(set(names))!=len(names) or sum(i.file_size for i in z.infolist())>128*1024*1024:
            raise ValueError('Duplicitní položky nebo příliš velký archiv.')
        hashes=json.loads(z.read('sha256.json'))
        if set(names)!=set(hashes)|{'sha256.json'}:
            raise ValueError('Neúplný seznam souborů')
        for k,v in hashes.items():
            if hashlib.sha256(z.read(k)).hexdigest()!=v:
                raise ValueError('Nesouhlasí otisk '+k)
        meta=json.loads(z.read('jizda.json'))
        if meta['format']!='FeliciaAuto/1' or meta['source'] not in ('AUTO','DEMO'):
            raise ValueError('Neznámý formát')
        for row in meta['attempts']:
            name=row['folder']
            dec=Decoder()
            raw=name+'/prenos.txt'
            table=name+'/mereni.csv'
            if raw not in hashes or table not in hashes:
                if meta['result']=='OK':raise ValueError('Chybí část měření')
                continue
            frames=[]
            for line in z.read(raw).decode('utf-8-sig').splitlines():
                stamp,sep,line=line.partition('\t')
                if not sep or not line.startswith('FL1|RX|'):continue
                try:data=dec.process(line)
                except ValueError:
                    raw_replies+=1
                    continue
                if data['status']=='RAW':raw_replies+=1
                if data['status']!='SAMPLE':continue
                frames.append((stamp,str(data['ms']),data['g'],data['raw']))
                if all(f['u']=='raw' for f in data['fields']):continue
                counts[data['g']]+=1
                if data['g']==7 and data['fields'][3]['v']=='0001':wot+=1
                for field in data['fields']:
                    k=f"{field['name']} [{field['u']}]"
                    v=field['v']
                    if isinstance(v,(int,float)) and field['u']!='raw':
                        lo,hi=limits.get(k,(v,v))
                        limits[k]=(min(v,lo),max(v,hi))
            faults.update(dec.faults)
            records=csv.DictReader(io.StringIO(z.read(table).decode('utf-8-sig')),delimiter=';')
            saved=[(r['cas_utc'],r['ms_esp'],int(r['skupina']),r['payload_hex'])
                   for r in records if r['stav']=='SAMPLE']
            if frames!=saved:raise ValueError('Neshoda TXT a CSV v '+name)
    if sum(counts.values())!=meta['samples'] or {str(k):v for k,v in counts.items()}!=meta['groups']:
        raise ValueError('Nesouhlasí počty vzorků.')
    return dict(source=meta['source'],result=meta['result'],time=meta['started'],version=meta['version'],
                samples=meta['samples'],groups=dict(counts),missing=meta['missing'],DTC=sorted(faults),
                dtc_state=meta['dtc'],WOT_007_4=wot,raw_only=raw_replies,observed_ranges=limits)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('zip',type=Path)
    print(json.dumps(inspect(p.parse_args().zip),indent=2,ensure_ascii=False))
