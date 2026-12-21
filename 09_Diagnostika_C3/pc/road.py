"""Long-running, read-only profiles for the already installed FL1 1.0.
Only the existing, fixed profile IDs are sent to the bridge. No raw commands.
"""
import csv
import ctypes
from contextlib import contextmanager
import os
from datetime import datetime
from pathlib import Path

import capture
import vag4091
from metrics import PROFILES, command_range

FORMAT='FeliciaRoad/1'
CSV_NAME='prubeh.csv'
TIMING_NAME='casovani_018.csv'
TIMING_FORMAT='Simos018/1'
MODES={
    'drive':'Celá jízda · plyn a vstřik',
    'mix':'Celá jízda · střídání skupin',
    'spark':'Celá jízda · časování 018',
    'coolant':'Celá jízda · teploty a napětí',
    'test':'Krátký test · 11 skupin',
}
PLANS={
    'drive':((3,600),),
    'mix':((3,120),(6,60),(4,45),(5,30),(7,15)),
    'spark':((6,600),),
    'coolant':((7,600),),
}
INFO={
    'drive':'Otáčky, tlak, vstřik, klapka a režim motoru. Skupiny 004 a 007 se střídají.',
    'mix':'Postupně plyn a vstřik, časování, korekce klepání, lambda a teploty.',
    'spark':'Otáčky, tlak a povel zážehu. K-line neobsahuje mechanickou značku HÚ.',
    'coolant':'Skupina 005 měří otáčky, napětí a teplotu vody a sání. Stav ventilátoru chybí.',
    'test':'Všech 11 skupin v osmi částech. Po přibližně čtyřech minutách se záznam sám ukončí.',
}


def groups(mode):
    return sorted({g for profile,_ in PLANS[mode] for g in PROFILES[profile][1]})


def gap_ms(previous,current):
    if not previous or not current:return None
    return round((datetime.fromisoformat(current)-datetime.fromisoformat(previous)).total_seconds()*1000)


def duration(seconds):
    h,r=divmod(int(seconds),3600)
    m,s=divmod(r,60)
    return f'{h:02d}:{m:02d}:{s:02d}'


@contextmanager
def stay_awake(enabled):
    """Prevent idle sleep only for the lifetime of the acquisition thread."""
    reset=0x80000000
    previous=0
    if enabled and os.name=='nt':
        power=ctypes.windll.kernel32.SetThreadExecutionState
        power.argtypes=[ctypes.c_uint32]
        power.restype=ctypes.c_uint32
        previous=power(reset|1)
    try:
        yield bool(previous)
    finally:
        if previous:power(reset|previous)


class Timeline:
    """Sparse table. Fields from another KW1281 reply are never carried forward."""
    def __init__(self,source,stream):
        self.source=source
        self.writer=csv.writer(stream,delimiter=';',lineterminator='\r\n')
        self.writer.writerow(['zdroj','relace','čas UTC','ms ESP','skupina','RX','podklad',
            'ot/min','tlak kPa','vstřik ms','klapka °','stav 007.4','voda °C','sání °C',
            'napětí V','regulace %','sonda V','korekce 1/4','korekce 2/3','018.4 q','bajty hex'])

    def add(self,attempt,stamp,r):
        g=r['g']
        fields={f['name']:f['v'] for f in r['fields'] if f['u']!='raw'}
        def value(key):return fields.get(key,'')
        def slot(index):
            f=r['fields'][index]
            return f['v'] if f['u']=='korekce' else ''
        mode=value('Provozní stav')
        self.writer.writerow([capture.cell(v) for v in [self.source,attempt,stamp,r['ms'],
            f'{g:03d}',r['seq'],r['basis'],value('Otáčky'),value('Tlak ECU'),value('Vstřik'),
            value('Klapka'),'0b'+mode if mode else '',value('Voda'),value('Teplota sání'),
            value('Baterie'),value('Regulace lambda'),value('Napětí sondy'),
            slot(3 if g==16 else 2) if g in (15,16,18) else '',
            slot(2 if g==16 else 3) if g in (15,16) else '',
            value('018.4 · bajt q') if g==18 and r['type']=='F4' else '',r['raw']]])


class Timing:
    """018 snapshots only. ESP timestamps mark replies, never crank edges."""
    def __init__(self,source,stream):
        self.source=source
        self.last=None
        self.valid=self.unknown=0
        self.writer=csv.writer(stream,delimiter=';',lineterminator='\r\n')
        self.writer.writerow(['zdroj','relace','čas UTC','ms ESP','od předchozí 018 v relaci [ms]',
            'pořadí RX','odpověď','podklad','data hex','ot/min min dle E24E','ot/min max dle E24E',
            'tlak ECU kPa','018.3 raw','018.4 q','E2C5 min','E2C5 max','stav reference'])

    def add(self,attempt,stamp,r):
        if r['g']!=18 or r['status']!='SAMPLE':return
        delta=''
        if self.last and self.last[0]==attempt:delta=(r['ms']-self.last[1])&0xffffffff
        self.last=(attempt,r['ms'])
        extra=['']*7
        note='E7 bez převodu F4, HÚ nezměřena'
        if r['type']=='F4':
            n,p,trim,q=bytes.fromhex(r['raw'])
            limits=command_range(q)
            extra=[32*n,32*n+31 if n<255 else '',p/2,trim,q,*(limits or ['',''])]
            note='HÚ nezměřena' if limits else 'q mimo model, HÚ nezměřena'
            if limits:self.valid+=1
            else:self.unknown+=1
        else:self.unknown+=1
        self.writer.writerow([capture.cell(v) for v in [self.source,attempt,stamp,r['ms'],delta,
            r['seq'],r['type'],r['basis'],r['raw'],*extra,note]])


class RoadFiles:
    """Keep long recordings on disk. Archive them once, after releasing the port."""
    def __init__(self,folder,source,timing=False):
        self.files=[]
        try:
            names=[vag4091.CSV_NAME,CSV_NAME]
            if timing:names.append(TIMING_NAME)
            for name in names:
                self.files.append((Path(folder)/name).open('x',encoding='utf-8-sig',newline='',buffering=1))
            self.vag=vag4091.VagLog(source,self.files[0])
            self.timeline=Timeline(source,self.files[1])
            self.timing=Timing(source,self.files[2]) if timing else None
        except Exception:
            self.close()
            raise

    def add(self,attempt,stamp,r):
        self.vag.add(attempt,stamp,r)
        self.timeline.add(attempt,stamp,r)
        if self.timing:self.timing.add(attempt,stamp,r)

    def sync(self,extra=()):
        for handle in [*self.files,*extra]:
            handle.flush()
            os.fsync(handle.fileno())

    def close(self):
        try:
            for handle in self.files:handle.close()
        finally:
            for handle in self.files:
                if not handle.closed:handle.close()
