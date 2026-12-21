"""Local acquisition. Each record belongs to just one KW1281 response."""
import bisect
import csv
from collections import deque
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import sys
import threading
import time

from metrics import ALLOWED,Decoder,PROFILES,READY,HERE,example,frame,header

CAL=json.loads((HERE/'mapy.json').read_text(encoding="utf-8"))
VERSIONS=('Neznámá','Série','V1','V2','V3','Jiná')
ERRORS={
 'RX_TIMEOUT':'Časový limit při čekání na odpověď ECU.',
 'NO_SYNC':'Chybí synchronizace 55. Zkontroluj zapalování a zapojení.',
 'NOT_KW1281':'Nečekaná odpověď na inicializaci KW1281.',
 'ECHO_MISMATCH':'Nesouhlasí vlastní echo K-line.',
 'ECHO_TIMEOUT':'K-line nevrátila vlastní echo.',
 'ACK_TIMEOUT':'Jednotka nepotvrdila odeslaný bajt.',
 'ACK_MISMATCH':'Nesouhlasí potvrzení bajtu.',
 'COUNTER':'Nesouhlasí pořadí bloků. Relace byla ukončena.',
 'USB_TIMEOUT':'Chybí potvrzování z počítače.',
 'USB_LOST':'Spojení s ESP přes USB vypadlo.',
 'OTHER_ECU':'Číslo 047906030N nepotvrzeno. Uložena pouze identifikace.',
 'HEADER_REPEAT':'Dvakrát přišla hlavička bez hodnot.',
 'OK':'Záznam dokončen.', 'STOP':'Záznam zastaven.',
 'DEMO':'Ukázka dokončena. Bez spojení s autem.',
 'REPLAY':'Záznam přehrán ze souboru.'}

def utc():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')

def index(x,axis):
    return min(len(axis)-1,max(0,bisect.bisect_right(axis,x)-1))

def mix(x,axis,values):
    i=index(x,axis)
    if i+1==len(axis) or x<=axis[i]: return values[i]
    dy=values[i+1]-values[i]
    return values[i]+(1 if dy>=0 else -1)*(abs(dy)*(x-axis[i])//(axis[i+1]-axis[i]))

def locate(n,mp):
    loc={'rpm':n,'pressure':mp/2}
    for key in ('11EAC','111BA'):
        m=CAL[key]
        a,b=m['axes']
        r,c=index(n,a),index(mp,b)
        active=[(i,j) for i in [r]+([r+1] if a[r]<n<a[-1] else [])
                      for j in [c]+([c+1] if b[c]<mp<b[-1] else [])]
        result={'cells':active,'clamped':not(a[0]<=n<=a[-1] and b[0]<=mp<=b[-1])}
        for v in ('serie','V3'):
            vals=m[v]
            result[v]=mix(n,a,[mix(mp,b,vals[k:k+16]) for k in range(0,256,16)])
        loc[key]=result
    return loc

def ports():
    from serial.tools.list_ports import comports
    return [{'port':p.device,'name':p.description} for p in comports()
            if re.fullmatch('COM[1-9][0-9]{0,3}',p.device,re.I)]

def log_root():
    return (Path(sys.executable).parent if getattr(sys,'frozen',False) else HERE.parent)/'Zaznamy'

def cell(x):
    if isinstance(x,float):return f'{x:.6f}'.rstrip('0').rstrip('.').replace('.',',')
    if isinstance(x,str) and x.lstrip().startswith(('=','+','-','@')):return "'"+x
    return x

class Session:
    def __init__(self,root,kind,profile,version,port,seconds):
        self.lock=threading.RLock()
        self.stop=threading.Event()
        self.done=threading.Event()
        self.kind=kind
        self.profile=profile
        self.version=version if kind=='AUTO' else kind
        self.port=port
        self.seconds=seconds
        self.folder=Path(root)/(kind+'_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        self.decoder=Decoder()
        self.message="Příprava"
        self.last={}
        self.samples=0
        self.raw_count=0
        self.rom_samples=0
        self.usb_joined=0
        self.events=deque(maxlen=18)
        self.sparkline={}
        self.location=None
        self.reason=''
        self.started=utc()
        self.end_code=None
        self.since=time.monotonic()
        self.lines=0
        self.streams=[]

    def begin(self):
        self.folder.mkdir(parents=True,exist_ok=False)
        self.raw=(self.folder/'prenos.txt').open('x',encoding='utf-8',buffering=1)
        self.streams.append(self.raw)
        self.output=(self.folder/'mereni.csv').open('x',encoding='utf-8-sig',newline='')
        self.streams.append(self.output)
        self.csv=csv.writer(self.output,delimiter=';')
        self.csv.writerow(['cas_utc','ms_esp','zdroj','kalibrace','skupina','poradi','typ_hex','payload_hex',
                           'stav','poznamka']+
              [f'{s}_{i}' for i in range(1,5) for s in ('pole','hodnota','jednotka','B_raw')]+
              ['11EAC_serie_raw','11EAC_V3_raw','111BA_raw'])
        self.output.flush()
        self.message='Čekám na potvrzení převodníku.' if self.kind=='AUTO' else 'Bez připojení k autu'
        self.summary()

    def summary(self):
        info=dict(source=self.kind,version=self.version,started_utc=self.started,profile=self.profile,
                  profile_name=PROFILES[self.profile][0],port=self.port,seconds=self.seconds,
                  ecu=self.decoder.identity,id_matches=self.decoder.match,dtc_status=self.decoder.dtc,
                  dtc=self.decoder.faults,samples=self.samples,raw_only=self.raw_count,
                  rom_samples=self.rom_samples,usb_joined=self.usb_joined,
                  result=self.reason or 'INCOMPLETE',message=self.message,events=list(self.events),
                  ended_utc=utc() if self.reason else None,reference_hashes=CAL['hashes'])
        (self.folder/'souhrn.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')

    def snapshot(self):
        with self.lock:
            return dict(running=not self.done.is_set(),source=self.kind,folder=str(self.folder),port=self.port,
                        profile=self.profile,version=self.version,identity=list(self.decoder.identity),match=self.decoder.match,
                        faults=list(self.decoder.faults),dtc=self.decoder.dtc,message=self.message,reason=self.reason,
                        samples=self.samples,raw=self.raw_count,events=list(self.events),groups=list(self.last.values()),
                        graph={k:list(s) for k,s in self.sparkline.items()},location=self.location,
                        elapsed=round(time.monotonic()-self.since,1) if not self.done.is_set() else self.elapsed)

    def line(self,line,stamp=None):
        with self.lock:
            stamp=stamp or utc()
            self.raw.write(stamp+'\t'+line+'\n')
            self.lines+=1
            if line.startswith("FL1|RX|"):
                if self.end_code is not None:raise ValueError('Data za koncem relace.')
                try:r=self.decoder.process(line)
                except ValueError as exc:
                    self.events.append(str(exc));self.raw_count+=1
                    return
                loc=None
                g=r['g']
                if r['status']=='SAMPLE':
                    self.samples+=1
                    self.rom_samples+=int(r.get('basis')=='ROM')
                    self.last[g]=r
                    self.message=f'Měření · skupina {g:03d}'
                    f=r['fields']
                    if (r['type']=='F4' and f[0]['u']=='ot/min' and f[1]['u']=='kPa'
                            and f[0]['v']>0 and r['raw']):
                        loc=locate(f[0]['v'],f[1]['b'])
                        self.location=dict(**loc,group=g,ms=r['ms'])
                    elif f[0]['u']=='ot/min' and (f[0]['v']==0 or r['type']=='E7'):
                        self.location=None
                    for i,m in enumerate(f):
                        if isinstance(m['v'],(float,int)) and m['u']!='raw':
                            self.sparkline.setdefault(f'{g:03d}.{i+1}',deque(maxlen=160)).append([r['ms'],m['v']])
                elif r['status'] in ('SKIP','RAW'):
                    self.raw_count+=int(r['status']=='RAW')
                    self.events.append(f"{g:03d} • {r['note'] or r['type']}")
                    self.last.pop(g,None)
                    if self.location and self.location['group']==g:self.location=None
                data=[stamp,r['ms'],self.kind,self.version,f"{g:03d}",r['seq'],r['type'],r['raw'],r['status'],r['note']]
                for m in r['fields']:data.extend([m['name'],m['v'],m['u'],m['b']])
                data+=['']*(26-len(data))
                data+=([loc['11EAC']['serie'],loc['11EAC']['V3'],loc['111BA']['serie']] if loc else ['','',''])
                self.csv.writerow([cell(x) for x in data])
                self.output.flush()
            elif line.startswith('FL1|END|'):
                self.end_code=line.split('|')[-1]
            elif line.startswith('FL1|ID|'):
                if (line.endswith('|MATCH')) != self.decoder.match:
                    raise ValueError('Nesoulad identifikace adaptéru a PC.')
                self.message='Simos 047906030N' if self.decoder.match else 'Jiné číslo ECU'
            elif line.startswith('FL1|DTC|'):
                if line.endswith('REFUSED'):self.decoder.dtc='odmítnuto'
                elif self.decoder.dtc=='nečteno':self.decoder.dtc='bez platného bloku'
            elif line.startswith('FL1|BEGIN|'):
                start=re.fullmatch(r'FL1\|BEGIN\|([0-9]{1,2})\|([0-9]{1,3})',line)
                if not start or int(start[1]) not in PROFILES or not 5<=int(start[2])<=600:
                    raise ValueError('Chybná hlavička relace.')
                if self.kind=='REPLAY':
                    self.profile,self.seconds=int(start[1]),int(start[2])
                elif self.profile!=int(start[1]) or self.seconds!=int(start[2]):
                    raise ValueError('Převodník potvrdil jiný profil nebo délku.')
                self.message='Inicializace motorové jednotky 01'
            elif line.startswith(('FL1|SKIP','FL1|WARN')):self.events.append(line)

    def finish(self,reason,detail=''):
        with self.lock:
            if reason=='OK' and self.profile>=2 and not self.samples:reason='NO_SAMPLES'
            if reason=='OK' and not self.decoder.match:reason='OTHER_ECU'
            self.reason=reason
            self.message=detail or ERRORS.get(reason,'Bez dekódovaných vzorků. Zkontroluj přenos.' if reason=='NO_SAMPLES' else 'Ukončeno · '+reason)
            self.elapsed=round(time.monotonic()-self.since,1)
            try:
                for f in self.streams:f.close()
                if self.streams:self.summary()
            except OSError as exc:
                self.reason='FILE_ERROR';self.message='Chyba uložení · '+str(exc)
            finally:self.done.set()

    def run(self,fn):
        try:
            self.begin()
            result=fn(self)
            self.finish(result)
        except Exception as exc:
            self.finish('ERROR',str(exc))

def wire(session,port):
    """Only call with a manually selected enumerated port or an offline test double."""
    pending=bytearray()
    def send(msg):
        data=(msg+'\n').encode('ascii')
        if port.write(data)!=len(data): raise OSError('Neúplný zápis do USB.')
    def read():
        # pySerial's timeout is for the whole read_until call. It may expire
        # even mid-line. Keep the fragment local to this session and return
        # control to the heartbeat, cancellation and inactivity deadlines.
        part=port.read_until(b'\n',256-len(pending))
        if not part:return ''
        joined=bool(pending)
        pending.extend(part)
        if not pending.endswith(b'\n'):
            if len(pending)>=256:raise OSError('USB zpráva překročila limit 256 bajtů.')
            return ''
        raw=bytes(pending)
        pending.clear()
        if b'FL1|' in raw[1:] or b'\n' in raw[:-1]:
            raise OSError('V USB přenosu chybí hranice zpráv.')
        if joined:session.usb_joined+=1
        return raw.decode('ascii','replace').strip()
    started=time.monotonic()
    next_query=0
    while time.monotonic()-started<7:
        if session.stop.is_set():return 'STOP'
        if time.monotonic()>=next_query:
            send('?');next_query=time.monotonic()+1.2
        line=read()
        if line==READY:break
        if 'V0.5.0' in line or 'APP_BOOT' in line:
            raise OSError('Původní firmware. Tento záznamník vyžaduje FeliciaLogC3.ino.')
    else: raise OSError('Převodník nepotvrdil FL1. Ověř port, USB CDC a firmware FeliciaLogC3.')
    session.line(READY)
    if session.stop.is_set():return 'STOP'
    send(f'R{session.profile}:{session.seconds}')
    next_ping=last=time.monotonic()
    stopping=None
    try:
        while True:
            now=time.monotonic()
            if session.stop.is_set() and stopping is None:
                send('!');stopping=now
            if stopping and now-stopping>9: raise TimeoutError('ESP nepotvrdilo zastavení.')
            if now-last>12:
                if pending:raise TimeoutError(f'Za 12 s nepřišel konec USB zprávy ({len(pending)} bajtů).')
                raise TimeoutError('Žádná odpověď ESP po 12 s.')
            if not stopping and now>=next_ping:
                send('+');next_ping=now+0.9
            line=read()
            if not line.startswith('FL1|'):continue
            last=time.monotonic()
            session.line(line)
            if session.end_code:return session.end_code
    finally:
        if not session.end_code and stopping is None:
            try:send('!')
            except Exception:pass

def live(s):
    import serial
    if s.port not in {p['port'] for p in ports()}:raise ValueError('Port není dostupný.')
    with serial.Serial(port=None,baudrate=115200,timeout=.22,write_timeout=.7) as port:
        port.dtr=True
        port.rts=False
        port.port=s.port
        port.open()
        return wire(s,port)

def replay(s,path):
    with Path(path).open('r',encoding='utf-8-sig') as file:
        for line in file:
            prefix,sep,body=line.rstrip('\r\n').partition('\t')
            if not sep:body=prefix
            if body.startswith('FL1|'):s.line(body,prefix if sep else None)
    if not s.lines: raise ValueError('Chybí záznam FL1.')
    return 'REPLAY' if s.end_code in ('OK','DEMO','STOP') else s.end_code or 'INCOMPLETE'

def demo(s,fast=False):
    s.line(f'FL1|BEGIN|{s.profile}|{s.seconds}')
    s.line(frame(100,0,1,0xF6,b"047 906 030 N  SIMOS 2P  DEMO"))
    s.line("FL1|ID|MATCH")
    s.line(frame(190,0,3,0xFC,bytes.fromhex('FFFF88')))
    s.line("FL1|DTC|DONE")
    groups=PROFILES[s.profile][1] if s.profile!=2 else [5,4,7,11,12,15,16]
    seq=5;mt=200
    if s.profile<2:groups=[5,4,7]
    for g in groups:
        s.line(frame(mt,g,seq,2,header(g)));seq=(seq+2)%256;mt+=65
    for i in range(40):
        for g in groups:
            if s.stop.is_set():
                s.line('FL1|END|STOP')
                return 'STOP'
            s.line(frame(mt,g,seq,0xF4,example(g,i)));seq=(seq+2)%256;mt+=95
            if not fast:s.stop.wait(0.095)
    s.line('FL1|END|DEMO')
    return 'DEMO'
