"""Final delivery integrity, recommendation, table and Schema crosschecks."""
import csv,json,zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from backend.optimization.artifacts import ROOT,OUT,read_json,write_json,file_hash,checked,digest
from backend.api.contracts import validate_contract
from scripts.run_phase3 import result_path,paths,frozen_source
from scripts.statistics_phase3 import load_views

def main():
    m=read_json(OUT/'manifest.json'); errors=[]
    if m['protocol']['source']['sha256']!=frozen_source()['sha256']: errors.append('Frozen algorithm source mismatch')
    for jid,j in m['jobs'].items():
        if jid!=digest(j['config'])[:24] or j['config_hash']!=digest(j['config']) or not checked(result_path(jid),j['config_hash']): errors.append('Job hash '+jid)
    for mid,spec in m['maps'].items():
        base=paths(mid); meta=read_json(base/'metadata.json')
        if not checked(base/'metadata.json',digest(spec)): errors.append('Map metadata '+mid)
        if meta['status']=='ready' and any(file_hash(base/name)!=meta[key] for name,key in [('environment.npz','environment_hash'),('library.npz','library_hash')]): errors.append('Map array '+mid)
    audit=read_json(OUT/'audit/final_audit.json')
    if not audit['complete'] or audit['jobs_checked']!=len(m['jobs']) or audit['errors'] or audit['failed_solutions']: errors.append('Independent physical audit incomplete/failed')
    for p in (OUT/'audit/maps').glob('*.json.gz'):
        a=read_json(p)
        for jid,sha in a['inputs'].items():
            if file_hash(result_path(jid))!=sha: errors.append('Audit stale '+jid)
    recommendation_count=0
    for v in load_views('formal'):
        F=np.array([s['f'] for s in v['reference_solutions']]); span=np.array(v['normalization']['span']); minimum=F.min(0); ideal_dist=np.linalg.norm((F-minimum)/span,axis=1)
        for i,name in enumerate(['distance','energy','risk']):
            if not np.isclose(v['recommendations'][name]['f'][i],minimum[i],rtol=1e-10,atol=1e-8): errors.append('Recommendation extreme '+v['map_id'])
        if not np.isclose(np.linalg.norm((np.array(v['recommendations']['compromise']['f'])-minimum)/span),ideal_dist.min(),atol=1e-9): errors.append('Compromise '+v['map_id'])
        recommendation_count+=len(v['recommendations'])
        web=read_json(OUT/'raw_data/web_maps'/(v['map_id']+'_archive.json.gz'))
        for name,s in v['recommendations'].items():
            detail=web['recommendation_details'][name]; total=np.sum([[p['distance_m'],p['energy_Wh'],p['risk_integral_m']] for p in detail['mission_legs']],axis=0)
            if not np.allclose(total,s['f'],rtol=1e-9,atol=1e-8): errors.append('Mission leg totals '+v['map_id'])
            events=[x['task_id'] for x in detail['mission_events'] if x['kind']=='execute_task']
            if events!=s['order']: errors.append('Mission execution order '+v['map_id'])
    examples=0
    for p in (OUT/'api_examples').glob('*.json'):
        if p.name=='schema.json': continue
        kind={'environment':'Environment','request':'PlanningRequest','result':'PlanningResult','experiment':'ExperimentSummary'}[p.stem.split('_')[-1]]
        try: validate_contract(kind,read_json(p)); examples+=1
        except Exception as e: errors.append('Schema '+p.name+': '+str(e))
    demos=list((OUT/'demo_data').glob('*.json.gz'))
    for p in demos:
        d=read_json(p)
        if d['is_realtime'] or d['data_source']!='historical_precomputed': errors.append('Historical demo incorrectly labeled')
    figures=read_json(OUT/'figures/figure_manifest.json')['figures']
    if len(figures)!=20: errors.append('Figure family count')
    for f in figures:
        png=OUT/'figures'/f['png']; pdf=OUT/'figures'/f['pdf']
        if not png.exists() or not pdf.exists(): errors.append('Missing figure '+f['figure']); continue
        with Image.open(png) as im:
            if abs(im.info.get('dpi',[0])[0]-300)>.1: errors.append('PNG resolution '+f['figure'])
        if not pdf.read_bytes().startswith(b'%PDF'): errors.append('Invalid PDF '+f['figure'])
    for number in range(1,11):
        family=list((OUT/'tables').glob(f'Table{number:02d}_*.csv'))
        if len(family)!=1: errors.append('Missing table family '+str(number)); continue
        for ext in ['.md','.tex']:
            if not family[0].with_suffix(ext).exists(): errors.append('Missing table format '+family[0].name)
    desc=read_json(OUT/'statistics/descriptive.json')
    with (OUT/'tables/Table03_formal_quality.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            r=next(x for x in desc['aggregates'] if x['scope']==row['environment'] and x['method']==row['method'])
            for key in ['hv','igd']:
                if not np.isclose(float(row[key+'_mean']),r['metrics'][key]['mean'],rtol=1e-5,atol=1e-6): errors.append('Table03 numeric mismatch')
    protected=read_json(ROOT/'results/phase2/logs/checkpoint_manifest.json')
    for rel,sha in protected['files'].items():
        if file_hash(ROOT/'results/phase2'/rel)!=sha: errors.append('Phase2 checkpoint changed '+rel)
    snapshot=read_json(ROOT/'snapshots/phase2_manifest.json')
    if file_hash(ROOT/snapshot['file'])!=snapshot['sha256']: errors.append('Phase2 snapshot changed')
    required=['PHASE3_FINAL_RESULTS.md','STATISTICAL_ANALYSIS.md','FINAL_ALGORITHM.md','FINAL_EXPERIMENT_PROTOCOL.md','LIMITATIONS.md','API_CONTRACT.md','FRONTEND_DATA_SPEC.md','DEMO_SCENARIOS.md','COURSE_REPORT_MATERIALS.md']
    for name in required:
        if not (ROOT/'docs'/name).exists(): errors.append('Missing document '+name)
    # A flat reviewable inventory retains record aliases without counting new jobs.
    inventory=[]
    for record in m['records']:
        jid=record['job_id']; job=m['jobs'][jid]; p=result_path(jid)
        summary=read_json(p)['summary']
        inventory.append(dict(record, status=summary['status'], config_hash=job['config_hash'],
            config_json=json.dumps(job['config'],ensure_ascii=False,sort_keys=True,allow_nan=False),
            result_path=p.relative_to(ROOT).as_posix(), result_sha256=file_hash(p),
            failure_reason=summary.get('failure_reason') or ''))
    with (OUT/'logs/job_inventory.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(inventory[0])); writer.writeheader(); writer.writerows(inventory)
    report=dict(passed=not errors,errors=errors,unique_jobs_verified=len(m['jobs']),experiment_records=len(m['records']),map_scenarios=len(m['maps']),formal_maps=40,recommendations_checked=recommendation_count,api_examples_validated=examples,demos=len(demos),figure_families=len(figures),table_families=10,phase2_checkpoints_preserved=len(protected['files']),algorithm_source_unchanged=True,independent_solutions=audit['solutions_checked'])
    write_json(OUT/'audit/delivery_check.json',report); print(json.dumps(report,ensure_ascii=False,indent=2)); assert not errors
if __name__=='__main__': main()
