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
from metrics import PROFILES

FORMAT='FeliciaRoad/1'
CSV_NAME='prubeh.csv'
MODES={
    'drive':'Celá jízda · plyn a vstřik',
    'mix':'Celá jízda · střídání skupin',
    'spark':'Celá jízda · časování zážehu',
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
    'spark':'Skupina 018 měří otáčky, tlak, korekci a interní časování bez reference HÚ.',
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


class RoadFiles:
    """Keep long recordings on disk. Archive them once, after releasing the port."""
    def __init__(self,folder,source):
        self.files=[]
        try:
            for name in (vag4091.CSV_NAME,CSV_NAME):
                self.files.append((Path(folder)/name).open('x',encoding='utf-8-sig',newline='',buffering=1))
            self.vag=vag4091.VagLog(source,self.files[0])
            self.timeline=Timeline(source,self.files[1])
        except Exception:
            self.close()
            raise

    def add(self,attempt,stamp,r):
        self.vag.add(attempt,stamp,r)
        self.timeline.add(attempt,stamp,r)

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
