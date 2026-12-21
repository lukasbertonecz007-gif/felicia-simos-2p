"""Local measuring-block annotations. No serial access or ECU commands."""
import csv
import io

from capture import cell
from metrics import ALLOWED, DEFS, spec
from simos_4091_decode import convert


CSV_NAME='vag_4091.csv'
FORMAT='Simos2P-VAG4091/1'
# Inputs of the Simos F4 builders. These are references for interpreting
# the response, never memory addresses to send over the diagnostic link.
SOURCES={
    1: ('E24E','E253','F7AA ADC','stav od 19D2A'),
    3: ('E24E','E258','E275','E044 přes XOR'),
    4: ('E24E','E258','E0E8 přes 1B9A8','E120 horní bajt'),
    5: ('E24E','E252','E253','E254'),
    7: ('E275','E0AC přes XOR','E0AE přes XOR','stav z 1A796'),
    11:('E0E8 přes 1B9A8','E1BC přes převod','E1C2 přes XOR','FD38 s maskou 7F'),
    12:('E24E','E258','E2AE','F7AA ADC'),
    15:('E24E','E258','F6A2','F6A5'),
    16:('E24E','E258','F6A3','F6A4'),
    17:('F676 horní bajt','F67C horní bajt','F678 horní bajt','F67A horní bajt'),
    18:('E24E','E258','F6A2','E2C5 přes kvantování'),
}
assert set(SOURCES)==ALLOWED


def describe(g,i):
    """Zero-based field index, decimal VAG number, hex data offsets."""
    fmt=DEFS['groups'][f'{g:03d}']
    f=spec(g)[i]
    return (f'{g:03d}.{i+1}',SOURCES[g][i],'0x'+fmt['value_code'],
            '0x'+f['descriptor'],'0x'+f['type'],f['parameter'])


def display(g,i,b):
    """Model of the Czech 409.1 display. Separate from ECU signal units."""
    f=spec(g)[i]
    rule=DEFS['types'][f['type']]
    v=convert(rule,f['parameter'],b,f['nodes'])
    s='0b'+v if isinstance(v,str) else (rule['format']%v).replace('.',',')
    note=''
    if f['type']=='98':note='Obecný údaj 409.1. Tlak v kPa je samostatně.'
    if (g,i)==(3,3) and v<0:note='Záporné číslo leží mimo rozsah střídy 0 až 100 %.'
    if (g,i)==(4,3):note='Pole 004.4 se podle příručky nevyhodnocuje.'
    if (g,i)==(11,2):note='Zobrazení 409.1 neurčuje násobitel vstřiku.'
    if (g,i)==(18,3):note='Pouze model zobrazení. Úhel vůči HÚ není doložen.'
    return s,rule['unit'],note


class VagLog:
    """One row per received field. No interpolation between groups."""
    def __init__(self,source,stream=None):
        self.source=source
        self.buffer=io.StringIO(newline='') if stream is None else stream
        self.writer=csv.writer(self.buffer,delimiter=';',lineterminator='\r\n')
        self.writer.writerow(['zdroj','relace','čas UTC','ms ESP','pořadí','ECU','funkce','skupina.pole',
            'veličina','odpověď','podklad','B raw','hodnota Simos','jednotka Simos',
            'model CZ 409.1','jednotka modelu','zdroj F4 v referenci','rutina ROM hex',
            'popis pole ROM hex','typ hex','parametr A','poznámka'])

    def add(self,attempt,stamp,r):
        if r['status']!='SAMPLE' or all(m['u']=='raw' for m in r['fields']):return
        g=r['g']
        for i,m in enumerate(r['fields']):
            key,src,reader,desc,typ,a=describe(g,i)
            if r['type']=='F4':
                model,unit,note=display(g,i,m['b'])
            else:
                # E7 carries its own triples. Do not assign F4 descriptors.
                src=reader=desc=typ=a=model=unit=''
                note='Odpověď E7 bez převodu podle profilu F4.'
            value=m['v']
            if isinstance(value,str) and set(value)<=set('01'):value='0b'+value
            row_note=r['note'] if g!=18 or i==3 else ''
            self.writer.writerow([self.source,attempt,cell(stamp),r['ms'],r['seq'],'01 Motor',
                '08 Měřené hodnoty','G'+key,m['name'],r['type'],r['basis'],m['b'],cell(value),m['u'],
                model,unit,src,reader,desc,typ,a,' '.join(filter(None,[note,row_note]))])

    def data(self):
        return self.buffer.getvalue().encode('utf-8-sig')
