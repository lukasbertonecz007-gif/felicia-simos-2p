"""Print/run the capture-state reference probe; never write a firmware image."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess
from run_ghidra_re_2026_10_22 import ROOT,TOOLS,OUT,short

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',action='store_true');args=ap.parse_args()
    d=ROOT/'03_Analyzy/RE_2026-11-04/capture_state_probe';d.mkdir(parents=True,exist_ok=True)
    cmd=[short(TOOLS/'ghidra_12.1.2_PUBLIC/support/analyzeHeadless.bat'),short(OUT/'projects'),'OK4326',
         '-process','OK4326.bin','-readOnly','-noanalysis','-scriptPath',short(d),
         '-postScript','ProbeCaptureStates04112026.java',short(d),'-max-cpu','2']
    (d/'command.json').write_text(json.dumps(cmd,indent=2),encoding='utf-8')
    print(subprocess.list2cmdline(cmd),flush=True)
    if not args.run:return
    manifest=json.loads((ROOT/'03_Analyzy/RE_2026-11-04/discrete_phase_trim.json').read_text(encoding='utf-8'))['image_manifest']
    paths=[ROOT/info['path'] for info in manifest.values()]+[OUT/'inputs/OK4326.bin']
    paths+=list((OUT/'projects/OK4326.rep').rglob('*.gbf'))
    before={str(p):sha(p) for p in paths}
    env=os.environ.copy();env['JAVA_HOME']=short(next(TOOLS.glob('jdk-21*')))
    env['USERPROFILE']=short(TOOLS/'.user-profile');env['XDG_CONFIG_HOME']=env['USERPROFILE'];env['XDG_CACHE_HOME']=env['USERPROFILE']
    with (d/'stdout.txt').open('wb') as f:
        r=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=180)
    after={str(p):sha(p) for p in paths}
    result={'returncode':r.returncode,'sha256_before':before,'sha256_after':after,
            'inputs_and_program_db_unchanged':before==after,'support_metadata_excluded':'readOnly can alter backup journal/index metadata',
            'status_created':(d/'status.txt').exists()}
    (d/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'returncode':r.returncode,'inputs_and_program_db_unchanged':before==after,'status_created':result['status_created']}),flush=True)
    if r.returncode or before!=after or not result['status_created']:raise RuntimeError('Probe failed; inspect saved log')
if __name__=='__main__':main()
