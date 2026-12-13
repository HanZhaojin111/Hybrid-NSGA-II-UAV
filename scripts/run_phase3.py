"""Frozen Phase 3 job manifest. A0/A7 are aliases, never duplicate samples."""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']: os.environ[key]='1'
import argparse,json,time,traceback,io,sys,platform
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from collections import OrderedDict,Counter
import numpy as np
import psutil
from backend.optimization.artifacts import ROOT,OUT,digest,file_hash,atomic_bytes,read_json,write_json,write_checked,checked
from backend.environment.city import generate,City
from backend.environment.identity import model_key
from backend.algorithms.astar import build_library,search,WEIGHTS
from backend.algorithms.nsga2 import optimize,Evaluator
from backend.api.validation import validate_environment

FLAGS=[(0,0,0),(1,0,0),(0,1,0),(0,0,1),(1,1,0),(1,0,1),(0,1,1),(1,1,1)]
_CACHE=OrderedDict()
def frozen_source():
    files={}
    for folder in ['algorithms','environment','objectives','optimization']:
        for p in sorted((ROOT/'backend'/folder).glob('*.py')):
            if p.name=='artifacts.py': continue
            files[p.relative_to(ROOT).as_posix()]=file_hash(p)
    return dict(files=files,sha256=digest(files))

def make_manifest():
    specs={}; jobs={}; records=[]
    def add_map(stage,env,seed,tasks=None,variant=None):
        spec=dict(stage=stage,environment=env,map_seed=seed,tasks=tasks,variant=variant or {})
        map_id=f"{stage}_{env.replace(' ','_')}_{seed}_n{tasks or {'Simple':5,'Urban':10,'Dense':15,'Complex Wind':20}[env]}_"+digest(spec)[:8]
        specs[map_id]=dict(spec,map_id=map_id); return map_id
    def add(stage,map_id,method,seed,budget=4000,flags=None,label=None):
        options=dict(heuristic=False,local=False,smoothing=False,heuristic_ratio=.4,local_frequency=.1,adaptive=False,crossover_probability=.9,mutation_probability=.4,weighted=False,weighted_seeded=False)
        if method=='M3': options.update(weighted=True,weighted_seeded=True,crossover_probability=.7)
        if method=='M5': options.update(heuristic=True,local=True,smoothing=True)
        if flags is not None: options.update(zip(['heuristic','local','smoothing'],map(bool,flags)))
        config=dict(map_id=map_id,method=method,seed=seed,budget=1 if method in ['M1','M2'] else budget,population=64,options=options)
        jid=digest(config)[:24]; jobs[jid]=dict(job_id=jid,config=config,config_hash=digest(config))
        records.append(dict(stage=stage,map_id=map_id,method=method,seed=seed,label=label or method,job_id=jid)); return jid
    for env in ['Simple','Urban','Dense','Complex Wind']:
        for seed in range(201,211):
            mid=add_map('formal',env,seed)
            for method in ['M1','M2']: add('formal',mid,method,0)
            for method in ['M3','M4','M5']:
                for s in range(1000,1010): add('formal',mid,method,s)
            if seed in [201,202,203]:
                for i,flags in enumerate(FLAGS):
                    method='M4' if i==0 else 'M5' if i==7 else 'NSGA'
                    for s in range(1000,1010): add('ablation',mid,method,s,flags=flags if i not in [0,7] else None,label=f'A{i}')
    for n in [5,10,20,30,50]:
        for seed in range(301,306):
            mid=add_map('scale','Urban',seed,tasks=n)
            for method in ['M3','M4','M5']:
                for s in range(1100,1105): add('scalability',mid,method,s,budget=1000)
    variants=[]
    for v in [0.,.5,1.,2.]: variants.append(('wind','Complex Wind',401,10,dict(wind_multiplier=v)))
    for env in ['Simple','Urban','Dense']: variants.append(('density',env,402,10,{}))
    for shift,mult in [(0,1.),(8,1.),(8,2.)]: variants.append(('risk','Urban',403,10,dict(risk_shift=shift,risk_multiplier=mult)))
    for battery in [160.,10.,5.,.01]: variants.append(('battery','Urban',404,10,dict(battery=battery)))
    for family,env,seed,n,variant in variants:
        mid=add_map('robust_'+family,env,seed,n,variant)
        for method in ['M3','M4','M5']: add('robustness',mid,method,1200,budget=1000,label=family)
    protocol=dict(version='phase3-frozen-1',created='2026-12-12',algorithm='2.0.0 / M3 nn-seeded-v2',source=frozen_source(),phase2_config=read_json(ROOT/'configs/phase2_frozen.json'),main_budget=4000,scale_budget=1000,population=64,main_maps=list(range(201,211)),main_seeds=list(range(1000,1010)),ablation_maps=[201,202,203],scale_maps=list(range(301,306)),scale_seeds=list(range(1100,1105)),bootstrap_seed=9090,bootstrap_replicates=10000,primary_family=['M5-M4 HV','M5-M4 IGD'],supplementary_family=['M5-M3 HV','M5-M3 IGD'],alpha=.05,normalization='map-specific shared final archive min/max; reference[1.1]*3; main five methods only',igd='empirical union, not exact global front',relative_improvement='NA if abs baseline <1e-8',pairing='map means; optimizer seeds are within-map replicates, not common random numbers')
    return dict(protocol=protocol,maps=specs,jobs=jobs,records=records,counts=dict(unique_jobs=len(jobs),records=len(records),by_stage=dict(Counter(r['stage'] for r in records))))

def paths(mid): return OUT/'raw_data/maps'/mid

def create_city(spec):
    city=generate(spec['environment'],seed=spec['map_seed'],tasks=spec['tasks']); v=spec['variant']
    city.wind=city.wind*v.get('wind_multiplier',1.); city.risk=np.roll(city.risk,v.get('risk_shift',0),axis=1)*v.get('risk_multiplier',1.); city.battery=v.get('battery',city.battery)
    city.config['phase3_variant']=v; city.config['vehicle']['battery_Wh']=city.battery
    return city

def prepare(spec):
    base=paths(spec['map_id']); meta_path=base/'metadata.json'; start=time.perf_counter()
    if checked(meta_path,digest(spec)):
        meta=read_json(meta_path)
        if meta['status']!='ready' or (file_hash(base/'environment.npz')==meta['environment_hash'] and file_hash(base/'library.npz')==meta['library_hash']): return meta
    try:
        t=time.perf_counter(); city=create_city(spec); validate_environment(city); envtime=time.perf_counter()-t
        buf=io.BytesIO(); np.savez_compressed(buf,blocked=city.blocked,raw=city.raw,risk=city.risk,wind=city.wind,points=city.points); atomic_bytes(base/'environment.npz',buf.getvalue())
        lib,stats=build_library(city,WEIGHTS); buf=io.BytesIO(); np.savez_compressed(buf,**{f'{a}_{b}_{i}':p for (a,b),ps in lib.items() for i,p in enumerate(ps)}); atomic_bytes(base/'library.npz',buf.getvalue())
        counts=[len(v) for v in lib.values()]
        meta=dict(status='ready',config_hash=digest(spec),spec=spec,environment=city.config,vehicle=dict(cell=city.cell,speed=city.speed,max_air=city.max_air,battery=city.battery,p0=city.p0,k=city.k,turn=city.turn,integration_step=city.integration_step),model_hash=model_key(city),environment_seconds=envtime,library_stats=dict(stats,candidates=sum(counts),candidate_min=min(counts),candidate_max=max(counts),candidate_mean=float(np.mean(counts)),rss_bytes=psutil.Process().memory_info().rss),environment_hash=file_hash(base/'environment.npz'),library_hash=file_hash(base/'library.npz'),wall_seconds=time.perf_counter()-start)
    except Exception as e:
        meta=dict(status='environment_failed' if 'city' not in locals() else 'unreachable_or_airspeed',config_hash=digest(spec),spec=spec,error=str(e),traceback=traceback.format_exc(),wall_seconds=time.perf_counter()-start)
    write_checked(meta_path,meta); return meta

def load_map(mid):
    if mid in _CACHE: _CACHE.move_to_end(mid); return _CACHE[mid]
    base=paths(mid); meta=read_json(base/'metadata.json')
    if not checked(base/'metadata.json',digest(meta['spec'])): raise ValueError('Map metadata checksum mismatch')
    if meta['status']!='ready': return None,None,meta
    if file_hash(base/'environment.npz')!=meta['environment_hash'] or file_hash(base/'library.npz')!=meta['library_hash']: raise ValueError('Map array/library checksum mismatch')
    with np.load(base/'environment.npz') as data: arrays={k:data[k] for k in data.files}
    city=City(arrays['blocked'],arrays['risk'],arrays['wind'],arrays['points'],arrays['raw'],meta['environment'],**meta['vehicle'])
    lib={}
    with np.load(base/'library.npz') as data:
        for key in data.files:
            a,b,i=map(int,key.split('_')); lib.setdefault((a,b),[]).append((i,data[key]))
    lib={k:[p for i,p in sorted(v,key=lambda t:t[0])] for k,v in lib.items()}
    if model_key(city)!=meta['model_hash']: raise ValueError('Serialized map model hash mismatch')
    _CACHE[mid]=(city,lib,meta)
    while len(_CACHE)>2: _CACHE.popitem(last=False)
    return city,lib,meta

def result_path(jid): return OUT/'raw_data/jobs'/(jid+'.json.gz')
def execute_job(job):
    c=job['config']; path=result_path(job['job_id'])
    if checked(path,job['config_hash']): return read_json(path)['summary']
    if path.exists():
        quarantine=OUT/'audit/quarantine'/(path.name+'.'+file_hash(path)[:12])
        if not quarantine.exists(): atomic_bytes(quarantine,path.read_bytes())
    start=time.perf_counter(); meta={}
    try:
        city,lib,meta=load_map(c['map_id'])
        if city is None: raise ValueError(meta.get('status')+': '+meta.get('error',''))
        if c['method'] in ['M1','M2']:
            t=time.perf_counter(); left=set(range(1,len(city.points))); order=[]; a=0; expanded=0; route_lib={}
            while left:
                b=min(left,key=lambda b:np.linalg.norm(city.points[a]-city.points[b])); order.append(b); left.remove(b); a=b
            nodes=[0]+order+[0]
            for a,b in zip(nodes[:-1],nodes[1:]):
                p,s=search(city,city.points[a],city.points[b],dijkstra=c['method']=='M1'); route_lib[a,b]=[p]; expanded+=s['expanded']
            ev=Evaluator(city,route_lib,1); sol=ev.evaluate(order,[0]*(len(order)+1)); r=dict(solutions=[sol] if sol['violation']==0 else [],evaluations=1,seconds=time.perf_counter()-t,history=[],counters=ev.counters(),feasibility_rate=float(sol['violation']==0),task_completion_rate=float(sol['checks']['tasks']),expanded=expanded)
            precompute=0.
        else:
            r=optimize(city,lib,seed=c['seed'],budget=c['budget'],population=c['population'],**c['options']); precompute=meta['library_stats']['seconds']; r['expanded']=meta['library_stats']['expanded']
        status='success' if r['solutions'] else 'no_feasible_solution'
        distance_lb=2*float(np.max(np.linalg.norm((city.points[1:]-city.points[0])*city.cell,axis=1)))
        energy_lb=city.p0*distance_lb/city.speed/3600
        reason=None if status=='success' else ('battery_insufficient_certified' if city.battery<energy_lb else 'algorithm_no_feasible_solution_within_budget')
        summary=dict(job_id=job['job_id'],status=status,config_hash=job['config_hash'],map_id=c['map_id'],method=c['method'],seed=c['seed'],evaluations=r['evaluations'],optimization_seconds=r['seconds'],precompute_seconds=precompute,environment_seconds=meta['environment_seconds'],end_to_end_seconds=meta['environment_seconds']+precompute+r['seconds'],feasibility_rate=r['feasibility_rate'],task_completion_rate=r['task_completion_rate'],pareto_size=len(r['solutions']),rss_bytes=psutil.Process().memory_info().rss,error=None,failure_reason=reason,battery_energy_lower_bound_Wh=energy_lb)
        value=dict(job_id=job['job_id'],config_hash=job['config_hash'],config=c,model_hash=meta['model_hash'],algorithm_version='2.0.0',result=r,summary=summary)
    except Exception as e:
        summary=dict(job_id=job['job_id'],status='failed',config_hash=job['config_hash'],map_id=c['map_id'],method=c['method'],seed=c['seed'],evaluations=0,optimization_seconds=time.perf_counter()-start,precompute_seconds=meta.get('library_stats',{}).get('seconds',0.),feasibility_rate=0.,task_completion_rate=0.,pareto_size=0,error=str(e))
        value=dict(job_id=job['job_id'],config_hash=job['config_hash'],config=c,summary=summary,error=str(e),traceback=traceback.format_exc())
    value['worker_job_wall_seconds']=time.perf_counter()-start; write_checked(path,value); return summary

def group_worker(jobs):
    summaries=[]
    for j in jobs: summaries.append(execute_job(j))
    return summaries

def initialize():
    from threadpoolctl import threadpool_limits
    threadpool_limits(limits=1)

def run_jobs(manifest,stage,workers,smoke=False):
    selected=[r for r in manifest['records'] if stage=='all' or r['stage']==stage]; ids=list(dict.fromkeys(r['job_id'] for r in selected)); jobs=[manifest['jobs'][j] for j in ids]
    if smoke:
        jobs=[j for j in jobs if manifest['maps'][j['config']['map_id']]['stage']=='formal' and manifest['maps'][j['config']['map_id']]['map_seed']==201 and j['config']['seed'] in [0,1000]]
    pending=[j for j in jobs if not checked(result_path(j['job_id']),j['config_hash'])]; groups={}
    for j in pending: groups.setdefault(j['config']['map_id'],[]).append(j)
    start=time.perf_counter(); complete=len(jobs)-len(pending); print('jobs',len(jobs),'resumed',complete,'pending',len(pending),flush=True)
    with ProcessPoolExecutor(max_workers=workers,initializer=initialize) as pool:
        futures={pool.submit(group_worker,g):mid for mid,g in groups.items()}
        for f in as_completed(futures):
            values=f.result(); complete+=len(values); print('map batch',futures[f],'completed',len(values),'total',complete,'/',len(jobs),flush=True)
            write_json(OUT/'logs/live_status.json',dict(stage=stage,selected_jobs=len(jobs),completed=complete,pending=len(jobs)-complete,elapsed_seconds=time.perf_counter()-start,workers=workers))
    batch=dict(stage=stage,smoke=smoke,total=len(jobs),executed=len(pending),resumed=len(jobs)-len(pending),workers=workers,seconds=time.perf_counter()-start)
    with (OUT/'logs/batches.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(batch)+'\n')
    return batch

def status(manifest):
    counts=Counter(); stages={}; valid=set(); invalid=[]
    for jid,job in manifest['jobs'].items():
        p=result_path(jid)
        if checked(p,job['config_hash']):
            valid.add(jid); cached=read_json(str(p)+'.sha256.json').get('summary'); counts[(cached or read_json(p)['summary'])['status']]+=1
        elif p.exists(): invalid.append(jid)
    for stage in sorted(set(r['stage'] for r in manifest['records'])):
        recs=[r for r in manifest['records'] if r['stage']==stage]; stages[stage]=dict(total_records=len(recs),completed_records=sum(r['job_id'] in valid for r in recs))
    value=dict(unique_total=len(manifest['jobs']),unique_complete=len(valid),pending=len(manifest['jobs'])-len(valid),statuses=dict(counts),invalid=invalid,stages=stages)
    write_json(OUT/'logs/status.json',value); print(json.dumps(value,indent=2)); return value

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('action',choices=['init','prepare','smoke','run','status']); parser.add_argument('--stage',default='all',choices=['all','formal','ablation','scalability','robustness']); parser.add_argument('--workers',type=int,default=12); args=parser.parse_args()
    for folder in ['raw_data/maps','raw_data/jobs','logs','audit','statistics','formal_benchmark','ablation','scalability','robustness','figures','tables','demo_data','api_examples']: (OUT/folder).mkdir(parents=True,exist_ok=True)
    path=OUT/'manifest.json'
    if args.action=='init':
        manifest=make_manifest()
        if path.exists() and read_json(path)!=manifest: raise ValueError('Existing manifest differs; do not overwrite a frozen experiment')
        write_json(path,manifest); write_json(ROOT/'configs/phase3_frozen.json',manifest['protocol']); print(manifest['counts']); return
    manifest=read_json(path)
    if frozen_source()['sha256']!=manifest['protocol']['source']['sha256']: raise ValueError('Frozen core source changed; audit and a new run version are required')
    if args.action=='status': status(manifest); return
    if args.action=='prepare':
        specs=list(manifest['maps'].values())
        with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize) as pool:
            for meta in pool.map(prepare,specs): print(meta['spec']['map_id'],meta['status'],round(meta['wall_seconds'],2),flush=True)
        return
    if not (OUT/'audit/preflight_passed.json').exists(): raise ValueError('Preflight must pass before formal runs')
    batch=run_jobs(manifest,args.stage,args.workers,smoke=args.action=='smoke'); print(batch,flush=True); status(manifest)
if __name__=='__main__': main()
