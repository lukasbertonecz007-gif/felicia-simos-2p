"""Strict USB packet and Simos measurement decode. No serial I/O."""
import json
import re
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
if getattr(sys, 'frozen', False):
    PROFILE=HERE/'profil_4091cz.json'
else:
    ROOT=HERE.parents[1]
    sys.path.insert(0,str(ROOT/'04_Skripty'))
    PROFILE=ROOT/'03_Analyzy/RE_2026-12-16/profil_4091cz.json'
from simos_4091_decode import convert, command_range

DEFS=json.loads(PROFILE.read_text(encoding="utf-8"))
PROFILES={
 0:("Pouze identifikace",[]),1:("Identifikace a závady",[]),
 2:("První záznam · volnoběh",[5,4,7,11,12]),
 3:("Zatížení a vstřik",[4,7]),4:("Regulace klepání",[15,16]),
 5:("Lambda a adaptace",[11,12]),6:("Časování · diagnostické pole",[18]),
 7:("Teploty a napětí",[5]),8:("Otáčky a vstřik",[4]),9:("Klapka a stav",[7]),
 10:("Signál snímače klepání",[17]),11:("Úhel klapky a pohon",[3]),
 12:("Voda a lambda",[1])}
ALLOWED=set(sum([g for _,g in PROFILES.values()],[]))
NAMES={
 1:['Otáčky','Voda','Sonda','Podmínky'],
 3:['Otáčky','Tlak ECU','Klapka','Střída pohonu'],
 4:['Otáčky','Tlak ECU','Vstřik','Pole 4'],
 5:['Otáčky','Baterie','Voda','Teplota sání'],
 7:['Klapka','Adaptace E0AC','Adaptace E0AE','Provozní stav'],
 11:['Vstřik','Adaptace volnoběhu','Adaptace při zátěži','Stav ventilu'],
 12:['Otáčky','Tlak ECU','Regulace lambda','Napětí sondy'],
 15:['Otáčky','Tlak ECU','Korekce 1/4 · A','Korekce 2/3 · A'],
 16:['Otáčky','Tlak ECU','Korekce 2/3 · B','Korekce 1/4 · B'],
 17:['Signál 1','Signál 2','Signál 3','Signál 4'],
 18:['Otáčky','Tlak ECU','Korekce 1/4','018.4 · bajt q']}
assert set(NAMES)==ALLOWED
READY="FL1|READY|1.0|4|5|9600"
TRIP_DECODER="Simos2P-chain-1"
def spec(g):
    return DEFS["groups"][f"{g:03d}"]["fields"]

def header(g):
    return bytes(x for f in spec(g) for x in
                 (int(f["type"],16), f["parameter"],len(f["nodes"]),*f["nodes"]))

def frame(t,g,seq,kind,payload):
    return f'FL1|RX|{t}|{g}|{seq}|{kind:02X}|{payload.hex().upper()}'

def read_frame(line):
    m=re.fullmatch(r'FL1\|RX\|([0-9]{1,10})\|([0-9]{1,3})\|([0-9]{1,3})\|([0-9A-F]{2})\|([0-9A-F]{0,192})',line)
    if not m: raise ValueError('Formát USB rámce')
    t,g,seq=map(int,m.groups()[:3])
    if t>0xffffffff or seq>255 or (g and g not in ALLOWED): raise ValueError('Rozsah rámce')
    return t,g,seq,int(m[4],16),bytes.fromhex(m[5])

def scalar(g,i,b):
    f=spec(g)[i]
    typ=f["type"]; a=f["parameter"]; rule=DEFS["types"][typ]
    value=convert(rule,a,b,f['nodes'])
    unit=rule['unit']
    if typ=="98": value,unit=b/2,"kPa"
    if typ=="80": unit="ot/min"
    if typ=="97": unit="korekce"
    if typ=="8F":
        value,unit=b,'q'
    if (g,i)==(4,3): value,unit=b,'raw'
    if isinstance(value,float): value=round(value,6)
    return dict(name=NAMES[g][i],v=value,u=unit,b=b)

def standard(g,i,f,a,b):
    # Normalized E7. Decode a known standard formula only with an appropriate field.
    # No pressure guess from the generic air-mass field.
    name=NAMES[g][i]
    p=a*b
    v,u=b,"raw"
    if f==1 and name=="Otáčky": v,u=round(p*.2,2),'ot/min'
    elif f==3 and name=="Klapka": v,u=round(p*.002,3),'°'
    elif f==5 and name in ('Teplota sání','Voda'): v,u=round((b-100)*a/10,3),'°C'
    elif f in (6,21) and name in ('Baterie','Sonda','Napětí sondy'): v,u=p/1000,'V'
    elif f in (15,22) and name=="Vstřik": v,u=p/100,'ms'
    elif f==16 and (g,i)==(7,3): v,u=format(b&15,'04b'),''
    elif f==18 and name=="Tlak ECU": v,u=round(p*.004,4),'kPa'
    elif f==20 and name=="Regulace lambda": v,u=round((b-128)*a/128,3),'%'
    elif f==9 and g in (15,16) and i>=2: v,u=round((b-127)*.02*a,3),'°'
    return dict(name=name if u!='raw' else f'Pole {i+1} · typ {f:02X}',v=v,u=u,b=b)

class DescriptorChain:
    """Conservative exception for the C3 1.0 multi-group schedules.

    19540 reads the current group. Once E40B is 7, 1981A/19848 select
    the F4 value routine without sending another 02. The C3 tags each RX
    with the requested group. Never apply the first group's units to it.
    """
    def __init__(self,profile):
        self.profile=profile
        self.groups=PROFILES[profile][1]
        self.seq=1
        self.ids=0
        self.acked=False
        self.anchor=False
        self.position=-1
        self.version=''

    def accept(self,g,seq,kind,buf):
        if seq!=self.seq:return False
        self.seq=(seq+2)&255
        if self.ids<4:
            ids=((b'047906030N  ',),(b'SIMOS 2P    ',),
                 (b'       7014',b'       7016'),(bytes(5),))
            if g or kind!=0xF6 or buf not in ids[self.ids]:return False
            if self.ids==2:self.version=buf[-4:].decode('ascii')
            self.ids+=1
            return True
        if not g:
            if self.anchor:return False
            if kind==9 and not buf:
                self.acked=True
                return True
            return self.acked and self.profile==2 and kind==0xFC and bool(buf) and len(buf)%3==0
        if not self.acked or g not in self.groups:return False
        i=self.groups.index(g)
        if kind==2:
            if buf!=header(g) or (not self.anchor and i!=0):return False
            self.anchor=True
            return True
        if not self.anchor or kind!=0xF4 or len(buf)!=4:return False
        if self.profile==2:
            # One continuous block per group, in order.
            if i<self.position or i>self.position+1:return False
        elif i!=(self.position+1)%len(self.groups):return False
        self.position=i
        return True


class Decoder:
    def __init__(self,profile=None):
        self.headers={}
        self.chain=DescriptorChain(profile) if profile in (2,3,4,5) else None
        self.trip=profile is not None
        self.identity=[]
        self.match=False
        self.faults=[]
        self.dtc='nečteno'

    def process(self,line):
        try:t,g,seq,kind,buf=read_frame(line)
        except ValueError:
            self.chain=None
            raise
        if self.chain and not self.chain.accept(g,seq,kind,buf):
            self.chain=None  # No inference after a gap, refusal or conflict.
        r=dict(ms=t,g=g,seq=seq,type=f"{kind:02X}",raw=buf.hex(' ').upper(),
               status="RAW",fields=[],note='')
        def outcome(status,note=''):
            r.update(status=status,note=note)
            return r
        if not g:
            if kind==0xF6:
                msg=''.join(chr(x&127) if 32<=x&127<127 else ' ' for x in buf).strip()
                self.identity.append(msg)
                self.match='047906030N' in re.sub('[^0-9A-Z]','',''.join(self.identity).upper())
                return outcome('ID',msg)
            if kind==0xFC:
                if not self.match or not buf or len(buf)%3: return outcome("RAW","Neověřená odpověď závad")
                for i in range(0,len(buf),3):
                    fault=int.from_bytes(buf[i:i+2],'big')
                    if fault==65535:
                        if not self.faults and buf[i+2]==0x88: self.dtc="bez závad"
                        continue
                    self.faults.append(f"{fault:05d} / {buf[i+2]:02X}")
                    self.dtc='nález'
                return outcome('DTC',', '.join(self.faults) or self.dtc)
            return outcome("ACK" if kind==9 else "RAW")
        if not self.match: return outcome('RAW','Neověřené číslo ECU')
        if kind in (9,10):
            self.headers.pop(g,None)
            return outcome("SKIP","Prázdná nebo odmítnutá skupina")
        if kind==2:
            self.headers[g]=buf
            if buf!=header(g): return outcome("RAW","Jiná hlavička 02, převod vypnut")
            return outcome("HEADER")
        if kind==0xF4:
            if len(buf)!=4:return outcome('RAW','Neobvyklá délka F4')
            if self.headers.get(g)==header(g):
                r['basis']='02'
            elif self.chain and g not in self.headers and self.chain.position>0:
                r['basis']='ROM'
                r['note']=f'Profil ROM {self.chain.version} · bez vlastní hlavičky 02'
            else:return outcome('RAW','F4 bez shodné hlavičky 02')
            r['fields']=[scalar(g,i,b) for i,b in enumerate(buf)]
            if self.trip and g==11:
                # 19B80 XORs E1C2 with 8000h before returning the high byte.
                # The generic display formula isn't the fuel multiplier.
                r['fields'][1]['name']='Velikost adaptace volnoběhu'
                r['fields'][2]=dict(name='Adaptace zátěže · bajt',v=buf[2],u='raw',b=buf[2])
        elif kind==0xE7:
            self.headers.pop(g,None)
            r['basis']='E7'
            if len(buf)!=12:return outcome('RAW','Neobvyklá délka E7')
            r['fields']=[standard(g,i,*buf[3*i:3*i+3]) for i in range(4)]
            if any(f['u']=='raw' for f in r['fields']): r['note']='E7 obsahuje nepřevedená pole'
        else:return outcome('RAW','Neznámý typ odpovědi')
        if g==7 and r['fields'][3]['v']=='0001':
            r['note']=' · '.join(filter(None,[r['note'],'Plná zátěž']))
        if g==18 and kind==0xF4:
            limits=command_range(buf[3])
            r['note']=('E2C5 v rozsahu %d až %d'%tuple(limits) if limits else 'q mimo model')+' · bez reference HÚ'
        return outcome("SAMPLE",r['note'])

def example(g,i):
    # Fixed synthetic sensor values at warm idle plus a correlated low-load wave.
    n=25+(i%17 if g in (4,7,15,16,18) else i%2)
    p=74+(i%17)*2
    return bytes({1:[n,172,140 if i%2 else 21,0],3:[n,p,10,110],
        4:[n,p,21+i%10,0],5:[n,136,172,105+i%4],7:[10+i%17,128,128,2],
        11:[21,0,128,0],12:[n,p,128+i%5,140 if i%2 else 21],
        15:[n,p,128,128],16:[n,p,128,128],17:[12,13,12,12],18:[n,p,128,33]}[g])
