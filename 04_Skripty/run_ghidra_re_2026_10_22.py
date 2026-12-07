"""Reproduce local Ghidra imports; never write an ECU image or source dump.

Default prints commands. --run creates NEW analysis projects; --process reads
those projects and discards program changes, preserving external evidence files.
"""
from __future__ import annotations
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / '08_Nastroje' / 'RE_2026-10-22'
OUT = ROOT / '03_Analyzy' / 'RE_2026-10-22' / 'ghidra_final'

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def short(path: Path) -> str:
    buffer = ctypes.create_unicode_buffer(32768)
    count = ctypes.windll.kernel32.GetShortPathNameW(str(path), buffer, len(buffer))
    if not count or count >= len(buffer):
        raise OSError(f'No short Windows path: {path}')
    return buffer.value

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--process', action='store_true')
    parser.add_argument('--only', choices=['own_0','OK4326','AC4329'])
    args = parser.parse_args()
    runtime = TOOLS / 'ghidra_12.1.2_PUBLIC'
    launcher = runtime / 'support' / 'analyzeHeadless.bat'
    jdk = next(TOOLS.glob('jdk-21*'))
    sources = {
        'own_0': ROOT / '01_Originalni_dumpy' / 'AM27C010@PLCC32(0).BIN',
        'OK4326': ROOT / '02_Stazene_podklady' / 'OKSkodn___S.4326',
        'AC4329': next((ROOT / '01_Originalni_dumpy').glob('*5WP4329*.BIN')),
    }
    inputs = OUT / 'inputs'
    projects = OUT / 'projects'
    logs = OUT / 'logs'
    profile = TOOLS / '.user-profile'
    for p in [inputs, projects, logs, profile]: p.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env['JAVA_HOME'] = short(jdk)
    env['USERPROFILE'] = short(profile)
    env['XDG_CONFIG_HOME'] = short(profile)
    env['XDG_CACHE_HOME'] = short(profile)
    records = []
    for alias, source in sources.items():
        if args.only and alias != args.only: continue
        baseline = sha(source)
        copied = inputs / (alias + '.bin')
        if copied.exists():
            if sha(copied) != baseline: raise RuntimeError('Existing input copy differs')
        else: copied.write_bytes(source.read_bytes())
        result_dir = OUT / alias
        result_dir.mkdir(exist_ok=True)
        command = [short(launcher), short(projects), alias]
        if args.process:
            command += ['-process',alias+'.bin','-readOnly']
        else:
            if (projects / (alias + '.gpr')).exists():
                raise RuntimeError(f'Project exists; use --process: {alias}')
            command += ['-import',short(copied),'-loader','BinaryLoader',
                        '-loader-baseAddr','0x0','-processor','C166:LE:16:default',
                        '-cspec','tasking']
        command += ['-scriptPath',short(ROOT/'04_Skripty'/'ghidra_re_2026'),
                    '-preScript','SeedFelicia.java',
                    '-postScript','ExportFelicia.java',short(result_dir),
                    '-analysisTimeoutPerFile','180','-max-cpu','2',
                    '-log',short(logs)+'\\'+alias+'.log',
                    '-scriptlog',short(logs)+'\\'+alias+'.scripts.log']
        print(subprocess.list2cmdline(command), flush=True)
        record = {'alias':alias,'source':str(source),'source_sha256_before':baseline,
                  'command':command,'mode':'process_readOnly' if args.process else 'new_import',
                  'DPP_context':'UNKNOWN_NOT_INJECTED','language_hardware_match':'core_only_unconfirmed_device'}
        if args.run:
            started=time.monotonic()
            stdout_path=logs/(alias+('.process' if args.process else '.import')+'.stdout.txt')
            with stdout_path.open('wb') as stream:
                result=subprocess.run(command,env=env,stdin=subprocess.DEVNULL,
                    stdout=stream,stderr=subprocess.STDOUT,timeout=600,check=False)
            record.update(returncode=result.returncode,elapsed_seconds=round(time.monotonic()-started,2),
                          stdout=str(stdout_path),source_sha256_after=sha(source))
            if record['source_sha256_after'] != baseline: raise RuntimeError('Source changed')
            status_path=result_dir/'status.txt'
            record['export_created']=status_path.exists()
            if status_path.exists(): record['status']=status_path.read_text()
            print(json.dumps(record,ensure_ascii=False),flush=True)
        records.append(record)
    mode='process' if args.process else 'import'
    path=OUT/(('run_' if args.run else 'plan_')+mode+'.json')
    path.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    if args.run and any(r['returncode'] or not r['export_created'] for r in records):
        raise RuntimeError('Headless/import/export error; inspect preserved logs')

if __name__ == '__main__': main()
