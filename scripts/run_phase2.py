"""Resumable staged Phase 2 tuning, full ablation, validation and scaling.

Independent processes (not agents) use isolated RNGs and per-process library
caches. Every job is checkpointed before aggregation; failures are retained.
"""
import argparse,json,time,hashlib,itertools,traceback,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
import numpy as np
from scripts.audit_phase2 import OUT,ROOT,dump
from backend.environment.city import generate
from backend.environment.identity import model_key
from backend.algorithms.astar import build_library,search,WEIGHTS
from backend.algorithms.nsga2 import optimize,Evaluator,VERSION
from backend.optimization.pareto import archive
from backend.optimization.metrics import indicators
from backend.optimization.provenance import core_fingerprint

SEEDS=[10,11,12,13,14]
FLAGS=[(0,0,0),(1,0,0),(0,1,0),(0,0,1),(1,1,0),(1,0,1),(0,1,1),(1,1,1)]
_CACHE={}
def key(job): return hashlib.sha256(json.dumps(job,sort_keys=True).encode()).hexdigest()[:16]
def worker(job):
    start=time.perf_counter(); ck=(job['environment'],job['map_seed'],job.get('tasks'),job.get('candidate_weights',4))
    if ck not in _CACHE:
        t=time.perf_counter(); city=generate(ck[0],seed=ck[1],tasks=ck[2]); env_seconds=time.perf_counter()-t
        lib,stats=build_library(city,WEIGHTS[:ck[3]]); _CACHE[ck]=(city,lib,stats,env_seconds)
    city,lib,stats,env_seconds=_CACHE[ck]; method=job['method']
    if method in ['M1','M2']:
        t=time.perf_counter(); left=set(range(1,len(city.points))); order=[]; a=0
        while left:
            b=min(left,key=lambda b:np.linalg.norm(city.points[a]-city.points[b])); order.append(b); left.remove(b); a=b
        nodes=[0]+order+[0]; route_lib={}; expanded=0
        # Include fresh graph construction in deterministic baseline timing.
        if hasattr(city,'_graph'): del city._graph
        for a,b in zip(nodes[:-1],nodes[1:]):
            p,s=search(city,city.points[a],city.points[b],dijkstra=method=='M1'); route_lib[a,b]=[p]; expanded+=s['expanded']
        ev=Evaluator(city,route_lib,1); s=ev.evaluate(order,[0]*(len(order)+1))
        r=dict(solutions=archive([s]),evaluations=1,seconds=time.perf_counter()-t,feasibility_rate=float(s['violation']==0),task_completion_rate=float(s['checks']['tasks']),expanded=expanded,counters=ev.counters(),history=[])
        precompute=0.
    else:
        flags=job.get('flags',(method=='M5',)*3)
        r=optimize(city,lib,seed=job['seed'],budget=job['budget'],population=job['population'],weighted=method=='M3',heuristic=bool(flags[0]),local=bool(flags[1]),smoothing=bool(flags[2]),heuristic_ratio=job.get('heuristic_ratio',.2),local_frequency=job.get('local_frequency',.25),mutation_probability=job.get('mutation_probability',.2),crossover_probability=job.get('crossover_probability',.9),adaptive=job.get('adaptive',False),weighted_seeded=job.get('weighted_seeded',False))
        precompute=stats['seconds']; r['expanded']=stats['expanded']
    r.update(source_fingerprint=core_fingerprint(),job=job,version=VERSION,environment=city.config,model_key=model_key(city),environment_seconds=env_seconds,precompute_seconds=precompute,end_to_end_seconds=env_seconds+precompute+r['seconds'],worker_job_wall_seconds=time.perf_counter()-start)
    return r

def execute(jobs,workers=4):
    results=[]; pending=[]; t=time.perf_counter()
    for job in jobs:
        p=OUT/job['stage']/(key(job)+'.json')
        if p.exists():
            restored=json.loads(p.read_text(encoding='utf-8'))
            if restored.get('source_fingerprint') not in [None,core_fingerprint()]: raise RuntimeError('Core source changed: use a new version/output root; do not reuse old checkpoints')
            results.append(restored)
        else: pending.append((job,p))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(worker,j):(j,p) for j,p in pending}
        for future in as_completed(futures):
            j,p=futures[future]
            try: r=future.result()
            except Exception:
                r=dict(job=j,status='failed',traceback=traceback.format_exc(),solutions=[],seconds=0.,evaluations=0,feasibility_rate=0.)
            dump(p,r); results.append(r); print(j['stage'],j['environment'],j['method'],j.get('label',''),j['seed'],round(r['seconds'],3),r.get('status','ok'),flush=True)
    with (OUT/'logs/batches.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(dict(stage=jobs[0]['stage'] if jobs else '',jobs=len(jobs),resumed=len(jobs)-len(pending),executed=len(pending),batch_seconds=time.perf_counter()-t,workers=workers))+'\n')
    return results

def score_group(runs,stage):
    refs={}
    for ck in sorted(set((r['job']['environment'],r['job']['map_seed'],r['job'].get('tasks')) for r in runs)):
        group=[r for r in runs if (r['job']['environment'],r['job']['map_seed'],r['job'].get('tasks'))==ck]
        pool=archive([s for r in group for s in r['solutions']]); F=np.array([s['f'] for s in pool])
        if not len(F): continue
        allF=np.array([s['f'] for r in group for s in r['solutions']]); lo=allF.min(0); span=np.maximum(allF.max(0)-lo,1e-9)
        refs[str(ck)]=dict(front=F.tolist(),lo=lo.tolist(),span=span.tolist(),ref=[1.1]*3,source='empirical nondominated union of all configurations/methods/seeds in this stage and map')
        for r in group:
            r.update(indicators(r['solutions'],F,lo,span)); r['normalization']=refs[str(ck)]
            for h in r.get('history',[]):
                h.update(indicators([dict(f=f,violation=0) for f in h['front']],F,lo,span))
    dump(OUT/'raw_data'/f'{stage}_reference.json',refs)
    dump(OUT/'raw_data'/f'{stage}_scored.json',runs)
    return runs

def job(stage,env,mapseed,method,seed,budget,population,**kw):
    return dict(stage=stage,environment=env,map_seed=mapseed,method=method,seed=seed,budget=budget,population=population,**kw)

def utility(rs):
    # Predeclared map-wise bounded metrics; identical rule for all configurations.
    return float(np.mean([r.get('hv',0)/1.331-r.get('igd',2) if r.get('igd') is not None else -2 for r in rs]))

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--workers',type=int,default=4); parser.add_argument('--stage',choices=['all','sensitivity','ablation','benchmarks','scalability'],default='all'); args=parser.parse_args()
    manifest=dict(version=VERSION,created='2026-12-12',tuning_map_seeds=[71],tuning_optimizer_seeds=[20],ablation_map_seeds=[83],debug_optimizer_seeds=SEEDS,validation_map_seed=89,formal_map_seeds=list(range(201,211)),formal_optimizer_seeds=list(range(1000,1010)),workers=args.workers,accuracy_step_m=5.,budget_grid=[400,1000,2000,4000],population_grid=[32,64,100],hypervolume_reference=[1.1]*3,logical_cache_policy='All requests including cache hits consume budget',selection_rule='maximize mean(HV/1.331 - IGD), then choose smallest budget within 0.05 utility of best; accuracy selection by independent integration audit')
    dump(ROOT/'configs/phase2_manifest.json',manifest)
    frozen_path=ROOT/'configs/phase2_frozen.json'
    if args.stage in ['all','sensitivity']:
        jobs=[]
        for env in ['Simple','Urban']:
            for method in ['M3','M4','M5']:
                for budget in [400,1000,2000,4000]: jobs.append(job('sensitivity',env,71,method,20,budget,32,label='budget'))
                for pop in [32,64,100]: jobs.append(job('sensitivity',env,71,method,20,1000,pop,label='population'))
                for count in [1,2,4]: jobs.append(job('sensitivity',env,71,method,20,1000,32,candidate_weights=count,label='candidates'))
                if method=='M5':
                    for ratio in [0.,.2,.4]: jobs.append(job('sensitivity',env,71,method,20,1000,32,heuristic_ratio=ratio,label='heuristic_ratio'))
                    for freq in [.1,.25,.5]: jobs.append(job('sensitivity',env,71,method,20,1000,32,local_frequency=freq,label='local_frequency'))
                else:
                    for mutation in [.1,.2,.4]: jobs.append(job('sensitivity',env,71,method,20,1000,32,mutation_probability=mutation,label='mutation'))
                    for crossover in [.7,.9,1.]: jobs.append(job('sensitivity',env,71,method,20,1000,32,crossover_probability=crossover,label='crossover'))
        runs=score_group(execute(jobs,args.workers),'sensitivity')
        def subset(label,k,v,method=None): return [r for r in runs if r['job']['label']==label and r['job'].get(k)==v and (method is None or r['job']['method']==method)]
        quality={b:utility(subset('budget','budget',b)) for b in [400,1000,2000,4000]}; best=max(quality.values()); budget=min(b for b in quality if quality[b]>=best-.05)
        pop=max([32,64,100],key=lambda p:utility(subset('population','population',p)))
        ratio=max([0.,.2,.4],key=lambda v:utility(subset('heuristic_ratio','heuristic_ratio',v,'M5')))
        freq=max([.1,.25,.5],key=lambda v:utility(subset('local_frequency','local_frequency',v,'M5')))
        candidates=max([1,2,4],key=lambda v:utility(subset('candidates','candidate_weights',v)))
        frozen=dict(version=VERSION,budget=budget,population=pop,heuristic_ratio=ratio,local_frequency=freq,candidate_weights=candidates,mutation_probability=.2,crossover_probability=.9,flags=[1,1,1],budget_utilities=quality,tuning_only=True)
        for method in ['M3','M4']:
            frozen[method]=dict(mutation_probability=max([.1,.2,.4],key=lambda v:utility(subset('mutation','mutation_probability',v,method))),crossover_probability=max([.7,.9,1.],key=lambda v:utility(subset('crossover','crossover_probability',v,method))))
        frozen['shared_mutation_probability']=frozen['M4']['mutation_probability']
        frozen['shared_crossover_probability']=frozen['M4']['crossover_probability']
        dump(frozen_path,frozen); print('Tuning frozen',frozen,flush=True)
    frozen=json.loads(frozen_path.read_text(encoding='utf-8'))
    if args.stage in ['all','ablation']:
        jobs=[job('ablation',env,83,'M5',seed,frozen['budget'],frozen['population'],flags=list(flags),label=f'A{i}',heuristic_ratio=frozen['heuristic_ratio'],local_frequency=frozen['local_frequency'],candidate_weights=frozen['candidate_weights'],mutation_probability=frozen['shared_mutation_probability'],crossover_probability=frozen['shared_crossover_probability']) for env in ['Simple','Urban'] for seed in SEEDS for i,flags in enumerate(FLAGS)]
        runs=score_group(execute(jobs,args.workers),'ablation')
        scores={f'A{i}':utility([r for r in runs if r['job']['label']==f'A{i}']) for i in range(8)}
        winner=max(scores,key=scores.get); frozen.update(flags=list(FLAGS[int(winner[1:])]),ablation_utilities=scores,selected_ablation=winner); dump(frozen_path,frozen); print('Mechanisms frozen',winner,flush=True)
    if args.stage in ['all','benchmarks']:
        jobs=[]
        for env in ['Simple','Urban','Dense','Complex Wind']:
            for method in ['M1','M2','M3','M4','M5']:
                for seed in ([0] if method in ['M1','M2'] else SEEDS):
                    kw=dict(candidate_weights=frozen['candidate_weights'])
                    if method=='M5': kw.update(flags=frozen['flags'],heuristic_ratio=frozen['heuristic_ratio'],local_frequency=frozen['local_frequency'])
                    kw.update(frozen.get(method,{}))
                    if method in ['M4','M5']: kw.update(mutation_probability=frozen['shared_mutation_probability'],crossover_probability=frozen['shared_crossover_probability'])
                    jobs.append(job('benchmarks',env,89,method,seed,frozen['budget'],frozen['population'],**kw))
        score_group(execute(jobs,args.workers),'benchmarks')
    if args.stage in ['all','scalability']:
        jobs=[job('scalability','Urban',97,'M5',10,1000,32,tasks=tasks,flags=frozen['flags'],candidate_weights=frozen['candidate_weights'],heuristic_ratio=frozen['heuristic_ratio'],local_frequency=frozen['local_frequency']) for tasks in [5,10,20,30,50]]
        score_group(execute(jobs,args.workers),'scalability')
    print('Requested stages completed',flush=True)
if __name__=='__main__': main()
