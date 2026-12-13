"""Map-isolated scoring, independent physics audit and route recommendations."""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']: os.environ[key]='1'
import argparse,time,math
from concurrent.futures import ProcessPoolExecutor,as_completed
from collections import defaultdict
import numpy as np
from pymoo.indicators.hv import HV
from pymoo.indicators.igd import IGD
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting
from backend.optimization.artifacts import ROOT,OUT,digest,file_hash,read_json,write_json,write_checked,checked
from backend.optimization.metrics import hypervolume
from scripts.run_phase3 import load_map,result_path,initialize
from backend.algorithms.astar import search
from scripts.phase3_support import IndependentRouteAudit,nondominated_union,solution_id
from backend.objectives.evaluator import smooth

def score(F,ref,lo,span):
    if not len(F): return dict(hv=0.,igd=None,hv_excluded=0)
    F=(np.asarray(F)-lo)/span; R=(ref-lo)/span
    return dict(hv=float(HV(ref_point=np.full(3,1.1))(F)),igd=float(IGD(R)(F)),hv_excluded=int(np.sum(np.any(F>=1.1,axis=1))))

def analyze_map(payload):
    mid,records,jobs=payload; city,lib,meta=load_map(mid); start=time.perf_counter()
    ids=list(dict.fromkeys(r['job_id'] for r in records)); input_hash={j:file_hash(result_path(j)) for j in ids}; analysis_hash=digest(dict(inputs=input_hash,model=meta.get('model_hash'),analysis_version='phase3-map-analysis-3-baseline-codec'))
    audit_path=OUT/'audit/maps'/(mid+'.json.gz')
    if checked(audit_path,analysis_hash): return read_json(audit_path)['summary']
    loaded={j:read_json(result_path(j)) for j in ids}
    for jid,value in loaded.items():
        side=type(result_path(jid))(str(result_path(jid))+'.sha256.json'); checksum=read_json(side)
        if not checksum.get('summary'): write_json(side,dict(checksum,summary=value['summary']))
    auditor=IndependentRouteAudit(city) if city else None; audit_results={}; errors=[]; job_metrics={}; sol_data={}; decoded_legs={}
    for jid,value in loaded.items():
        job=jobs[jid]; result=value.get('result'); status=value['summary']['status']
        if value['config_hash']!=job['config_hash'] or value['config']!=job['config']: errors.append(dict(job_id=jid,error='config mismatch'))
        if result is None: job_metrics[jid]=[]; continue
        if result['evaluations']!=job['config']['budget']: errors.append(dict(job_id=jid,error='budget mismatch'))
        c=result['counters']
        if c['route_computations']+c['route_cache_hits']!=result['evaluations']: errors.append(dict(job_id=jid,error='cache budget mismatch'))
        if result.get('weight_runs') and sum(v['evaluations'] for v in result['weight_runs'])!=result['evaluations']: errors.append(dict(job_id=jid,error='weighted budget mismatch'))
        if result['solutions']:
            F=np.array([s['f'] for s in result['solutions']])
            if not np.isfinite(F).all() or len(NonDominatedSorting().do(F,only_non_dominated_front=True))!=len(F): errors.append(dict(job_id=jid,error='archive dominance/nonfinite'))
        def collect(result,primary=False):
            metrics=[]
            for s in result['solutions']:
                sid=solution_id(mid,s)
                nodes=[0]+s['order']+[0]; parts=[]
                if len(s['choices'])!=len(nodes)-1: errors.append(dict(job_id=jid,error='candidate gene length'))
                else:
                    for k,(a,b) in enumerate(zip(nodes[:-1],nodes[1:])):
                        index=s['choices'][k]; baseline=job['config']['method'] in ['M1','M2']; lk=(a,b,index,s.get('smoothed',False),job['config']['method'] if baseline else 'shared')
                        if not isinstance(index,int) or not 0<=index<(1 if baseline else len(lib[a,b])): errors.append(dict(job_id=jid,error='candidate gene bounds')); break
                        if lk not in decoded_legs:
                            if baseline: decoded_legs[lk]=search(city,city.points[a],city.points[b],dijkstra=job['config']['method']=='M1')[0]
                            else: decoded_legs[lk]=smooth(city,lib[a,b][index]) if s.get('smoothed',False) else lib[a,b][index]
                        parts.append(decoded_legs[lk] if k==0 else decoded_legs[lk][1:])
                    if len(parts)==len(nodes)-1 and not np.array_equal(np.concatenate(parts),np.array(s['path'])): errors.append(dict(job_id=jid,error='gene trajectory mismatch'))
                if sid not in audit_results:
                    a=auditor.evaluate(s); audit_results[sid]=a
                    if not a['passed']: errors.append(dict(job_id=jid,solution_id=sid,error='physical audit',checks=a['checks']))
                if primary:
                    sol_data[sid]=dict(s,solution_id=sid,source_job_id=jid)
                    metrics.append(dict(solution_id=sid,**audit_results[sid]))
            for sub in result.get('weight_runs',[]): collect(sub)
            return metrics
        job_metrics[jid]=collect(result,True)
    views={}
    for stage in sorted(set(r['stage'] for r in records)):
        group=[r for r in records if r['stage']==stage]; pool=[]
        for r in group:
            value=loaded[r['job_id']]
            for s in value.get('result',{}).get('solutions',[]): pool.append(dict(s,solution_id=solution_id(mid,s),source_job_id=r['job_id']))
        reference=nondominated_union(pool); allF=np.array([s['f'] for s in pool]); ref=np.array([s['f'] for s in reference]); lo=allF.min(0) if len(allF) else np.zeros(3); span=np.maximum(np.ptp(allF,axis=0),1e-9) if len(allF) else np.ones(3)
        entries=[]
        for r in group:
            value=loaded[r['job_id']]; result=value.get('result',{}); F=np.array([s['f'] for s in result.get('solutions',[])])
            indicators=score(F,ref,lo,span)
            if len(F):
                independent_hv=hypervolume((F-lo)/span,np.full(3,1.1))
                independent_igd=float(np.linalg.norm((ref[:,None,:]-F[None,:,:])/span,axis=2).min(axis=1).mean())
                if not np.isclose(independent_hv,indicators['hv'],atol=1e-9) or not np.isclose(independent_igd,indicators['igd'],atol=1e-9): errors.append(dict(job_id=r['job_id'],error='indicator crosscheck'))
            history=[]
            for h in result.get('history',[]): history.append(dict(evaluations=h['evaluations'],**score(h['front'],ref,lo,span)))
            if history and (history[-1]['evaluations']!=value['config']['budget'] or any(a['evaluations']>=b['evaluations'] for a,b in zip(history[:-1],history[1:]))): errors.append(dict(job_id=r['job_id'],error='history budget coordinate'))
            extreme=np.min(F,axis=0).tolist() if len(F) else None; cover=np.ptp(F,axis=0).tolist() if len(F) else None
            counters=result.get('counters',{}); logical=result.get('evaluations',0); hits=counters.get('route_cache_hits',0)
            entries.append(dict(record=r,summary=value['summary'],metrics=indicators,history=history,extreme_objectives=extreme,objective_coverage=cover,cache_hit_rate=hits/logical if logical else 0.,counters=counters,solutions=job_metrics.get(r['job_id'],[])))
        recommendations={}; tradeoff={}
        if reference:
            RF=np.array([s['f'] for s in reference]); ideal=RF.min(0)
            idx=list(np.argmin(RF,axis=0))+[int(np.argmin(np.linalg.norm((RF-ideal)/span,axis=1)))]
            for name,i in zip(['distance','energy','risk','compromise'],idx):
                s=reference[int(i)]; telemetry=auditor.evaluate(s,True)
                recommendations[name]=dict(s,audit=telemetry)
                if not telemetry['passed']: errors.append(dict(error='recommendation failed',solution_id=s['solution_id']))
            distance=np.array(recommendations['distance']['f']); risk=np.array(recommendations['risk']['f']); tradeoff=dict(risk_vs_distance_absolute=(risk-distance).tolist(),risk_vs_distance_relative=[float(v) if abs(b)>1e-8 else None for v,b in zip((risk-distance)/np.maximum(np.abs(distance),1e-8),distance)])
        view=dict(stage=stage,map_id=mid,environment_type=meta['spec']['environment'],tasks=len(city.points)-1 if city else meta['spec']['tasks'],map_seed=meta['spec']['map_seed'],normalization=dict(lo=lo.tolist(),span=span.tolist(),reference_point=[1.1]*3,reference_source='same-map same-stage empirical nondominated union',reference_objectives=ref.tolist(),contributing_job_ids=sorted(set(r['job_id'] for r in group))),entries=entries,reference_solutions=reference,recommendations=recommendations,tradeoff=tradeoff)
        views[stage]=view; write_checked(OUT/'statistics/map_views'/(stage+'_'+mid+'.json.gz'),dict(view,config_hash=analysis_hash))
    summary=dict(map_id=mid,job_count=len(ids),unique_solutions=len(audit_results),failed_solution_count=sum(not a['passed'] for a in audit_results.values()),error_count=len(errors),max_objective_error=max((a['objective_max_error'] for a in audit_results.values()),default=0.),min_clearance_m=min((a['min_clearance_m'] for a in audit_results.values()),default=None),audit_seconds=time.perf_counter()-start,independent_segment_computations=len(auditor.cache) if auditor else 0,independent_segment_cache_hits=auditor.hits if auditor else 0)
    write_checked(audit_path,dict(config_hash=analysis_hash,summary=summary,errors=errors,solution_audits=audit_results,inputs=input_hash)); return summary

def main():
    p=argparse.ArgumentParser(); p.add_argument('--workers',type=int,default=8); p.add_argument('--available',action='store_true'); args=p.parse_args(); manifest=read_json(OUT/'manifest.json'); maps=defaultdict(list)
    for r in manifest['records']: maps[r['map_id']].append(r)
    payloads=[]; pending=[]
    for mid,records in maps.items():
        ids=set(r['job_id'] for r in records)
        if all(checked(result_path(j),manifest['jobs'][j]['config_hash']) for j in ids): payloads.append((mid,records,{j:manifest['jobs'][j] for j in ids}))
        else: pending.append(mid)
    if pending and not args.available: raise ValueError(f'{len(pending)} maps have incomplete jobs; use --available for incremental audit')
    summaries=[]
    with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize) as pool:
        for s in pool.map(analyze_map,payloads): summaries.append(s); print(s,flush=True)
    report=dict(complete=not pending,maps_analyzed=len(summaries),maps_pending=pending,jobs_checked=sum(s['job_count'] for s in summaries),solutions_checked=sum(s['unique_solutions'] for s in summaries),failed_solutions=sum(s['failed_solution_count'] for s in summaries),errors=sum(s['error_count'] for s in summaries),max_objective_error=max((s['max_objective_error'] for s in summaries),default=0.),min_clearance_m=min((s['min_clearance_m'] for s in summaries if s['min_clearance_m'] is not None),default=None),summaries=summaries)
    write_json(OUT/'audit/final_audit.json',report)
    assert not report['errors'] and not report['failed_solutions'],report
if __name__=='__main__': main()
