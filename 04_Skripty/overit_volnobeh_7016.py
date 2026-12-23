"""Reproduce the 018 comparison locally. Only the supplied ZIP and stock ROMs
are inputs. The execution units are short C167 slices, not a complete ECU.
"""
import argparse
from collections import Counter
import csv
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

from virtual_4326 import C167, Helper, inputs, s16
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'09_Diagnostika_C3/pc'))
from check_trip import inspect
from metrics import Decoder, command_range


def digest(b):
    return hashlib.sha256(b).hexdigest()


def capture(path):
    check=inspect(path)
    assert check['source']=='AUTO' and check['result']=='OK' and check['vag_csv_verified']
    assert check['ecu_ids']==[['047906030N','SIMOS 2P','7016','']]
    data=[]
    with zipfile.ZipFile(path) as z:
        runs=json.loads(z.read('jizda.json'))['attempts']
        for run in runs:
            dec=Decoder(run['profile'])
            last=None
            for line in z.read(run['folder']+'/prenos.txt').decode('utf-8-sig').splitlines():
                ts,sep,body=line.partition('\t')
                if not sep or not body.startswith('FL1|RX|'):continue
                r=dec.process(body)
                assert last is None or (r['seq']-last)%256==2
                last=r['seq']
                if r['status']=='SAMPLE':
                    assert r['type']=='F4'
                    r.update(ts=ts,b=bytes.fromhex(r['raw']))
                    data.append(r)
    rows=[r for r in data if r['g']==18]
    assert len(rows)==86 and all(r['basis']=='02' and r['b'][2]==128 for r in rows)
    before=[r for r in data if r['g']==5 and r['ms']<rows[0]['ms']][-1]
    after=[r for r in data if r['g']==5 and r['ms']>rows[-1]['ms']][0]
    assert tuple(before['b'][1:])==(134,158,123) and tuple(after['b'][2:])==(163,122)
    return rows,(before['ms'],after['ms'])


def q(x):
    return min(64,(x+17)//4)


def scale(x,gain):
    return (1 if x>=0 else -1)*(abs(x)*gain//256)


def step(target,n,old,d3,slow,changed=False):
    # 9F66..A03B, idle state with E002 <= 2500. d3 is the lagged E00A.
    d=target-n
    if changed:
        h=d
    else:
        gain=0 if d>=0 else (26 if d3<d and (slow or d<=-150) else 255)
        h=old+scale(d-old,gain)
    h=max(-544,min(0,h))
    return h,d-scale(h,154)


def lerp(a,b,x,width):
    return a+(1 if b>=a else -1)*(abs(b-a)*x//width)


def interp(xs,ys,x):
    if x<=xs[0]:return ys[0]
    for j in range(1,len(xs)):
        if x<=xs[j]:return lerp(ys[j-1],ys[j],x-xs[j-1],xs[j]-xs[j-1])
    return ys[-1]


def words(rom,addr,count):
    return [int.from_bytes(rom[a:a+2],'little') for a in range(addr,addr+count*2,2)]


class Idle:
    def __init__(self,rom):
        self.rom=rom
        assert rom[0x18000:0x18007]==b'5WP4329' and rom[0x1007f:0x10083]==b'7016'
        assert rom[0x1004d]&1==0 and rom[0x1017c]==0 and rom[0x100e8:0x100ea]==bytes([154,26])
        assert s16(words(rom,0x103da,1)[0])==-544 and rom[0x113ba:0x113c2]==bytes([128])*8
        assert rom[0x101cd:0x101d0]==bytes([102,5,2])
        assert rom[0x1c01e:0x1c042].hex()=='48c0dd09f04c81401b4df2f40efef2f40cfe8140db00f04d1b4cf2f40efef2f40cfedb00'
        self.x=[a-32768 for a in words(rom,0x10b48,8)]
        self.y=rom[0x108bb:0x108c3]
        self.rpm_error=[a-32768 for a in words(rom,0x10c0e,8)]
        self.error_values=rom[0x11ad4:0x11adc]

    @lru_cache(None)
    def corr(self,e,p):
        # Independent nested integer interpolation, checked against C167 below.
        vals=[interp(self.y,self.rom[i:i+8],p) for i in range(0x11494,0x114d4,8)]
        return (interp(self.x,vals,e)-128)*255//256

    def simulate(self,n,p,t=158,air=123,old=0,d3=0,slow=False,apply=True,acc=0,
                 changed=False,db=128,dc=0):
        # Conditional steady idle scenario: settled target, ordinary configuration,
        # no accessory increment, no start-up term, refreshed temperature lookups.
        c=C167(self.rom)
        for a,v in [(0xe002,n),(0xfd12,4),(0xfd14,int(changed)),(0xfd16,2),
                    (0xfd2e,2*int(apply)+512*int(slow)),(0xe00e,old),(0xe00a,d3)]:
            c.put(a,v)
        c.memory.update({0xe24e:n>>5,0xe24f:acc&255,0xe258:p,0xe253:t,0xe254:air,
                         0xe252:134,0xf6a2:128,0xe2d7:128,0xe2db:db,0xe2dc:dc})
        c.block(0x156fc,0x157f2)
        c.put(0xe0de,c.get(0xe0d2)*4)
        c.block(0xa064,0xa1be)
        c.block(0x9f66,0xa03c)
        c.block(0x41ec,0x42ee)
        c.block(0x15660,0x15684)
        c.block(0x1593e,0x15962)
        c.block(0x1521a,0x1529a)
        c.block(0x839a,0x87de)
        used_alt=0x878a in c.trace
        if not apply and not used_alt:
            # Select the direct forwarding path for this comparison only.
            c.put(0xfd42,c.get(0xfd42)|32)
        c.block(0x883a,0x88d2 if used_alt else 0x8860)
        assert c.r[9]==c.get(0xe1e4)
        # Branch bookkeeping after the load of R9 is outside this single-step test.
        c.block(0x8c26,0x8cb0)
        c.block(0x19a2c,0x19e00)
        target=c.get(0xe0d0)
        d=target-n
        h,e=step(target,n,old,d3,slow,changed)
        assert (h,e,d)==tuple(s16(c.get(a)) for a in (0xe00e,0xe00c,0xe004))
        assert c.memory[0xe2c7]==255 and c.memory[0xe2c3]==128
        assert (0x83ec in c.trace)==apply
        assert used_alt==(not apply and d<0 and acc>0)
        term=self.corr(e,p) if apply else (interp(self.rpm_error,self.error_values,d)-128 if used_alt else 0)
        cap=next((r['value'] for r in c.calls if r['table']=='10FCE'),None)
        assert cap in (None,190)
        base=c.memory[0xe2c4]
        cc=c.memory[0xe2cc]-128
        extra=c.memory[0xe2db]-128
        expected=min(cap or 255,base+cc+term+extra)
        assert expected==c.memory[0xe2c5]==c.get(0xe1e8)>>8
        assert (n>>5,p,128,q(expected))==tuple(c.memory[x] for x in range(0xe67a,0xe67e))
        return dict(n=n,p=p,t=t,air=air,target=target,base=base,E2CC_delta=cc,E004=d,E00E_before=old,
                    E00A=d3,FD2E_9_before=slow,FD14_nonzero=changed,E24F=acc,E270=c.memory.get(0xe270),
                    E00E_after=h,E00C=e,table='11494' if apply else '11AD4' if used_alt else 'none',
                    correction=term,extra=extra,cap=cap,E2C5=expected,q=q(expected),
                    branch='88CE' if used_alt else '885C',lookups={r['table']:r['value'] for r in c.calls})


def intervals(values):
    """Keep distinct integer runs rather than filling any gaps."""
    out=[]
    for v in sorted(set(values)):
        if out and v==out[-1][1]+1:out[-1][1]=v
        else:out.append([v,v])
    return ' / '.join(str(l) if l==h else f'{l}–{h}' for l,h in out) or '—'


def compare(model,rows):
    # All low-five-bit patterns are tested. Do not select an arbitrary RPM
    # from each bin and then report the resulting value as a measurement.
    bins=sorted({(r['b'][0],r['b'][1]) for r in rows})
    assert {k for k,p in bins}=={24,25,26} and {p for k,p in bins}=={76,77,78}
    fixed={};competing={};simple={};tests=0
    for k,p in bins:
        key=(k,p)
        fixed[key]={}
        competing[key]=set()
        simple[key]=set()
        for n in range(k*32,k*32+32):
            target=798
            stable=model.simulate(n,p,old=min(0,target-n))
            off=model.simulate(n,p,apply=False)
            extra=model.simulate(n,p,apply=False,acc=1)
            tests+=3
            assert (stable['target'],stable['base'],stable['E2CC_delta'],stable['cap'])==(798,121,-1,190)
            assert stable['lookups']['11A88']==151 and stable['lookups']['11A64']==125
            assert off['q']==34 and off['correction']==0
            fixed[key][n]=stable['q']
            competing[key].update((off['q'],extra['q']))
            simple[key].add(q(120+model.corr(target-n,p)))
    per=[]; byrow=[]
    for j,r in enumerate(rows,1):
        k,p,_,b=r['b'];key=(k,p)
        qs=set(fixed[key].values())
        matches=[n for n,v in fixed[key].items() if v==b]
        per.append((j,r['ts'],r['ms'],r['seq'],r['raw'],k*32,k*32+31,
                    str(p/2).replace('.',','),b,*command_range(b),intervals(competing[key]),
                    intervals(simple[key]),intervals(qs),len(matches),intervals(matches)))
        byrow.append(dict(index=j,recorded=b,base=(b==34),alternative=b in competing[key],
                          no_filter=b in simple[key],stable=bool(matches),options=qs))
    control=[sum(s['recorded'] in byrow[(i+shift)%len(rows)]['options']
                 for i,s in enumerate(byrow)) for shift in range(len(rows))]
    result={'compatible':{case:sum(r[case] for r in byrow) for case in ('base','alternative','no_filter','stable')},
        'exceptions':[r['index'] for r in byrow if not r['stable']],
        'circular_control':control,'steady_by_reported_rpm':{},'primary_vm_runs':tests}
    for k in (24,25,26):
        options=[set(v.values()) for (n,p),v in fixed.items() if n==k]
        assert all(o==options[0] for o in options)
        subset=[r for r in rows if r['b'][0]==k]
        result['steady_by_reported_rpm'][k*32]=dict(
            q_counts=Counter(r['b'][3] for r in subset),q_possible=sorted(options[0]),
            compatible=sum(r['b'][3] in options[0] for r in subset))
    assert list(result['compatible'].values())==[6,61,82,85] and result['exceptions']==[51]
    assert control[0]==85 and max(control[1:])==73
    return result,per


def sensitivity(model,rows):
    # The observed bracket is not a continuous temperature measurement.
    # Also test one raw count below and above the nearest two samples.
    cases=[]
    for t in range(157,165):
        v=model.simulate(800,77,t=t)
        target=v['target']
        offset=v['base']+v['E2CC_delta']
        outcomes={}
        for k in (24,25,26):
            s=set(); fast=set()
            for n in range(32*k,32*k+32):
                d=target-n
                direct=model.simulate(n,77,t=t,old=min(0,d))
                s.add(direct['q'])
                # All allowed starting states in the fast branch. Very
                # different old values can collapse to identical integer outputs.
                for h in {step(target,n,j,0,False)[1] for j in range(-544,1)}:
                    fast.add(q(offset+model.corr(h,77)))
            outcomes[k]=s,fast
        for i in [122,123]:
            for p in [76,77,78]:
                for n in [768,800,832]:
                    test=model.simulate(n,p,t=t,air=i)
                    assert (test['base'],test['E2CC_delta'],test['target'],test['cap'])==(v['base'],-1,target,190)
        assert v['lookups']['10D75']==255
        cases.append(dict(raw=t,display_C=3*t//4-48,target=target,base=v['base'],cc=v['E2CC_delta'],
            stable=sum(r['b'][3] in outcomes[r['b'][0]][0] for r in rows),
            fast_any_prior=sum(r['b'][3] in outcomes[r['b'][0]][1] for r in rows)))
    # Identical columns 1 and 2, both bracketing all pressures in this block.
    assert all(model.corr(h,76)==model.corr(h,77)==model.corr(h,78) for h in range(-100,400))
    return cases


def exception(model,row):
    assert row['b'].hex()=='1a4c8020' and row['seq']==113
    p=row['b'][1]
    witness={}
    witness['settled']=model.simulate(832,p,old=-34)
    witness['slow']=model.simulate(832,p,old=-37,d3=-42,slow=True)
    witness['alternative']=model.simulate(832,p,apply=False,acc=1)
    witness['fast_counterpart']=model.simulate(832,p,old=-37,d3=-42,slow=False)
    assert [r['q'] for r in witness.values()]==[31,32,32,31]
    assert [r['E2C5'] for r in witness.values()]==[109,111,114,110]
    # Compare one-step bounds with the raw instruction path for ALL 32
    # possible input speeds. Fast-mode q below 32 cannot be raised by
    # E2DB or the upper cap if no downstream transition intervenes.
    prior={}; fast=set()
    for n in range(832,864):
        possible=[]
        for slow in (False,True):
            for old in range(-544,1):
                h,e=step(798,n,old,-100,slow)
                out=q(120+model.corr(e,p))
                if not slow:fast.add(out)
                elif out==32:possible.append(old)
            # Check endpoints and interior points including the 26/256
            # case, against the instruction interpreter.
            for old in (-544,-99,-48,-47,-37,-36,-12,0):
                v=model.simulate(n,p,old=old,d3=-100,slow=slow)
                assert v['E270']==(26 if slow else 255)
        prior[n]=intervals(possible)
    assert fast=={31} and prior[832]=='-47–-37'
    return {'example_states':witness,'possible_slow_prior_E00E':prior,'fast_q':sorted(fast),
            'fast_state_pairs':32*545,'pc_time':row['ts'],'ESP_ms':row['ms']}


def warm_prediction(model):
    """Pre-register a conditional out-of-sample check, no extra live samples."""
    for t in range(171,182):
        for i in range(102,124):
            v=model.simulate(800,77,t,i)
            assert (v['target'],v['base'],v['E2CC_delta'],v['cap'])==(790,118,-1,190)
            assert v['lookups']['11A88']>128 and v['lookups']['10D75']==255
    for p in range(70,82):
        for k in (24,25,26):
            for i in (102,123):
                v=model.simulate(k*32,p,180,i)
                assert v['lookups']['11A64']==125 and v['cap']==190
        assert all(model.corr(e,p)==model.corr(e,77) for e in range(-73,351))
    out={}
    for rpm in (768,800,832):
        stable={}; alt=set(); fast=set()
        for n in range(rpm,rpm+32):
            steady=model.simulate(n,77,180,122,old=min(0,790-n))
            stable.setdefault(steady['q'],[]).append(n)
            for acc in (0,1):
                alt.add(model.simulate(n,77,180,122,apply=False,acc=acc)['q'])
            for h in range(-544,1):
                fast.add(q(117+model.corr(step(790,n,h,0,False)[1],77)))
        out[rpm]=dict(stable={key:intervals(group) for key,group in stable.items()},
                      fast=sorted(fast),alternative=sorted(alt))
    assert out[800]['fast']==[30,31,32] and out[800]['alternative']==[32,33]
    assert out[832]['fast']==[30]
    return dict(model_only=True,assume=dict(E253=[171,181],E254=[102,123],E258=[70,81],
                E0D0=790,E2CC=127,E2DB=128,extra=0,direct=True),predictions=out)


def main(folder):
    if not __debug__:raise RuntimeError('Spusť bez -O.')
    path,=folder.glob('Felicia_*.zip')
    source=digest(path.read_bytes())
    rows,bounds=capture(path)
    imgs,_=inputs()
    model=Idle(imgs['AC4329'])
    result,table=compare(model,rows)
    forecast=warm_prediction(model)
    report=dict(source_sha256=source,rom_sha256=digest(model.rom),identity='7016',rows=len(rows),
                temperature_005_ms=bounds,conditional_model=result,
                temperatures=sensitivity(model,rows),sample_51=exception(model,rows[50]),
                physical_TDC=None,measured_target=None,actual_branch=None)
    assert digest(path.read_bytes())==source and digest(inputs()[0]['AC4329'])==report['rom_sha256']
    csvbuf=io.StringIO(newline='')
    w=csv.writer(csvbuf,delimiter=';')
    w.writerow(['vzorek','čas UTC','ms ESP','pořadí RX','F4 hex','ot/min min','ot/min max','kPa','q skutečné',
                'E2C5 min','E2C5 max','q bez 11494 s volitelnou 11AD4','q 11494 bez filtru',
                'q 11494 ustálená hypotéza','počet slučitelných otáček z 32','slučitelné ot/min v ustálené hypotéze'])
    w.writerows(table)
    for name,data in [('Porovnani_018.csv',csvbuf.getvalue().encode('utf-8-sig')),
                      ('Predpoved_018.json',(json.dumps(forecast,indent=2,ensure_ascii=False)+'\n').encode()),
                      ('Model_018.json',(json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode())]:
        target=folder/name
        if target.exists():
            if target.read_bytes()!=data:raise ValueError('Odlišný uložený výsledek '+name)
        else:
            with target.open('xb') as f:f.write(data)
    print(result['compatible'],result['exceptions'])
    print(report['temperatures'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    main(parser.parse_args().folder)
