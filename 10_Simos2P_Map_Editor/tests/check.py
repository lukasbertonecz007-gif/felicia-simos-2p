"""Run after build.ps1. Checks the app's native outputs and XDF layout without the JS decoder."""
import sys, os, json, uuid, subprocess, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
APP=Path(__file__).resolve().parents[1]
ROOT=APP.parent
sys.path.insert(0,str(ROOT/'04_Skripty'))
from overit_adaptace_7016 import sources
from verify_c166_crc_scope_2026_10_24 import independent_crc

if not __debug__:
    raise RuntimeError('Assertions required')
_,(base,series16,tun,v3)=sources()
v5=(ROOT/'07_Testy_programatoru/5WP4326_V5_MAP95/5WP4326_7014_V5_MAP95_TEST.BIN').read_bytes()
roms={'7014':base,'7016':series16,'V3':v3,'V5':v5,'50.TUN':tun}
meta=json.loads((ROOT/'03_Analyzy/RE_2026-12-03/inventar_kalibraci.json').read_text(encoding='utf-8'))
rows={m['offset']:m for m in meta['inventory']}
def verify(p,b):
    x=ET.parse(p).getroot()
    assert x.tag=='XDFFORMAT'
    assert int(x.find('XDFHEADER/REGION').attrib['size'],0)==len(b)
    assert x.findtext('XDFHEADER/baseoffset')=='0'
    assert b[0x1007f:0x10083].decode() in x.findtext('XDFHEADER/deftitle')
    seen=set()
    count=0
    for table in x.findall('XDFTABLE'):
        key=table.findtext('title').split()[0]
        assert key not in seen
        seen.add(key)
        info=rows[key]
        axes={a.attrib['id']:a for a in table.findall('XDFAXIS')}
        z=axes['z'].find('EMBEDDEDDATA')
        n=int(z.attrib['mmedaddress'],0)
        assert n==int(key,16)
        w=int(z.attrib['mmedelementsizebits'])//8
        flags=int(z.attrib['mmedtypeflags'],0)
        assert flags==2 and axes['z'].find('MATH').attrib['equation']=='X'
        assert w=={'u16le':2,'u8':1}[info['encoding']]
        r,c=int(z.attrib['mmedrowcount']),int(z.attrib['mmedcolcount'])
        dims=list(map(int,info['dimensions'].split('×')))
        assert [r,c]==([1]+dims if len(dims)==1 else dims)
        assert n+r*c*w==int(info['byte_span_exclusive'],16)
        for tag,k in [('x',c),('y',r)]:
            axis=axes[tag]
            assert int(axis.findtext('indexcount'))==k
            assert [int(l.attrib['index']) for l in axis.findall('LABEL')]==list(range(k))
        if key in ['111BA','11EAC']:
            assert [float(l.attrib['value']) for l in axes['y'].findall('LABEL')]==info['axis_readback'][0]['reference_nodes']
            assert [float(l.attrib['value']) for l in axes['x'].findall('LABEL')]==[a*.5 for a in info['axis_readback'][1]['reference_nodes']]
        if key=='12498':
            assert float(axes['y'].findall('LABEL')[-1].attrib['value'])==(20 if b==series16 else 13)
        for i in range(r*c):
            a=n+i*w
            v=int.from_bytes(b[a:a+w],'little' if flags&2 else 'big')
            expected=b[a] if w==1 else b[a]+b[a+1]*256
            assert v==expected
            count+=1
    assert seen==set(rows)
    return count

def run():
    subprocess.run(['node','tests/engine.test.cjs'],cwd=APP,check=True)
    total=0
    for k,b in roms.items():
        total+=verify(APP/'build'/('QA-'+k+'.xdf'),b)
    print(total,'XDF data fields, offsets and types checked')
    uid=uuid.uuid4().hex[:12]
    folder=Path(tempfile.gettempdir())/('Simos2P-QA-'+uid)
    print(folder,flush=True)
    result=subprocess.run([str(APP/'Simos 2P Map Editor.exe'),'--smoke',uid],cwd=APP,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    for f in folder.glob('*.txt'):
        print(f.read_text(encoding='utf-8-sig'))
    assert result.returncode==0 and (folder/'end.txt').exists()
    out=(folder/'kontrola.bin').read_bytes()
    assert out==v5 and independent_crc(out)==0xdf05
    assert (folder/'kontrola.xdf').read_bytes()==(APP/'build/QA-V5.xdf').read_bytes()
    verify(folder/'kontrola.xdf',out)
    print('PASS native output and independent CRC')
if __name__=='__main__':
    run()
