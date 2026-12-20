"""Create small offline reference tables from the local project. No ECU image output."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'04_Skripty'))
import compare_virtual_4326_2026_12_17 as comp
from virtual_4326 import inputs
from test_virtual_4326 import tables,grid
from verify_transient_e102_2026_12_04 import interpolate
from pc.metrics import ALLOWED,DEFS,header

def main():
    if not __debug__: raise RuntimeError("Enable assertions")
    images,inv=inputs()
    refs,audit=comp.sources(images)
    data={'hashes':{k:audit['sha256'][k] for k in ('serie','V3')}}
    for k in ('serie','V3'):
        m=tables(inv,refs[k])
        for a in ('11EAC','111BA'):
            tbl=data.setdefault(a,{'axes':m[a]['nodes']})
            assert tbl['axes']==m[a]['nodes']
            tbl[k]=m[a]['values']
    assert data['111BA']['serie']==data['111BA']['V3']
    assert sum(a!=b for a,b in zip(data['11EAC']['serie'],data['11EAC']['V3']))==18
    for g in ALLOWED:
        h=header(g)
        at=int(DEFS['groups'][f'{g:03d}']['header'],16)
        for rom in images.values():
            assert rom[at:at+3+len(h)]==bytes([3+len(h),0,2])+h
    p=Path(__file__).parent/'pc'/'mapy.json'
    p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print('Checked 11 group descriptors, 2 maps, 18 changed fuel nodes')
if __name__=='__main__':main()
