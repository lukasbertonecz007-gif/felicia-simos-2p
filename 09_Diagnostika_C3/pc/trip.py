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
import road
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
ROAD_RETRIES = 3
RETRYABLE = {'RX_TIMEOUT','NO_SYNC','USB_LOST','USB_TIMEOUT','ACK_TIMEOUT','ECHO_TIMEOUT'}
# No reply at all can mean ignition is still off. Protocol errors are not retried.
EXPECTED = sorted({n for profile, _, _ in SCHEDULE for n in PROFILES[profile][1]})
FILES = ('prenos.txt', 'mereni.csv', 'souhrn.json')
TAGS = {'Otáčky':'rpm', 'Voda':'water', 'Tlak ECU':'map', 'Baterie':'volts',
        'Teplota sání':'air', 'Klapka':'throttle', 'Vstřik':'pulse',
        '018.4 · bajt q':'q','Korekce 1/4':'trim'}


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
        self.id_confirmed=False
        self.first_stamp=None
        self.last_stamp=None
        self.gap_ms=None

    def line(self,line,stamp=None):
        stamp=stamp or capture.utc()
        before=self.samples
        super().line(line,stamp)
        if line.startswith("FL1|BEGIN|"):
            self.begin_seen=True
        if line.startswith('FL1|RX|') and self.decoder.identity:
            self.owner.update(identity=self.decoder.identity.copy())
        if line.startswith('FL1|ID|MATCH'):
            if self.owner.driving:
                identity=tuple(self.decoder.identity)
                if self.owner.confirmed_identity is None:self.owner.confirmed_identity=identity
                if self.owner.confirmed_identity!=identity:
                    raise ValueError('Během jízdy se změnila identifikace ECU. Záznam ukončen.')
            self.id_confirmed=True
            self.owner.update(ecu='047 906 030 N')
        if line.startswith('FL1|DTC|'):
            faults=self.decoder.faults
            self.owner.update(dtc=', '.join(faults) if faults else self.decoder.dtc)
        if self.waiting and not self.samples and self.raw_count>=8:
            self.stop.set()
        if not line.startswith('FL1|RX|') or self.samples==before:
            return
        group=int(line.split('|')[3])
        if not self.begin_seen or not self.id_confirmed or group not in PROFILES[self.profile][1]:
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
        if self.first_stamp is None:
            self.first_stamp=stamp
            self.gap_ms=road.gap_ms(self.owner.last_stamp,stamp)
        self.last_stamp=stamp
        self.owner.sample(row,values,stamp,self.waiting)
        if 'rpm' in values:
            self.has_values=True
            if self.waiting:
                self.rpm_hits=self.rpm_hits+1 if values['rpm']>=400 else 0
                if self.rpm_hits>=2:
                    self.motor=True
                    self.stop.set()  # End only the preliminary KW1281 session.
            elif not self.owner.driving:
                if values['rpm']==0:
                    if self.zero_since is None:self.zero_since=row['ms']
                    elif ((row['ms']-self.zero_since)&0xffffffff)>=3000:
                        self.stalled=True
                        self.stop.set()
                else:self.zero_since=None
        if self.waiting and not self.has_values and self.samples>=8:
            self.stop.set()


class Trip:
    def __init__(self,root,demo=False,version='Neznámá',mode='test'):
        if version not in capture.VERSIONS:raise ValueError('Neznámá volba čipu.')
        if mode not in road.MODES:raise ValueError('Neznámý režim.')
        self.mode=mode
        self.driving=mode in road.PLANS
        self.expected=road.groups(mode) if self.driving else EXPECTED
        self.last_stamp=None
        self.drive_start=None
        self.next_sync=0
        self.interruptions=0
        self.road_files=None
        self.incomplete_channel=False
        self.confirmed_identity=None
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
        self.vag=None if self.driving else vag4091.VagLog(self.kind)
        self.events=[]
        self.counts=Counter()
        self.started=capture.utc()
        self.detected=False
        self.state=dict(title='Příprava záznamu',detail='Ověřuji složku pro data.',
                        elapsed=0,number=0,samples=0,group='',ecu='čekám na spojení',
                        dtc='nečteno',reading={},status='WORK',file='',port='',duration=0,
                        identity=[],last={},phases={},main_counts=Counter(),recording=False,
                        run_seconds=0,interruptions=0)
        self.phase_start=time.monotonic()

    def update(self,**changes):
        with self.lock:
            self.state.update(changes)

    def phase(self,n,title,detail,seconds=0):
        with self.lock:
            self.phase_start=time.monotonic()
            self.state.update(number=n,title=title,detail=detail,group='',duration=seconds,recording=False)
            if self.driving:self.state['reading'].clear()
            if n:self.state['phases'][n]=('běží',0)

    def sample(self,row,values,stamp,waiting):
        (self.road_files or self.vag).add(len(self.records)+1,stamp,row)
        self.last_stamp=stamp
        if self.driving and time.monotonic()>=self.next_sync:
            self.road_files.sync(self.session.streams)
            self.session.summary()
            self.next_sync=time.monotonic()+15
        with self.lock:
            self.counts[row['g']]+=1
            if not waiting:self.state['main_counts'][row['g']]+=1
            if self.driving and not waiting:
                if self.drive_start is None:self.drive_start=time.monotonic()
                if not self.state['recording']:
                    self.state.update(recording=True,title='Nahrávám jízdu',
                        detail='Záznam běží automaticky. Po zaparkování klikni na Zastavit a uložit.')
            self.state['samples']+=1
            self.state['group']=f"{row['g']:03d}"
            n=self.state['number']
            if n:self.state['phases'][n]=('běží',self.state['phases'][n][1]+1)
            self.state['reading'].update(values)
            self.state['last'][row['g']]=row

    def snapshot(self):
        with self.lock:
            if self.drive_start is not None and not self.done.is_set():
                self.state['run_seconds']=int(time.monotonic()-self.drive_start)
            return dict(self.state,reading=self.state['reading'].copy(),last=self.state['last'].copy(),
                        phases=self.state['phases'].copy(),
                        main_counts=self.state['main_counts'].copy(),
                        elapsed=int(time.monotonic()-self.phase_start))

    def cancel(self):
        self.stop.set()
        with self.lock:
            if self.session:self.session.stop.set()

    def save(self,status,description):
        missing=sorted(set(self.expected)-{g for r in self.records if not r['waiting']
                                        for g in r['groups']})
        rom_samples=sum(r['rom_samples'] for r in self.records)
        joined=sum(r['usb_joined'] for r in self.records)
        meta=dict(format='FeliciaAuto/1',decoder=TRIP_DECODER,source=self.kind,started=self.started,
                  vag_format=vag4091.FORMAT,planned_groups=self.expected,
                  saved=capture.utc(),result=status,detail=description,engine_seen=self.detected,
                  rom_samples=rom_samples,usb_joined=joined,
                  port=self.port,ecu=self.state['ecu'],version=self.version,dtc=self.state['dtc'],
                  samples=sum(self.counts.values()),groups=dict(self.counts),missing=missing,
                  attempts=self.records,events=self.events)
        if self.driving:
            meta.update(road_format=road.FORMAT,road_mode=self.mode,
                        interruptions=self.interruptions,user_stop=self.stop.is_set())
        timing=self.road_files and self.road_files.timing
        if timing:
            meta.update(timing_format=road.TIMING_FORMAT,timing_valid=timing.valid,
                        timing_unknown=timing.unknown,mechanical_tdc=None,spark_btdc=None)
        msg=['FELICIA · '+('UKÁZKA BEZ AUTA' if self.kind=='DEMO' else 'ZÁZNAM K-LINE'),
             description,'Začátek UTC  '+self.started,'ECU  '+meta['ecu'],
             'Čip podle volby obsluhy  '+self.version,'Paměť závad  '+meta['dtc'],'Počet vzorků  '+str(meta['samples']),
             'Z toho podle profilu ROM bez vlastní hlavičky 02  '+str(rom_samples),
             'USB zprávy složené z více čtení  '+str(joined),
             '01 Motor  /  08 Měřené hodnoty  ·  viz '+vag4091.CSV_NAME,
             'Skupiny hlavního měření  '+str(len(self.expected)-len(missing))+' / '+str(len(self.expected)),
             'Počty ve skupinách včetně čekání na motor']
        msg+=['%03d    %d'%(k,v) for k,v in sorted(self.counts.items())]
        if missing:msg+=['Chybějící skupiny hlavního měření  '+', '.join('%03d'%g for g in missing)]
        msg+=['','Relace  •  výsledek  •  vzorky']
        msg+=[f"{r['profile']:02d}   {r['reason']}   {r['samples']}   {r['name']}" for r in self.records]
        msg+=['','Záznamy vznikaly postupně. Sleduj čas u každého bloku.',
              'Verzi čipu nelze určit z identifikace. 018.4 není absolutní předstih.']
        if self.driving:
            msg[1:1]=[road.MODES[self.mode],'Časový průběh je v '+road.CSV_NAME,
                     'Relace s výpadkem spojení  '+str(self.interruptions)]
            if timing:
                msg+=['',road.TIMING_NAME+f'  ·  E2C5 určeno jako interval u {timing.valid} vzorků, bez převodu {timing.unknown}.',
                      'Časy ESP patří odpovědím ECU. Signály G28, mechanická HÚ a jiskra ve sběru chybí.']
            msg+=['','Mezery mezi relacemi podle času PC, od posledního po první vzorek']
            msg+=[f"{i}. relace   {r['gap_ms']} ms   {r['first_utc']}" for i,r in enumerate(self.records,1)
                  if r['gap_ms'] is not None]
        for name,value,encoding in [('prehled.txt','\n'.join(msg)+'\n','utf-8-sig'),
                                    ('jizda.json',json.dumps(meta,ensure_ascii=False,indent=2),'utf-8')]:
            file=self.path/name
            temp=file.with_suffix('.tmp')
            temp.write_text(value,encoding=encoding)
            os.replace(temp,file)
        if self.driving and status=='INCOMPLETE':
            return  # session files are already durable, avoid recompressing the whole drive
        temp=self.archive.with_suffix('.zip.tmp')
        vag_path=self.path/vag4091.CSV_NAME
        if not self.driving:vag_path.write_bytes(self.vag.data())
        elif not self.road_files:raise OSError('Nepodařilo se vytvořit soubory jízdy.')
        paths=[self.path/'prehled.txt',self.path/'jizda.json',vag_path]
        if self.driving:paths.append(self.path/road.CSV_NAME)
        if timing:paths.append(self.path/road.TIMING_NAME)
        for run in self.records:
            paths.extend(self.path/run['folder']/f for f in FILES)
        hashes={}
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
            for file in paths:
                if not file.is_file():
                    if self.driving:raise OSError('Chybí soubor jízdy '+file.name)
                    continue
                rel=file.relative_to(self.path).as_posix()
                with file.open('rb') as src:hashes[rel]=hashlib.file_digest(src,'sha256').hexdigest()
                z.write(file,rel)
            z.writestr('sha256.json',json.dumps(hashes,indent=2))
        with zipfile.ZipFile(temp) as z:
            for name,expected in hashes.items():
                with z.open(name) as src:
                    if hashlib.file_digest(src,'sha256').hexdigest()!=expected:
                        raise OSError('Kontrola archivu selhala.')
            if status=='OK' and (not self.detected or (missing and not self.driving)
                                 or len(hashes)!=len(paths) or not self.state['main_counts']):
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
        if self.driving:
            self.records[-1].update(first_utc=s.first_stamp,last_utc=s.last_stamp,gap_ms=s.gap_ms,
                                    requested_seconds=secs,port=s.port)
            self.road_files.sync()
        if s.motor:self.detected=True
        self.save('INCOMPLETE','Průběžná záloha po posledním dokončeném bloku.')
        if not waiting and not self.driving:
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
        if self.driving:return self.drive(run,gap)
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

    def drive(self,run,gap):
        plan=road.PLANS[self.mode]
        index=retries=0
        while not self.stop.wait(gap):
            p,seconds=plan[index%len(plan)]
            self.phase(index+1,'Navazuji další měření' if index or retries else 'Připojuji měření jízdy',
                       PROFILES[p][0]+' · kontroluji identifikaci ECU.',seconds)
            s=self.run_one(p,seconds,run)
            if s is None:break
            if s.reason in RETRYABLE:
                self.interruptions+=1
                self.update(interruptions=self.interruptions)
                self.events.append(f'Relace {len(self.records)} · {s.reason}')
                if self.stop.is_set():break
                retries=1 if s.samples else retries+1
                if retries>ROAD_RETRIES:
                    return 'LOST','Spojení se neobnovilo. Dosavadní data zůstala uložená.'
                self.phase(index+1,'Obnovuji spojení',f'{s.message} Pokus {retries} z {ROAD_RETRIES}.')
                self.stop.wait(4 if gap else 0)
                continue
            if s.reason not in ('STOP','OK'):return s.reason,s.message
            missing=set(PROFILES[p][1])-set(s.group_hits)
            if missing and (s.reason=='OK' or s.samples>=len(PROFILES[p][1])):
                self.incomplete_channel=True
                self.events.append(f'Relace {len(self.records)} · chybí skupiny {sorted(missing)}')
            if self.stop.is_set():break
            if s.reason=='STOP':return 'STOP','Převodník ukončil měření předčasně.'
            retries=0
            index+=1
        if not self.state['main_counts']:
            return 'STOP','Ukončeno před první hodnotou jízdy.'
        if self.interruptions or self.incomplete_channel or any(r['raw_only'] for r in self.records if not r['waiting']):
            return 'PARTIAL','Jízda uložena s výpadkem nebo neúplným převodem. Přenes celý ZIP.'
        if self.kind=='DEMO':return 'OK','Ukázka dokončena. Soubor UKAZKA obsahuje pouze simulovaná data.'
        return 'OK','Jízda uložena. Přenes jeden ZIP na hlavní počítač.'

    def road_link(self):
        # A lost USB handle is never reused. On recovery re-check VID/PID,
        # the serial number, FL1 and the full ECU identification.
        import serial
        link=None
        def close():
            nonlocal link
            if link is not None:
                old,link=link,None
                try:old.close()
                except OSError:pass
        def connect(s):
            nonlocal link
            if link is None:
                name=find_port()
                if not name:return 'USB_LOST'
                try:link=open_adapter(name)
                except serial.SerialException:return 'USB_LOST'
                self.port=s.port=name
                self.update(port=name)
                if s.stop.wait(.8):return 'STOP'
            try:return capture.wire(s,link)
            except (serial.SerialException,TimeoutError):
                close()
                return 'USB_LOST'
        try:
            return self.acquire(connect,1.6)
        finally:
            close()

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
        if self.driving:return self.road_link()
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
                if self.driving:self.road_files=road.RoadFiles(self.path,self.kind,18 in self.expected)
                with road.stay_awake(self.driving and not runner) as awake:
                    if self.driving and not runner and not awake:
                        self.events.append('Windows nepotvrdily blokování automatického uspání.')
                    status,detail=runner(self) if runner else self.auto()
            except Exception as exc:
                status,detail='ERROR',str(exc)
            finally:
                if self.road_files:self.road_files.close()
            if self.driving:
                self.update(recording=False,title='Ukládám jízdu',detail='Ověřuji výsledný ZIP.')
            self.save(status,detail)
            complete=status=='OK'
            label='Hotovo' if complete else ('Část dat uložena' if self.state['samples'] else 'Měření se nezdařilo')
            self.update(status=status,title=label,detail=detail,file=str(self.archive),group='',duration=0,
                        run_seconds=int(time.monotonic()-self.drive_start) if self.drive_start else 0)
        except Exception as exc:
            self.update(status='FILE_ERROR',title='ZIP není dokončený',
                        detail='Zachovej celou složku. '+str(exc),file=str(self.path))
        finally:self.done.set()
