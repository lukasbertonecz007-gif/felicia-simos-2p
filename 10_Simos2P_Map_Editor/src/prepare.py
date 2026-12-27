"""Assemble only the published catalogue and explicitly pinned distribution images."""
import json, sys, base64, hashlib, math
from pathlib import Path
from PIL import Image, ImageDraw

APP=Path(__file__).resolve().parents[1]
OUT=APP/'build'
ROOT=APP.parent
sys.path.insert(0,str(ROOT/'04_Skripty'))
from overit_adaptace_7016 import sources
from build_5wp4326_wot_fuel_v1 import verify_crc,stored_crc

def compact(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('</','<\\/')
def sha(b):
    return hashlib.sha256(b).hexdigest()

if not __debug__:
    raise RuntimeError("Run with asserts")
OUT.mkdir(exist_ok=True)
broken,(stock,ac,tun,v3)=sources()
v5=(ROOT/'07_Testy_programatoru/5WP4326_V5_MAP95/5WP4326_7014_V5_MAP95_TEST.BIN').read_bytes()
assert sha(v5)=='f4d9cb52e3753b58c76b901d8e81278a79e8257649facc6c0eb7d9f58231fc08'
refs={'7014':stock,'7016':ac,'V3':v3,'V5':v5,'50.TUN':tun}
expected={
    '7014':'c852f0d413a6c8b5bdb2dda33b7c1fd7010ce78a486fbec67e8ca70bec179fa7',
    '7016':'5016ee83ee804a98d2bba5feab3d0c9e0c6f65e5fae411e61bfeb1291b278056',
    'V3':'bfc9ea9e417cdd61b6a832918dbfc59bde6d7d86f999e017cb54512cb6c21898',
    'V5':'f4d9cb52e3753b58c76b901d8e81278a79e8257649facc6c0eb7d9f58231fc08',
    '50.TUN':'268ff44e09c289ed3a6f39ba6a553b568f96aef7ebbee24053702d86d609b762',
}
assert {k:sha(b) for k,b in refs.items()}==expected
assert all(len(b)==131072 and verify_crc(b)==stored_crc(b) for b in refs.values())
catalog=json.loads((ROOT/'03_Analyzy/RE_2026-12-03/inventar_kalibraci.json').read_text(encoding='utf-8'))
assert catalog['counts']=={'plně ověřeno':172,'částečně podloženo':12}
byid={r['offset']:r for r in catalog['inventory']}
labels={}
for line in (APP/'src/names.txt').read_text(encoding='utf-8').splitlines():
    if line.startswith('['):
        group=line[1:-1]
    elif line:
        key,name=line.split(' ',1)
        labels[key]=[name,group]
assert len(labels)==184 and labels.keys()==byid.keys()
units={}
def unit(ids,suffix,factor=1,offset=0):
    for id in ids.split():
        assert id not in units
        units[id]=[suffix,factor,offset]
unit('1099A 109E0 109FA 10A44 10A98 10AA2 10AF6 10B18 10BA4 10BDA','ot/min')
unit('10642 10647 10652 106A2 106CA 106EB 10750 10762 10769 10790 10795 107CF 10803 1082E 10837 10840 10859 1086C 10875 1087A 108CC 108F9 10903 1090F 10932 1095E 10973 1067A 10851','ot/min',32)
unit('107A1 10787 107C6 107D8 1081D 10848 10867 10883 108A8 108B1 108BA 108DF 108FE 1090A 10914 10924 1092D 10943 10965 1096C 1098C 1079C 10995','kPa',.5)
unit('1060C 10615 10627 10630 10639 10657 10661 1067E 10683 10693 10699 10673 10772 10775 1077E 107B2 107E8 107ED 10814 10862 108D1 108D8 1065C 108F4 1091D 1097A 10983 107BB 1061E 1089F 108E4 10703 10713','°C',.75,-48)
unit('105E8 106D1 10759 1089A 107F2','°',.5)
unit('105EC 1071C','V',.1)
unit('1064C','km/h')
unit('108C3','Δ °C',.75)
unit('10B46 10BE8 10C0C 10BB6 10BC8 10A04','Δ ot/min',1,-32768)
unit('105F5 10A52','ADC')
unit('10B22 10B34','Δ °',1/256,-128)
unit('10B6A','T1')
maps=[]
occupied=set()
spans=[]
for id,(title,category) in labels.items():
    r=byid[id]
    dims=list(map(int,r['dimensions'].split('×')))
    width={'u8':1,'u16le':2}[r['encoding']]
    n=int(id,16)
    end=int(r['byte_span_exclusive'],16)
    assert end-n==width*math.prod(dims)
    assert not occupied.intersection(range(n,end)) and end<=0x125ea
    occupied.update(range(n,end))
    spans.append(f'{n},{end}')
    axes=[]
    for a,count in zip(r['axis_readback'],dims,strict=True):
        tag=a['offset']
        w={'u8':1,'u16le':2}[a['format']]
        start=int(tag,16)
        for src,b in [('OK4326',stock),('AC4329',ac),('TUN_5WP4352',tun)]:
            assert b[start:start+w*(count+1)]==bytes.fromhex(a['raw_by_image'][src])
            assert int.from_bytes(b[start:start+w],'little')==count
        axes.append([tag,w,count,*units.get(tag,['raw',1,0])])
    maps.append(dict(id=id,title=title,group=category,addr=n,w=width,axes=axes,ok=r['status']=='plně ověřeno',
                     discrete=r['lookup_mode']=='discrete',role=r['role'],conversion=r['unit_and_formula'],
                     condition=r['selection_and_corrections'],missing=r['missing'],calls=r['calls'],axisInfo=r['axis_units']))
(OUT/'ranges.txt').write_text('\n'.join(spans),encoding='ascii')
(OUT/'catalog.json').write_text(compact(maps),encoding='utf-8')
(OUT/'refs.json').write_text(compact({k:base64.b64encode(b).decode() for k,b in refs.items()}),encoding='ascii')
# Calibration data are private. A local QA page is useful without the Windows host.
html=(APP/'src/app.html').read_text(encoding='utf-8')
for key,file in [('STYLE',APP/'src/app.css'),('ICONS',APP/'src/icons.json'),('CATALOG',OUT/'catalog.json'),('CORE',APP/'src/engine.js'),('UI',APP/'src/editor.js')]:
    assert html.count('@@'+key+'@@')==1
    html=html.replace('@@'+key+'@@',file.read_text(encoding='utf-8'))
assert len(html.encode())<1800000
(OUT/'app.html').write_text(html,encoding='utf8')
ico=Image.new('RGBA',(256,256))
d=ImageDraw.Draw(ico)
d.rounded_rectangle((4,4,252,252),radius=55,fill='#0d1926',outline='#293e51',width=5)
for y,col in [(151,'#158392'),(108,'#17b9b1'),(65,'#53e4ce')]:
    d.polygon([(38,y+24),(128,y-20),(218,y+24),(218,y+42),(128,y+86),(38,y+42)],fill='#0d1926')
    d.polygon([(38,y+24),(128,y-20),(218,y+24),(128,y+68)],fill=col)
d.line([(78,95),(109,80),(131,90),(174,69)],fill='#0d1926',width=11,joint='curve')
ico.save(OUT/'app.ico',sizes=[(i,i) for i in [16,24,32,48,64,128,256]])
print(len(maps),'maps,',len(occupied),'calibration bytes,',len(refs),'references')
