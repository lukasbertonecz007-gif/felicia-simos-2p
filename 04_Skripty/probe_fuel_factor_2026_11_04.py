"""Print/run the fuel-factor reference probe without saving firmware or DB changes."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
from run_ghidra_re_2026_10_22 import ROOT,TOOLS,OUT,short
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',action='store_true');args=ap.parse_args()
    d=ROOT/'03_Analyzy/RE_2026-11-04/fuel_factor_probe';d.mkdir(parents=True,exist_ok=True)
    cmd=[short(TOOLS/'ghidra_12.1.2_PUBLIC/support/analyzeHeadless.bat'),short(OUT/'projects'),'OK4326',
         '-process','OK4326.bin','-readOnly','-noanalysis','-scriptPath',short(d),
         '-postScript','ProbeFuelFactor04112026.java',short(d),'-max-cpu','2']
    (d/'command.json').write_text(json.dumps(cmd,indent=2),encoding='utf-8')
    print(subprocess.list2cmdline(cmd),flush=True)
    if not args.run:return
    m=json.loads((ROOT/'03_Analyzy/RE_2026-11-04/discrete_phase_trim.json').read_text(encoding='utf-8'))['image_manifest']
    paths=[ROOT/v['path'] for v in m.values()]
    paths += [OUT/'inputs/OK4326.bin']+list((OUT/'projects/OK4326.rep').rglob('*.gbf'))
    before={str(p):sha(p) for p in paths}
    env=os.environ.copy();env['JAVA_HOME']=short(next(TOOLS.glob('jdk-21*')))
    env['USERPROFILE']=short(TOOLS/'.user-profile');env['XDG_CONFIG_HOME']=env['USERPROFILE'];env['XDG_CACHE_HOME']=env['USERPROFILE']
    with (d/'stdout.txt').open('wb') as f:
        result=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=180)
    after={str(p):sha(p) for p in paths}
    record={'returncode':result.returncode,'sha256_before':before,'sha256_after':after,
            'inputs_and_program_db_unchanged':before==after,'support_metadata_excluded':'readOnly may change journal/index backup metadata',
            'status_created':(d/'status.txt').exists()}
    (d/'verification.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    print(json.dumps({k:record[k] for k in ('returncode','inputs_and_program_db_unchanged','status_created')}),flush=True)
    if result.returncode or before!=after or not record['status_created']:raise RuntimeError('Probe failed; inspect saved log')
if __name__=='__main__':main()
