"""Compare G28 edge offsets. Read-only ROM inputs, no hardware or network.

The rusEFI positions below are numbers from commit 0251c4f. Its rising
events correspond to the falling edges in the model used here. On the two
published traces a coincident plain rise and TDC is a hypothesis only.
"""
import csv
import json
from hashlib import sha256
from itertools import product
from statistics import median

from virtual_4326 import OWN, inputs
from verify_felicia_published_trace import COORDS, SOURCE, replay
from verify_g28_first_edges_136m import drive, check_code, OUT
from verify_g28_j17_4326 import verify as relay_check

COMMIT = "0251c4f1d526c3b0e563c34a334526a2767a9158"
RUSEFI = "https://github.com/rusefi/rusefi/blob/" + COMMIT + "/firmware/controllers/trigger/decoders/trigger_vw.cpp#L12-L25"
MAXX = "https://www.maxxecu.se/webhelp/images/clip2194.png"
# Manual readout at the central voltage crossing, original figure 676 x 239.
MAXX_X = (248.5, 320.5, 327.5, 331.5, 562, 643.5)
WHEEL = (133, 177, 180, 183, 313, 360)


def decoder():
    rising = WHEEL[::2]
    gaps = [(v-rising[i-1]) % 360 for i,v in enumerate(rising)]
    ratios = [v/gaps[i-1] for i,v in enumerate(gaps)]
    sync, = [v for v,r in zip(rising,ratios) if 2 < r < 4]
    tdc = (sync + 180 + 47) % 360  # globalTriggerAngleOffset = 0
    assert (sync,tdc) == (313,180)
    return dict(source=RUSEFI, internal_rising_deg=rising, gap_deg=gaps,
                ratios=ratios, sync_deg=sync, tdc_distance=227, split_tdc_deg=tdc,
                simple_tdc_deg=(tdc+180)%360, global_offset_assumed=0)


def offsets(x):
    # One falling-to-falling interval is assumed to be 180 degrees.
    # The origin for the split window is half a turn before the simple rise.
    d = x[4]-x[0]
    return [180*(p-x[5]+d)/d for p in x[1:4]]


def geometry(x, err):
    d = x[4]-x[0]
    spread = []
    for perturb in product((-err,err),repeat=6):
        trial = [a+b for a,b in zip(x,perturb)]
        assert all(b>a for a,b in zip(trial,trial[1:]))
        spread.append(offsets(trial))
    first,mid,last = offsets(x)
    return dict(coordinates=x, span=d, simple_width=180*(x[5]-x[4])/d,
                split_width=180*(x[3]-x[0])/d, rise_separation=last-first,
                split_offsets_if_simple_at_tdc=[first,mid,last],
                stress_px=err, stress_bounds=[[min(t),max(t)] for t in zip(*spread)] if err else None)


def run_wave(rom, x, scale):
    # Use only the observed portion for the existing replay. To test multiple
    # crank start phases, separately close the unseen half by assuming equal D.
    observed = replay(rom, x, scale)
    a,b,c,g,s = [round(scale*(v-u)) for u,v in zip(x,x[1:])]
    steps = [g,s,a+b+c+g-s,a,b,c]
    assert min(steps) >= 10 and sum(steps) == 2*observed['measured_interval_D']
    accepted = []
    for inv in (0,1):
        indices = [drive(rom,steps,k,'position',inv,0x10010)[-1] for k in range(6)]
        assert indices == [None if inv else 5]*6
        accepted.append(sum(v is not None for v in indices))
    return dict(scale=scale, initial_D=observed['initial_D'], next_D=observed['measured_interval_D'],
                accepted_normal=accepted[0], accepted_inverted=accepted[1])


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    images,_ = inputs()
    check_code(images)
    with COORDS.open(encoding='ascii',newline='') as fp:
        data = list(csv.reader(fp))[1:]
    study = tuple(median(map(float,column)) for column in list(zip(*data))[2:])
    assert study == (349,427.5,435.5,440.5,694.5,784.5)
    # Test the normal, no-other-inhibitor path for both first levels.
    for rom in images.values():
        examples = relay_check(rom)['examples']
        assert [x['P2_15_after_first_edge'] for x in examples] == [0,1]
        assert all(x['P4_2_from_reload_through_expiry'][0] == 1 for x in examples)
    result = dict(sha256={k:sha256(r).hexdigest() for k,r in images.items()},
                  decoder=decoder(), sources={}, observed_vehicle_angle_deg=None,
                  sign="negative before TDC, positive after TDC",
                  scope="Only the rusEFI model has a declared TDC. The two traces are aligned by assumption.")
    tests = 0
    for label,x,url,err in (('rusEFI',WHEEL,RUSEFI,0),('MaxxECU',MAXX_X,MAXX,1),('2008',study,SOURCE,1)):
        record = geometry(x,err)
        if label == 'rusEFI':
            assert record['split_offsets_if_simple_at_tdc'] == [-3,0,3]
        record.update(url=url,unit='deg' if not err else 'px',runs=[])
        for scale in (10,20,50,100):
            runs = {k:run_wave(rom,x,scale) for k,rom in images.items()}
            assert all(v==runs[OWN] for v in runs.values())
            tests += len(runs)*12
            record['runs'].append(runs[OWN])
        # A common rotation cannot be distinguished by time intervals.
        record['conditional_angles_after_start_deg'] = {}
        for delta in (-6,0,1,5):
            turned = [v+delta*(x[4]-x[0])/180 for v in x]
            assert all(abs((b-a)-(v-u))<1e-8 for a,b,u,v in zip(turned,turned[1:],x,x[1:]))
            first,mid,last = offsets(x)
            # Start on a true 1/4 TDC. Compare three alternative offsets to
            # the reported low and high readings (valid dynamic signal only).
            rises = [delta, 180+delta+first, 180+delta+last]
            assert 0 < rises[1] < 180+delta+mid < rises[2] < 201.78
            assert 221.43 < 360+delta-record['simple_width']
            record['conditional_angles_after_start_deg'][str(delta)] = dict(
                rising=rises, level_at_start='edge' if delta==0 else 'LOW' if delta>0 else 'HIGH',
                level_at_photo='HIGH')
        result['sources'][label]=record
    result['synthetic_acquisition_tests']=tests
    result['nominal_end_shift_measured_on_136M']=False
    (OUT/'G28_5V_HU.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(tests,'synthetic tests,',len(images),'images')
    for k,item in result['sources'].items():
        print(k, item['split_offsets_if_simple_at_tdc'], item['stress_bounds'])


if __name__ == '__main__':
    main()
