"""Autonomous acquisition using the existing, read-only FeliciaLogC3 1.0.
No browser, network service, upload, probing of other adapters or device flashing.
"""
from collections import Counter
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import threading
import time
import zipfile

import capture
import vag4091
from metrics import Decoder, PROFILES, TRIP_DECODER

# USB-Serial/JTAG serial of the verified converter, not a COM number.
SERIAL_ID = "1CDBD4C3BEA8"
DEVICE = (0x303A, 0x1001)
# R2 duration is per group, the rest are per session.
# Save timing and both knock groups early, even if a later session fails.
SCHEDULE = ((6, 15, 'Diagnostické časování'),
            (4, 35, 'Korekce při klepání'),
            (10, 10, 'Signál snímače klepání'),
            (2, 10, 'Závady, teploty, vstřik a směs'),
            (12, 10, 'Teplota, lambda a stavové bity'),
            (11, 10, 'Klapka a její pohon'),
            (3, 45, 'Zatížení, vstřik a klapka'),
            (7, 10, 'Závěrečné teploty a napětí'))
START_WINDOW = 150
USB_WINDOW = 300
# No reply at all can mean ignition is still off. Protocol errors are not retried.
EXPECTED = sorted({n for profile, _, _ in SCHEDULE for n in PROFILES[profile][1]})
FILES = ('prenos.txt', 'mereni.csv', 'souhrn.json')
TAGS = {'Otáčky':'rpm', 'Voda':'water', 'Tlak ECU':'map', 'Baterie':'volts',
        'Teplota sání':'air', 'Klapka':'throttle', 'Vstřik':'pulse'}


def find_port(devices=None):
    if devices is None:
        from serial.tools.list_ports import comports
        devices = comports()
    candidates = []
    for dev in devices:
        if (dev.vid,dev.pid) != DEVICE:
            continue
        serial = re.sub(r'[:\-\s]', '', dev.serial_number or '').upper()
        if serial == SERIAL_ID and re.fullmatch(r'COM[1-9]\d{0,3}',dev.device):
            candidates.append(dev.device)
    if len(candidates)>1:
        raise RuntimeError('Více portů stejného převodníku. Nebyl otevřen žádný.')
    return candidates[0] if candidates else None


def open_adapter(name):
    import serial
    if find_port()!=name:
        raise RuntimeError('Převodník se mezitím odpojil.')
    port=serial.Serial(None,baudrate=115200,timeout=.22,write_timeout=.7)
    port.dtr=True
    port.rts=False
    port.port=name
    port.open()
    return port


class BlockSession(capture.Session):
    def __init__(self,owner,profile,seconds,waiting):
        super().__init__(owner.path,owner.kind,profile,owner.version,owner.port,seconds)
        self.decoder=Decoder(profile)
        self.owner=owner
        self.waiting=waiting
        self.rpm_hits=0
        self.group_hits=Counter()
        self.motor=False
        self.has_values=False
        self.zero_since=None
        self.stalled=False
        self.begin_seen=False

    def line(self,line,stamp=None):
        stamp=stamp or capture.utc()
        before=self.samples
        super().line(line,stamp)
        if line.startswith("FL1|BEGIN|"):
            self.begin_seen=True
        if line.startswith('FL1|RX|') and self.decoder.identity:
            self.owner.update(identity=self.decoder.identity.copy())
        if line.startswith('FL1|ID|MATCH'):
            self.owner.update(ecu='047 906 030 N')
        if line.startswith('FL1|DTC|'):
            faults=self.decoder.faults
            self.owner.update(dtc=', '.join(faults) if faults else self.decoder.dtc)
        if self.waiting and not self.samples and self.raw_count>=8:
            self.stop.set()
        if not line.startswith('FL1|RX|') or self.samples==before:
            return
        group=int(line.split('|')[3])
        if not self.begin_seen or group not in PROFILES[self.profile][1]:
            raise ValueError('Nesouhlasí načtená skupina nebo začátek relace.')
        row=self.last[group]
        if all(field['u']=='raw' for field in row['fields']):
            self.raw_count+=1
            self.samples-=1
            if self.waiting and self.raw_count>=8:self.stop.set()
            return
        self.group_hits[group]+=1
        values={TAGS[f['name']]:f['v'] for f in row['fields']
                if f['name'] in TAGS and f['u']!='raw'}
        self.owner.sample(row,values,stamp,self.waiting)
        if 'rpm' in values:
            self.has_values=True
            if self.waiting:
                self.rpm_hits=self.rpm_hits+1 if values['rpm']>=400 else 0
                if self.rpm_hits>=2:
                    self.motor=True
                    self.stop.set()  # End only the preliminary KW1281 session.
            else:
                if values['rpm']==0:
                    if self.zero_since is None:self.zero_since=row['ms']
                    elif ((row['ms']-self.zero_since)&0xffffffff)>=3000:
                        self.stalled=True
                        self.stop.set()
                else:self.zero_since=None
        if self.waiting and not self.has_values and self.samples>=8:
            self.stop.set()


class Trip:
    def __init__(self,root,demo=False,version='Neznámá'):
        if version not in capture.VERSIONS:raise ValueError('Neznámá volba čipu.')
        self.version='DEMO' if demo else version
        self.kind='DEMO' if demo else 'AUTO'
        self.root=Path(root)
        self.path=self.root/(('UKAZKA_' if demo else 'Felicia_')+
                            datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        self.archive=self.path.with_suffix('.zip')
        self.port=''
        self.lock=threading.RLock()
        self.stop=threading.Event()
        self.done=threading.Event()
        self.session=None
        self.records=[]
        self.vag=vag4091.VagLog(self.kind)
        self.events=[]
        self.counts=Counter()
        self.started=capture.utc()
        self.detected=False
        self.state=dict(title='Příprava záznamu',detail='Ověřuji složku pro data.',
                        elapsed=0,number=0,samples=0,group='',ecu='čekám na spojení',
                        dtc='nečteno',reading={},status='WORK',file='',port='',duration=0,
                        identity=[],last={},phases={},main_counts=Counter())
        self.phase_start=time.monotonic()

    def update(self,**changes):
        with self.lock:
            self.state.update(changes)

    def phase(self,n,title,detail,seconds=0):
        with self.lock:
            self.phase_start=time.monotonic()
            self.state.update(number=n,title=title,detail=detail,group='',duration=seconds)
            if n:self.state['phases'][n]=('běží',0)

    def sample(self,row,values,stamp,waiting):
        self.vag.add(len(self.records)+1,stamp,row)
        with self.lock:
            self.counts[row['g']]+=1
            if not waiting:self.state['main_counts'][row['g']]+=1
            self.state['samples']+=1
            self.state['group']=f"{row['g']:03d}"
            n=self.state['number']
            if n:self.state['phases'][n]=('běží',self.state['phases'][n][1]+1)
            self.state['reading'].update(values)
            self.state['last'][row['g']]=row

    def snapshot(self):
        with self.lock:
            return dict(self.state,reading=self.state['reading'].copy(),last=self.state['last'].copy(),
                        phases=self.state['phases'].copy(),
                        main_counts=self.state['main_counts'].copy(),
                        elapsed=int(time.monotonic()-self.phase_start))

    def cancel(self):
        self.stop.set()
        with self.lock:
            if self.session:self.session.stop.set()

    def save(self,status,description):
        missing=sorted(set(EXPECTED)-{g for r in self.records if not r['waiting']
                                        for g in r['groups']})
        rom_samples=sum(r['rom_samples'] for r in self.records)
        joined=sum(r['usb_joined'] for r in self.records)
        meta=dict(format='FeliciaAuto/1',decoder=TRIP_DECODER,source=self.kind,started=self.started,
                  vag_format=vag4091.FORMAT,planned_groups=EXPECTED,
                  saved=capture.utc(),result=status,detail=description,engine_seen=self.detected,
                  rom_samples=rom_samples,usb_joined=joined,
                  port=self.port,ecu=self.state['ecu'],version=self.version,dtc=self.state['dtc'],
                  samples=sum(self.counts.values()),groups=dict(self.counts),missing=missing,
                  attempts=self.records,events=self.events)
        msg=['FELICIA · '+('UKÁZKA BEZ AUTA' if self.kind=='DEMO' else 'ZÁZNAM K-LINE'),
             description,'Začátek UTC  '+self.started,'ECU  '+meta['ecu'],
             'Čip podle volby obsluhy  '+self.version,'Paměť závad  '+meta['dtc'],'Počet vzorků  '+str(meta['samples']),
             'Z toho podle profilu ROM bez vlastní hlavičky 02  '+str(rom_samples),
             'USB zprávy složené z více čtení  '+str(joined),
             '01 Motor  /  08 Měřené hodnoty  ·  viz '+vag4091.CSV_NAME,
             'Skupiny hlavního měření  '+str(len(EXPECTED)-len(missing))+' / '+str(len(EXPECTED)),
             'Počty ve skupinách včetně čekání na motor']
        msg+=['%03d    %d'%(k,v) for k,v in sorted(self.counts.items())]
        if missing:msg+=['Chybějící skupiny hlavního měření  '+', '.join('%03d'%g for g in missing)]
        msg+=['','Relace  •  výsledek  •  vzorky']
        msg+=[f"{r['profile']:02d}   {r['reason']}   {r['samples']}   {r['name']}" for r in self.records]
        msg+=['','Záznamy vznikaly postupně. Sleduj čas u každého bloku.',
              'Verzi čipu nelze určit z identifikace. 018.4 není absolutní předstih.']
        (self.path/'prehled.txt').write_text('\n'.join(msg)+'\n',encoding='utf-8-sig')
        (self.path/'jizda.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
        temp=self.archive.with_suffix('.zip.tmp')
        vag_path=self.path/vag4091.CSV_NAME
        vag_path.write_bytes(self.vag.data())
        paths=[self.path/'prehled.txt',self.path/'jizda.json',vag_path]
        for run in self.records:
            paths.extend(self.path/run['folder']/f for f in FILES)
        hashes={}
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
            for file in paths:
                if not file.is_file():continue
                rel=file.relative_to(self.path).as_posix()
                data=file.read_bytes()
                hashes[rel]=hashlib.sha256(data).hexdigest()
                z.writestr(rel,data)
            z.writestr('sha256.json',json.dumps(hashes,indent=2))
        with zipfile.ZipFile(temp) as z:
            if z.testzip() is not None or any(hashlib.sha256(z.read(k)).hexdigest()!=v
                                               for k,v in hashes.items()):
                raise OSError('Kontrola archivu selhala.')
            if status=='OK' and (not self.detected or missing or len(hashes)!=3+3*len(self.records)):
                raise OSError('Chybí část měření.')
        os.replace(temp,self.archive)

    def run_one(self,p,secs,run,waiting=False):
        s=BlockSession(self,p,secs,waiting)
        with self.lock:
            if self.stop.is_set():return None
            self.session=s
        s.run(run)
        with self.lock:self.session=None
        self.records.append(dict(folder=s.folder.name,profile=p,name=PROFILES[p][0],waiting=waiting,
                                 samples=s.samples,raw_only=s.raw_count,groups=sorted(s.group_hits),
                                 rom_samples=s.rom_samples,usb_joined=s.usb_joined,
                                 reason=s.reason,detail=s.message,ecu=s.decoder.identity,
                                 dtc=s.decoder.faults,events=list(s.events)))
        if s.motor:self.detected=True
        self.save('INCOMPLETE','Průběžná záloha po posledním dokončeném bloku.')
        if not waiting:
            ok=s.reason=='OK' and not s.raw_count and set(s.group_hits)==set(PROFILES[p][1])
            with self.lock:
                self.state['phases'][self.state['number']]=('uloženo' if ok else 'neúplné',s.samples)
        return s

    def acquire(self,run,gap):
        deadline=time.monotonic()+START_WINDOW
        probe=7
        while not self.stop.is_set():
            left=int(deadline-time.monotonic())
            if left<5:return 'NO_ENGINE','Nepodařilo se potvrdit běh motoru. Uchovej záznam pokusu.'
            self.phase(0,'Čekám na motor','Zapni zapalování a nastartuj. Sleduji otáčky přes K-line.')
            s=self.run_one(probe,min(120,left),run,True)
            if self.stop.is_set() or s is None:return 'STOP','Ukončeno před hlavním měřením.'
            if s.motor and s.reason in ('OK','STOP'): break
            if s.reason=='RX_TIMEOUT' and not s.decoder.identity:
                self.phase(0,'Čekám na zapalování','ECU zatím neodpověděla. Spojení zkusím znovu.')
                self.stop.wait(4 if gap else 0)
                continue
            if s.decoder.match and not s.has_values and probe==7 and s.reason in ('NO_SAMPLES','OK','STOP'):
                probe=8
                self.events.append('005 bez otáček, přechod na 004')
                self.stop.wait(gap)
                continue
            if s.reason in ('OK','STOP'):
                return 'NO_ENGINE','Otáčky běžícího motoru nebyly potvrzeny.'
            return s.reason,s.message
        for n,(p,secs,title) in enumerate(SCHEDULE,1):
            if self.stop.wait(gap):return 'STOP','Záznam ukončen na přání.'
            total=secs*(len(PROFILES[p][1]) if p==2 else 1)
            groups=' / '.join('%03d'%v for v in PROFILES[p][1])
            self.phase(n,title,f'Skupiny {groups} · přibližně {total} s',total)
            s=self.run_one(p,secs,run)
            if self.stop.is_set() or s is None:return 'STOP','Záznam ukončen na přání.'
            if s.stalled:return 'ENGINE_STOP','Motor se zastavil. Dosavadní data jsou uložená.'
            if s.reason not in ('OK','NO_SAMPLES'):
                return s.reason,s.message
        actual={g for r in self.records if not r['waiting'] for g in r['groups']}
        if not actual:return 'NO_SAMPLES','Bez platných měřených hodnot. Přenes i tento ZIP.'
        if set(EXPECTED)-actual:return 'PARTIAL','Část skupin chybí. Dostupná data jsou uložená.'
        if any(r['raw_only'] for r in self.records if not r['waiting']):
            return 'PARTIAL','Některé odpovědi jsou pouze v surovém tvaru. Přenes ZIP.'
        if any(state!='uloženo' for state,count in self.state['phases'].values()):
            return 'PARTIAL','Jedna z částí je neúplná. Přenes ZIP.'
        n=sum(r['rom_samples'] for r in self.records)
        return 'OK','Všechny plánované skupiny obsahují data.'+(f' Podle profilu ROM převedeno {n} vzorků.' if n else '')

    def auto(self):
        self.phase(0,'Čekám na ESP32-C3','Připoj svůj převodník přes USB. Jiná zařízení neotevírám.')
        deadline=time.monotonic()+USB_WINDOW
        while not self.stop.is_set():
            self.port=find_port() or ''
            if self.port:break
            if time.monotonic()>deadline:return 'NO_USB','Převodník se neobjevil. Zkontroluj datový USB kabel.'
            self.stop.wait(.8)
        if self.stop.is_set():return 'STOP','Čekání bylo zrušeno.'
        self.update(port=self.port)
        self.phase(0,'Převodník nalezen','Ověřuji firmware Felicia Log C3.')
        if self.stop.wait(.8):return 'STOP','Čekání bylo zrušeno.'
        # One open handle for this device. Never reopen a port reused by another board.
        with open_adapter(self.port) as serial:
            return self.acquire(lambda s:capture.wire(s,serial),1.6)

    def run(self,runner=None):
        try:
            self.path.mkdir(parents=True,exist_ok=False)
        except OSError as exc:
            self.update(status='FILE_ERROR',title='Nelze založit záznam',detail=str(exc))
            self.done.set()
            return
        try:
            try:
                if self.kind=='DEMO' and not runner:
                    raise ValueError('Chybí zdroj ukázky.')
                if self.kind!='DEMO' and runner:raise ValueError('Simulace se nesmí uložit jako měření.')
                status,detail=runner(self) if runner else self.auto()
            except Exception as exc:
                status,detail='ERROR',str(exc)
            self.save(status,detail)
            complete=status=='OK'
            label='Hotovo' if complete else ('Část dat uložena' if self.state['samples'] else 'Měření se nezdařilo')
            self.update(status=status,title=label,detail=detail,file=str(self.archive),group='',duration=0)
        except Exception as exc:
            self.update(status='FILE_ERROR',title='ZIP není dokončený',
                        detail='Zachovej celou složku. '+str(exc),file=str(self.path))
        finally:self.done.set()
