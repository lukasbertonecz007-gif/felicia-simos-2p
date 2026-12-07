"""Print then optionally run one read-only Ghidra reference probe. No BIN writes."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_ghidra_re_2026_10_22 import ROOT, TOOLS, OUT, short

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', action='store_true')
    args=ap.parse_args()
    dest=ROOT/'03_Analyzy'/'RE_2026-11-04'/'unit_limiter_probe'
    dest.mkdir(parents=True,exist_ok=True)
    cmd=[short(TOOLS/'ghidra_12.1.2_PUBLIC'/'support'/'analyzeHeadless.bat'),
         short(OUT/'projects'),'OK4326','-process','OK4326.bin','-readOnly','-noanalysis',
         '-scriptPath',short(dest),'-postScript','ProbeUnitsAndLimiter04112026.java',short(dest),'-max-cpu','2']
    (dest/'command.json').write_text(json.dumps(cmd,indent=2),encoding='utf-8')
    print(subprocess.list2cmdline(cmd),flush=True)
    if not args.run:return
    files=[ROOT/'01_Originalni_dumpy'/'AM27C010@PLCC32(0).BIN',
           ROOT/'02_Stazene_podklady'/'OKSkodn___S.4326',
           next((ROOT/'01_Originalni_dumpy').glob('*5WP4329*.BIN')),
           OUT/'inputs'/'OK4326.bin']
    # Journal/index backups may change despite readOnly; compare program DB separately.
    files+=list((OUT/'projects'/'OK4326.rep').rglob('*.gbf'))
    before={str(p):digest(p) for p in files}
    env=os.environ.copy()
    env['JAVA_HOME']=short(next(TOOLS.glob('jdk-21*')))
    env['USERPROFILE']=short(TOOLS/'.user-profile')
    env['XDG_CONFIG_HOME']=env['USERPROFILE'];env['XDG_CACHE_HOME']=env['USERPROFILE']
    with (dest/'stdout.txt').open('wb') as stream:
        r=subprocess.run(cmd,env=env,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=180)
    after={str(p):digest(p) for p in files}
    result={'returncode':r.returncode,'sha256_before':before,'sha256_after':after,'inputs_and_program_db_unchanged':before==after,
            'project_support_metadata_excluded':'~index.bak and ~journal.bak can change in readOnly mode',
            'status_created':(dest/'status.txt').exists()}
    (dest/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2),flush=True)
    if r.returncode or before!=after or not result['status_created']:raise RuntimeError('Probe failed; inspect saved output')
if __name__=='__main__':main()
