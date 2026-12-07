"""Verify local evidence links and current catalog invariants; write no firmware."""
from pathlib import Path
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'03_Analyzy/RE_2026-11-04'

def main():
    checked=[];missing=[];reports={}
    for name in ('VYSLEDEK_4_11.md','EVIDENCE_INDEX.md','fuel_unit_chain.md','rpm_limiter_candidates.md',
                 'capture_state_chain.md','phase_slope_audit.md','injection_timer_domain.md',
                 'fuel_base_scale_source_probe.md','primary_flywheel_geometry_135M_136M.md',
                 'diagnostic_read_memory_scope.md','external_trigger_crosscheck.md',
                 'fuel_factor_paths.md','software_timers.md','f6e8_downstream_audit.md',
                 'ac_changed_table_roles.md','ac_copy_lists.md','voltage_pulse_tables.md',
                 'diagnostic_extended_signals.md',
                 '../RE_2026-11-05/throttle_controller.md','../RE_2026-11-05/extr2_pwm_register_note.md',
                 '../RE_2026-11-05/fd30_status_audit.md','../RE_2026-11-05/idle_gain_10D35_e09a_chain_2026-11-05.md',
                 '../RE_2026-11-05/phase_pulse_domain.md','../RE_2026-11-05/aux_throttle_tables.md',
                 '../RE_2026-11-05/group018_quantization.md','../RE_2026-11-05/ac_scalar_differences.md',
                 '../RE_2026-11-05/ac_lookup_paths.md',
                 '../RE_2026-11-05/50TUN_rozbor.md','../../06_Poznamky/RE_PREDANI.md',
                 '../RE_2026-11-05/VYSLEDEK_5_11.md'):
        p=OUT/name;raw=p.read_bytes();reports[name]=hashlib.sha256(raw).hexdigest()
        for link in re.findall(r'\]\(([^)]+)\)',raw.decode('utf-8')):
            if '://' in link or link.startswith('#'):continue
            target=p.parent/link.split('#')[0]
            checked.append({'report':name,'link':link})
            if not target.exists():missing.append(checked[-1])
    catalog=json.loads((OUT/'combined_lookup_objects.json').read_text(encoding='utf-8'))
    entries=sorted(catalog['objects'],key=lambda t:int(t['table_offset'],16))
    assert all(int(a['end_exclusive'],16)<=int(b['table_offset'],16) for a,b in zip(entries,entries[1:]))
    families={family:sum(t['lookup_mode']==family for t in entries) for family in ('interpolating','discrete')}
    cells=sum(t['cell_count'] for t in entries)
    assert len(entries)==67 and cells==1487
    assert families=={'interpolating':53,'discrete':14}
    hashes={}
    for name,info in catalog['source_manifest'].items():
        value=hashlib.sha256((ROOT/info['path']).read_bytes()).hexdigest().upper()
        assert value==info['sha256'];hashes[name]=value
    manual=ROOT/'02_Stazene_podklady/Skoda_Felicia_1_3L_Workshop_Manual_500.5202.pdf'
    manual_sha=hashlib.sha256(manual.read_bytes()).hexdigest()
    assert manual_sha=='025062ff2d748d3cbe048663629e5fb32cad70f20ca7e25dea766b0f6446d781'
    result={'date':'2026-11-05','local_links_checked':len(checked),'missing':missing,
            'report_sha256':reports,'catalog_objects':len(entries),'catalog_cells':cells,'families':families,
            'overlapping_table_spans':0,'current_source_sha256':hashes,
            'factory_1_3L_manual_sha256':manual_sha,
            'limits':'Artifact integrity and local models do not establish live ECU behavior or absolute BTDC.'}
    (OUT/'report_integrity.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
    assert not missing
if __name__=='__main__':main()
