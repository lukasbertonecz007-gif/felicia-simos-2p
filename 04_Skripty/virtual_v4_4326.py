"""V4 is a hypothesis applied exclusively to lookup return data in the simulator.

All input ROMs are immutable. There is deliberately no image builder, binary
output, checksum updater or hardware interface. Reported angles are relative
to the unmodified V3 command for identical model inputs.
"""
import csv
import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from compare_virtual_4326_2026_12_17 import Comparison, sources
from test_virtual_4326 import grid, tables, verify_sample
from verify_full_load_lambda_2026_12_04 import discrete
from verify_spark_command_chain_2026_12_04 import phase_times, track_command
from verify_throttle_transients_2026_12_04 import opening_signal, biased_weight, towards_target
from virtual_4326 import C167, Helper, OWN, REF, inputs, word

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '03_Analyzy' / 'RE_2026-12-19' / 'virtualni_V4'
EXTRA = {'1191C', '1194C', '110F2', '1113E', '10D1C', '11AC8', '121CC'}
LABELS = ('serie', 'V3', 'V4')
# Candidate perturbations in table units. No direct throttle actuator change.
# Keep the two interpolated supports apart. MAP knots below are in kPa.
DESIGN = {'111BA': ((3488, 4000, 4448), (92, 100), 1),
          '1191C': ((2144, 3488), (57.5, 70), 2)}


class Probe(Helper):
    """Same C167 lookup instructions, substitute only selected u8 sample reads."""
    def __init__(self, rom, samples):
        super().__init__(rom)
        self.samples = samples

    def load(self, logical, width):
        original = super().load(logical, width)
        if logical not in self.samples:
            return original
        assert width == 1
        return self.samples[logical]


def extra_tables(inv, rom):
    m = tables(inv, rom)
    for row in inv['inventory']:
        label = row['offset']
        if label not in EXTRA:
            continue
        width = 2 if row['encoding'] == 'u16le' else 1
        start, stop = int(label, 16), int(row['byte_span_exclusive'], 16)
        nodes = [axis['reference_nodes'] for axis in row['axis_readback']]
        v = [int.from_bytes(rom[i:i+width], 'little') for i in range(start, stop, width)]
        m[label] = dict(nodes=nodes, values=v, width=width)
    assert EXTRA <= m.keys()
    return m


def variant(base, selected):
    m = deepcopy(base)
    samples = {}
    for label in selected:
        rows, cols, increment = DESIGN[label]
        nx, ny = m[label]['nodes']
        assert m[label]['width'] == 1
        for rpm in rows:
            for kpa in cols:
                i = nx.index(rpm)*len(ny) + ny.index(2*kpa)
                m[label]['values'][i] += increment
                val = m[label]['values'][i]
                assert 0 < val < (128 if label == '1191C' else 255)
                samples[int(label,16)-0x10000+i] = val
    return m, samples


def setup():
    images, inv = inputs()
    files, audit = sources(images)
    s, v = files['serie'], files['V3']
    maps = {'serie':extra_tables(inv,s), 'V3':extra_tables(inv,v)}
    for label in EXTRA | {'111BA','121D8'}:
        assert maps['serie'][label] == maps['V3'][label]
    samples = {'serie':{},'V3':{}}
    for name, selections in [('V4',tuple(DESIGN)),('base',('111BA',)),('tip',('1191C',))]:
        maps[name], samples[name] = variant(maps['V3'], selections)
    checks = [(0x84a8,0x84b6),(0x855e,0x86b6),(0x8742,0x8756),
              (0x8B00,0x8cb0),(0xacf6,0xad20),(0xc950,0xc9ee),
              (0xcb68,0xcbc0),(0x1191c,0x11950),(0x111ba,0x112ba),
              (0x2cc0,0x2d1a),(0x2d50,0x2daa)]
    for start,stop in checks:
        assert all(r[start:stop] == s[start:stop] for r in list(images.values())+[v])
    for pc,h in {
        0x855E:'8a211f10 9a191d60', 0x8570:'43f84201 fd15', 0x8598:'f2f4b603',
        0x862E:'f2f4b803',0x8B00:'9a212130',0x8B46:'f2f444fd 66f43f00',
        0x8B50:'9a190a60',0xCBaa:'43f87ee2 ed02 6f19',0xCBB8:'43f8df01 fd01 4f19',
        0x103B6:'0f00 1e00',0x185E8:'26830000',0x10142:'75',
    }.items():
        assert s[pc:pc+len(bytes.fromhex(h))] == bytes.fromhex(h), hex(pc)
    assert len(samples['V4']) == 10
    info = dict(sha256={k:audit['sha256'][k] for k in ('serie','V3')},
                own_sha256=audit['own_sha256'],reference=REF,design=DESIGN,
                identical_ranges=[f'{a:05X}-{b-1:05X}' for a,b in checks])
    return images,files,maps,samples,info


def clocks(rpm):
    d = (7500000 + rpm//2)//rpm
    return d,(4*d+7)//15


def disc(m, value):
    return discrete(m['nodes'][0],m['values'],value)


class Pass:
    def __init__(self,ctx,label):
        images,files,maps,samples,_ = ctx
        self.rom = files['serie' if label=='serie' else 'V3']
        self.maps = maps[label]
        self.lab = Comparison(images,self.rom)
        self.lab.c.lookup = Probe(self.rom,samples[label])
        self.phase = C167(self.rom)
        self.phase.lookup = Probe(self.rom,samples[label])
        self.last = None
        self.delta = [0]*4
        self.angles = []
        self.fast = self.pause = 0
        self.restore = self.small = self.small_return = False

    def step(self,rpm,p,a,tick=False,knock=128,water=171,air=104,mode=3):
        d,short = clocks(rpm)
        r=self.lab.step(rpm=rpm,map_raw=p,angle=a,interval=d,short_interval=short,
                        tick=tick,knock=knock,coolant=water,intake=air,mode=mode)
        verify_sample(r,self.rom,self.maps)
        return r

    def movement(self,r):
        # A controlled partial-load path, FD12.3 set, FD12.2, FD14.13,
        # FD42.4/.5, FD44 low bits and other higher priorities inactive.
        # Each step updates the throttle history once and clocks F6F0 once.
        assert r['mode']==3 and not r['active']
        a,p,n,rpm = r['angle'],r['map_raw'],r['rpm']>>5,r['rpm']
        c,m = self.phase,self.maps
        if not self.angles:
            self.angles=[a]*4
        self.delta = [max(0,a-self.angles[0])] + self.delta[:3]
        signal = opening_signal(*self.delta) if a>=self.angles[-1] else 0
        self.angles=[a]+self.angles[:3]
        threshold=disc(m['10D1C'],n)
        rapid = signal>=threshold
        soft = self.rom[0x101DF]<signal<threshold
        self.fast=max(0,self.fast-1)
        self.pause=max(0,self.pause-1)
        c.trace.clear()
        c.calls.clear()
        c.put(0xE002,rpm)
        for addr,v in [(0xE24E,n),(0xE24F,0),(0xE258,p),(0xE254,r['intake']),
                       (0xE253,r['coolant']),(0xE2C4,r['E2C4']),(0xE2CC,r['E2CC']),
                       (0xE2E9,r['knock'])]:
            c.memory[addr]=v
        c.r[6]=r['E2C4']
        c.block(0x84A8,0x84B6)
        base=c.r[7]
        if self.last is None:
            self.last=base<<8
        c.put(0xE1E8,self.last)
        if not self.fast and getattr(self,'was_fast',False):
            self.restore=True
            self.pause=word(self.rom,0x103B8)
        if rapid and not self.fast and not self.pause and r['coolant']>self.rom[0x10142]:
            c.block(0x8580,0x85A0)
            self.fast=c.get(0xF6F0)
            self.weight=c.memory[0xE2D8]
            assert self.weight==grid(m['1194C'],p) and self.fast==15
            self.restore=self.small=self.small_return=False
        self.was_fast=bool(self.fast)
        corr=0
        if self.fast:
            c.block(0x85A4,0x860A)
            c.block(0x8638,0x8650)
            x=grid(m['1191C'],rpm,p)
            for w in (disc(m['110F2'],r['intake']),disc(m['1113E'],r['coolant']),self.weight):
                x=biased_weight(x,w)
            corr=x-128
            assert c.memory[0xE2D9]==x
        elif soft and not self.restore:
            self.small=True
            c.block(0x8678,0x869A)
            corr=disc(m['11AC8'],p)-128
        elif self.small:
            self.small=False
            self.small_return=True
        c.block(0x8742,0x8756)
        assert c.r[6]==min(255,max(0,base+corr))
        target=c.r[6]<<8
        c.put(0xE1E4,target)
        if self.restore:
            c.block(0x8B04,0x8B2E)
            assert c.r[9]==min(65535,self.last+disc(m['121CC'],128))
            new=min(target,c.r[9])
            self.restore=new<target
            stage='return'
        elif rapid and target<=self.last:
            new=target
            stage='immediate'
        elif self.small:
            new=target
            stage='small'
        elif self.small_return:
            new=min(target,self.last+word(self.rom,0x103BC))
            self.small_return=new<target
            stage='small_return'
        else:
            c.block(0x8BA2,0x8C26)
            step=word(self.rom,0x1028C if p>=self.rom[0x1019E] else
                      0x1028A if rpm>=word(self.rom,0x1023C) else 0x10288)
            new=towards_target(self.last,target,step)
            assert c.r[9]==new
            stage='slew'
        c.r[9]=new
        c.block(0x8C26,0x8CB0)
        self.last=c.get(0xE1E8)
        assert self.last==track_command(r['E2C4'],new)
        c.memory[c.r[0]+1]=0
        c.block(0xACF6,0xAD20)
        slot=255-c.memory[0xF872]
        assert slot==max(0,(self.last>>8)+r['knock']-128)
        delay=c.compare(slot,r['D'])
        assert delay==phase_times(slot,r['D'])
        return dict(signal=signal,threshold=threshold,fast=self.fast,pause=self.pause,
                    stage=stage,correction=corr,goal=target>>8,slot=slot,delay=delay,
                    base=r['E2C4'],pulse=r['pulse'],E100=r['E100'])


def compare_results(res,d):
    a,b,c = (res[k] for k in LABELS)
    assert a['slot']==b['slot'] and a['delay']==b['delay']
    assert b['pulse']==c['pulse'] and b['E100']==c['E100']
    flat = {key+'_'+k:res[key][k] for key in LABELS
            for k in ('pulse','base','correction','goal','slot','delay','E100')}
    earlier = b['delay']-c['delay']
    return dict(**flat,D=d,earlier_T1=earlier,earlier_deg=round(180*earlier/d,6),
                fuel_pct_vs_serie=round(100*(c['pulse']/a['pulse']-1),5))


def steady(ctx,n,p,angle=160,knock=128,water=171,air=104,mode=3):
    results={}
    for label in LABELS:
        sim=Pass(ctx,label)
        history=[sim.step(n,p,angle,i==0,knock,water,air,mode) for i in range(10)]
        r=history[-1]
        assert all((h['pulse'],h['slot'])==(r['pulse'],r['slot']) for h in history[-3:])
        if label!='serie':
            assert active==r['active']
        active=r['active']
        results[label]=dict(pulse=r['pulse'],base=r['E2C4'],correction=r['E2CC']-128,
                            goal=r['E2C5'],slot=r['slot'],delay=r['offset_D'],E100=r['E100'])
    result=compare_results(results,r['D'])
    assert 0<=result['V4_slot']-result['V3_slot']<=1 and result['earlier_T1']>=0
    if p<=172 or p>=208 or n<=3000 or n>=5216 or mode==2:
        assert result['earlier_T1']==0
    return dict(rpm=n,kPa=p/2,throttle_deg=angle/2,wot=int(active),water_raw=water,
                air_raw=air,slot_trim=knock-128,**result)


def transient(ctx,name,n,sequence,water=171,air=104,knock=128):
    sims = {k:Pass(ctx,k) for k in LABELS}
    if name=='pres_oblasti':
        sims.update({key:Pass(ctx,key) for key in ('base','tip')})
    out=[]
    for j,(a,p) in enumerate(sequence):
        state={}
        for label,sim in sims.items():
            r=sim.step(n,p,a,knock=knock,water=water,air=air)
            state[label]=sim.movement(r)
        y=state['V4']
        for k in ('signal','threshold','fast','pause'):
            assert len({x[k] for x in state.values()})==1
        only_base=only_tip=''
        if name=='pres_oblasti':
            only_base,only_tip=state['base']['slot'],state['tip']['slot']
            assert len({x['pulse'] for k,x in state.items() if k!='serie'})==1
            assert sorted((only_base,only_tip))==sorted((state['V3']['slot'],y['slot']))
        out.append(dict(case=name,step=j,rpm=n,kPa=p/2,throttle_deg=a/2,
                        water_raw=water,air_raw=air,slot_trim=knock-128,
                        opening=y['signal'],threshold=y['threshold'],fast=y['fast'],
                        pause=y['pause'],stage_V3=state['V3']['stage'],stage_V4=y['stage'],
                        only_111BA=only_base,only_1191C=only_tip,
                        **compare_results(state,r['D'])))
    assert not out[-1]['fast']
    if name=='pres_oblasti':
        assert [(out[i]['V3_slot'],out[i]['only_111BA'],out[i]['only_1191C'],out[i]['V4_slot'])
                for i in (5,8,10,-1)]==[(153,153,154,154),(149,149,149,149),
                                         (136,137,136,137),(175,176,175,176)]
    else:
        assert out[-1]['earlier_T1']==0
    return out


def timeline(ctx):
    quick=[(24,88)]*4+[(27,90),(37,115),(51,130),(63,136)]+[(73,140)]*52
    slow=[(24,88)]*4+[(24+i,round(88+52*i/49)) for i in range(1,50)]+[(73,140)]*66
    cross=[(24,88)]*4+[(27,90),(37,115),(51,130),(75,140),(102,162),(126,178),(138,184)]+[(142,184)]*66
    cases = [('rychle',2880,quick,{}),('pozvolna',2880,slow,{}),
             ('pres_oblasti',3488,cross,{}),
             ('hranice_teploty',2880,quick,dict(water=117)),
             ('nad_hranici',2880,quick,dict(water=118)),
             ('horky_vzduch',2880,quick,dict(air=177)),
             ('minus4',2880,quick,dict(knock=124)),
             ('mimo_pasmo',5216,quick,{}),('nizsi',2144,quick,{}),
             ('vyssi',3488,quick,{}),('beze_zmeny',2880,[(73,140)]*12,{})]
    all_rows=[]
    for name,n,seq,args in cases:
        rows=transient(ctx,name,n,seq,**args)
        if name in ('pozvolna','hranice_teploty','mimo_pasmo','beze_zmeny'):
            assert not any(t['earlier_T1'] for t in rows)
        if name in ('pozvolna','hranice_teploty','beze_zmeny'):
            assert not any(t['fast'] for t in rows)
        if name=='rychle':
            assert [r['step'] for r in rows if r['fast']]==list(range(5,20))
            assert rows[5]['earlier_T1']==5 and rows[20]['pause']==30
            assert rows[8]['V4_slot']-rows[8]['V3_slot']==1
        if name=='nad_hranici':
            assert rows[5]['fast']==15
        all_rows.extend(rows)
    return all_rows


def test_compare(images, controls):
    from verify_g28_cranking_136m import running, running_slot
    checks={}
    for row in controls:
        if (row['rpm'],row['kPa'],row['throttle_deg']) != (4000,92,80):
            continue
        for name in LABELS:
            slot=row[name+'_slot']
            traces=[running_slot(images,origin,delay,slot)
                    for origin in (0,100,1700,60000,65535) for delay in (1,5,20,50)]
            assert all(t==traces[0] for t in traces)
            assert traces[0]['end']==row[name+'_delay']
            checks[f"{name}_{row['slot_trim']}"]=traces[0]
    assert len(checks)==6 and checks['serie_0']==running(images,0,1)
    return checks


def check_maps(ctx):
    # Inspect the integer interpolator, including the transitions between knots.
    # Separate the two contributions using the virtual single-change variants.
    mm=ctx[2]
    result={}
    for label,only,unrelated in [('111BA','base','tip'),('1191C','tip','base')]:
        assert mm['V4'][label]==mm[only][label] and mm['V3'][label]==mm[unrelated][label]
        base=mm['V3'][label]
        alt=mm['V4'][label]
        assert base['nodes']==alt['nodes']
        differences=[]
        for nx in base['nodes'][0]:
            for ny in base['nodes'][1]:
                a,b=grid(base,nx,ny),grid(alt,nx,ny)
                if a!=b:
                    differences.append(dict(rpm=nx,kPa=ny/2,before=a,after=b))
                    assert b-a==DESIGN[label][2]
        assert len(differences)==len(DESIGN[label][0])*len(DESIGN[label][1])
        result[label]=differences
    return result


def write_rows(name,rows):
    assert all(row.keys()==rows[0].keys() for row in rows)
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    ctx=setup()
    report=ctx[-1]
    report['changes']=check_maps(ctx)
    rpm=(2144,2528,2880,3000,3168,3328,3488,3744,4000,4224,4448,4672,4832,5056,5216,5536,5856)
    pressures=(160,172,176,178,184,190,196,200,204,208)
    points=[steady(ctx,n,p) for n in rpm for p in pressures]
    assert all(r['wot'] for r in points)
    controls=[steady(ctx,4000,184),steady(ctx,4000,184,knock=124),
              steady(ctx,4000,184,angle=148),steady(ctx,4000,184,angle=149),
              steady(ctx,4000,184,angle=148,air=177),
              steady(ctx,800,80,angle=10,mode=2),steady(ctx,2400,108,angle=36)]
    assert [r['wot'] for r in controls[2:4]]==[0,1]
    assert [controls[0][k+'_pulse'] for k in LABELS]==[2033,2133,2133]
    assert controls[0]['earlier_T1']==3 and controls[0]['V4_slot']==174
    assert controls[2]['V3_pulse']==1931 and controls[2]['serie_pulse']==1878
    assert controls[1]['V4_slot']==controls[0]['V4_slot']-4
    trans=timeline(ctx)
    report['CC5']=test_compare(ctx[0],controls)
    report.update(CC5_scenarios=120,steady_points=len(points),additional_cases=len(controls),
                  transient_steps=len(trans),transient_cases=len({r['case'] for r in trans}),
                  changed_points=sum(r['earlier_T1']>0 for r in points),
                  fuel_differences_V4_V3=sum(r['V4_pulse']!=r['V3_pulse'] for r in points+controls+trans),
                  max_steady_advance_deg=max(r['earlier_deg'] for r in points),
                  physical_TDC=None,power_kW=None,actual_pedal_response=None,
                  scope='D timer comparison only. One reference CC5 path at 4000 rpm. No simulated combustion.')
    assert report['fuel_differences_V4_V3']==0
    # Re-read physical inputs and compare to their original digests.
    assert sources(inputs()[0])[1]['sha256']=={name:sha256(data).hexdigest() for name,data in ctx[1].items()}
    OUT.mkdir(exist_ok=True,parents=True)
    write_rows('zatez.csv',points)
    write_rows('kontroly.csv',controls)
    write_rows('plyn.csv',trans)
    (OUT/'testy.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print({k:v for k,v in report.items() if not isinstance(v,(list,dict))})


if __name__=='__main__':
    main()
