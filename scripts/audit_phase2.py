"""Independent audit of Phase 1 anomalies and Phase 2 algorithm primitives."""
import json,time,cProfile,pstats,tracemalloc,itertools
from pathlib import Path
import numpy as np
from pymoo.indicators.hv import HV
from pymoo.indicators.igd import IGD
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting
from pymoo.operators.survival.rank_and_crowding.metrics import calc_crowding_distance
from backend.environment.city import generate,City
from backend.algorithms.astar import search,graph,build_library,WEIGHTS
from backend.algorithms.nsga2 import Evaluator,optimize
from backend.objectives.evaluator import objectives,validate,smooth
from backend.objectives.reference_phase1 import objectives as old_objectives,validate as old_validate
from backend.objectives.independent import independent_objectives,audit_solution
from backend.optimization.pareto import fronts,crowding,archive
from backend.optimization.metrics import hypervolume,indicators
from backend.optimization.exact import exhaustive
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results/phase2'
def dump(p,x):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

def numerical_resampling():
    city=generate('Complex Wind',seed=101); path=np.array([[2.,3.],[27.,24.]])
    reference=objectives(city,path,step_m=.1)[0]; rows=[]
    for step in [10.,5.,2.5,1.]:
        f,_=objectives(city,path,step_m=step); dense,_=objectives(city,np.linspace(path[0],path[-1],101),step_m=step)
        rows.append(dict(step_m=step,objectives=f.tolist(),reference=reference.tolist(),absolute_error=np.abs(f-reference).tolist(),relative_error=(np.abs(f-reference)/np.maximum(reference,1e-12)).tolist(),resampling_discrepancy=np.abs(f-dense).tolist()))
    dump(OUT/'audit/variable_wind_resampling.json',dict(environment='Complex Wind',map_seed=101,path=path.tolist(),purpose='Quadrature-only straight segment test, not a claimed feasible mission',rows=rows))

def run():
    evidence=[]; metric_checks=[]; diversity=[]
    for name in ['Simple','Urban']:
        city=generate(name); runs=json.loads((ROOT/f'results/raw_data/{name}_runs.json').read_text())
        a,b=runs[:2]; assert a['solutions'][0]['order']==b['solutions'][0]['order']
        nodes=[0]+a['solutions'][0]['order']+[0]
        for i,j in zip(nodes[:-1],nodes[1:]):
            row=dict(environment=name,start=i,goal=j)
            for tag,is_dijkstra in [('M1',True),('M2',False)]:
                p,s=search(city,city.points[i],city.points[j],dijkstra=is_dijkstra)
                f,_=old_objectives(city,p); row[tag]=dict(path=p.tolist(),f=f.tolist(),**s)
            row['equal_cost']=bool(np.isclose(row['M1']['cost'],row['M2']['cost'],atol=1e-10)); row['same_path']=row['M1']['path']==row['M2']['path']; evidence.append(row)
        lo=np.array(runs[0]['hv_normalization']['lo']); span=np.array(runs[0]['hv_normalization']['span']); R=np.array([s['f'] for s in archive([s for r in runs for s in r['solutions']])]); R=(R-lo)/span
        for r in runs:
            F=(np.array([s['f'] for s in r['solutions']])-lo)/span
            hv=float(HV(ref_point=np.ones(3)*1.1)(F)); igd=float(IGD(R)(F)); metric_checks.append(dict(environment=name,method=r['method'],seed=r['seed'],hv_original=r['hv'],hv_independent=hv,igd_original=r['igd'],igd_independent=igd,max_normalized=float(F.max()),finite=bool(np.isfinite(F).all())))
            assert np.isclose(hv,r['hv'],atol=1e-10) and np.isclose(igd,r['igd'],atol=1e-10)
            if r['method'] in ['M4','M5']:
                diversity.append(dict(environment=name,method=r['method'],seed=r['seed'],size=len(F),minimum=F.min(0).tolist(),maximum=F.max(0).tolist(),span=np.ptp(F,axis=0).tolist()))
    dump(OUT/'audit/phase1_segment_comparison.json',evidence); dump(OUT/'audit/phase1_metrics_crosscheck.json',metric_checks); dump(OUT/'audit/phase1_diversity.json',diversity)
    local=[]; rng=np.random.default_rng(987)
    for name in ['Simple','Urban','Dense','Complex Wind']:
        for seed in [51,52,53,54,55]:
            city=generate(name,seed=seed); g=graph(city); points=list(g)
            for case in range(5):
                a,b=[points[i] for i in rng.choice(len(points),2,False)]; weight=WEIGHTS[case%4]
                try:
                    p,sa=search(city,a,b,weight); q,sd=search(city,a,b,weight,True)
                except ValueError:
                    # Select endpoints in the known common task component instead of ignoring disconnected cases.
                    a,b=city.points[0],city.points[1]; p,sa=search(city,a,b,weight); q,sd=search(city,a,b,weight,True)
                h=lambda u:weight[0]*np.linalg.norm(np.subtract(u,b))
                consistent=all(h(u)<=float(f@(np.array(weight)/[city.cell,.05,city.cell*.3]))+h(v)+1e-9 for u,edges in g.items() for v,f in edges)
                assert consistent and np.isclose(sa['cost'],sd['cost'])
                local.append(dict(environment=name,map_seed=seed,weight=weight,start=list(map(int,a)),goal=list(map(int,b)),astar=sa,dijkstra=sd,consistent=consistent,safe=all(city.line_safe(x,y) for x,y in zip(p[:-1],p[1:]))))
    dump(OUT/'audit/local_search_100.json',local)
    sorting=[]
    for seed in range(30):
        F=np.random.default_rng(seed).random((50,3)); own=fronts(F); ref=NonDominatedSorting().do(F)
        assert [set(x) for x in own]==[set(x) for x in ref]
        c=crowding(F); pc=calc_crowding_distance(F)*3
        assert np.allclose(c,pc)
        sorting.append(dict(seed=seed,fronts=len(own),passed=True))
    dump(OUT/'audit/nsga_pymoo.json',sorting)
    # Controlled candidate counts keep enumeration finite for 3,4,5 tasks.
    exact_rows=[]
    for tasks,seed,cap in [(3,17,2),(4,19,2),(5,23,1)]:
        city=generate('Simple',seed=seed,size=22,tasks=tasks); lib,_=build_library(city,WEIGHTS[:cap]); start=time.perf_counter(); exact=exhaustive(city,lib,max_evaluations=10000); seconds=time.perf_counter()-start
        F=np.array([s['f'] for s in exact['solutions']]); lo=F.min(0); span=np.maximum(np.ptp(F,axis=0),1e-9)
        er=dict(tasks=tasks,map_seed=seed,candidate_limit=cap,enumerated=exact['evaluations'],exact_size=len(F),enumeration_seconds=seconds,runs=[])
        approximate_runs=[]
        for method in ['M4','M5_no_smoothing']:
            r=optimize(city,lib,seed=100,budget=1000,population=32,heuristic=method!='M4',local=method!='M4')
            approximate_runs.append(dict(method=method,result=r))
            score=indicators(r['solutions'],F,lo,span); exact_hv=hypervolume((F-lo)/span,[1.1]*3)
            found=sum(any(np.allclose(s['f'],f,rtol=1e-9,atol=1e-8) for s in r['solutions']) for f in F)
            er['runs'].append(dict(method=method,**score,hv_gap=exact_hv-score['hv'],exact_recovery=found/len(F),seconds=r['seconds'],evaluations=r['evaluations']))
        dump(OUT/f'audit/exact_{tasks}.json',dict(summary=er,exact=exact,approximate_runs=approximate_runs)); exact_rows.append(er)
    dump(OUT/'audit/exact_summary.json',exact_rows)
    # Physics: independent analytic references and integration step sweep.
    z=np.zeros((32,32),bool); city=City(z,np.ones((32,32)),np.zeros((32,32,2)),np.array([[1,1],[21,1]]),z.copy(),{})
    energy=[]
    for wind in [(0,0),(3,0),(-3,0),(0,3)]:
        city.wind[:]=wind
        for distance in [50.,100.,200.]:
            p=[[1,1],[1+distance/10,1]]; f,_=objectives(city,p)
            reference=(city.p0+city.k*np.linalg.norm(np.array([8,0])-wind)**3)*distance/8/3600
            assert np.isclose(f[1],reference,rtol=1e-12); energy.append(dict(wind=list(wind),distance_m=distance,Wh=float(f[1]),reference_Wh=float(reference)))
    integration=[]; y,x=np.mgrid[:32,:32]; city.wind[:]=[2.,.5]
    for field in ['constant','linear','variable']:
        city.risk[:]=1 if field=='constant' else (.01*x+.02*y if field=='linear' else np.exp(-((x-12)**2+(y-17)**2)/60))
        p=np.array([[2.,3.],[27.,24.]])
        ref=objectives(city,p,step_m=.1)[0]
        for step in [10.,5.,2.5,1.]:
            t=time.perf_counter(); f,_=objectives(city,p,step_m=step); elapsed=time.perf_counter()-t
            dense=np.linspace(p[0],p[-1],101); fd,_=objectives(city,dense,step_m=step)
            integration.append(dict(field=field,step_m=step,risk=float(f[2]),reference_risk=float(ref[2]),absolute_error=float(abs(f[2]-ref[2])),relative_error=float(abs(f[2]-ref[2])/ref[2]),resampling_error=float(abs(fd[2]-f[2])),seconds=elapsed))
    dump(OUT/'audit/energy_analytic.json',energy); dump(OUT/'audit/integration.json',integration)
    # Identical chromosome batch, identical physical accuracy, with and without caches.
    city=generate(); lib,_=build_library(city); rng=np.random.default_rng(77); chrom=[]
    for _ in range(100):
        o=rng.permutation(np.arange(1,len(city.points))).tolist(); nodes=[0]+o+[0]; c=[int(rng.integers(len(lib[a,b]))) for a,b in zip(nodes[:-1],nodes[1:])]; chrom.append((o,c))
    chrom=chrom+chrom; records=[]; target=None
    for mode in ['old_full','cached']:
        tracemalloc.start(); start=time.perf_counter(); prof=cProfile.Profile(); prof.enable(); values=[]
        if mode=='cached': ev=Evaluator(city,lib,len(chrom))
        for o,c in chrom:
            if mode=='old_full':
                nodes=[0]+o+[0]; legs=[lib[a,b][c[k]] for k,(a,b) in enumerate(zip(nodes[:-1],nodes[1:]))]; p=np.concatenate([legs[0]]+[l[1:] for l in legs[1:]]); f,_=old_validate(city,p,o)
            else: f=ev.evaluate(o,c)['f']
            values.append(f)
        prof.disable(); elapsed=time.perf_counter()-start; peak=tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
        prof.dump_stats(str(OUT/f'benchmarks/{mode}.prof'))
        with (OUT/f'benchmarks/{mode}_profile.txt').open('w') as f: pstats.Stats(prof,stream=f).sort_stats('cumtime').print_stats(25)
        if target is None: target=np.array(values); error=0.
        else: error=float(np.max(np.abs(target-values))); assert error<1e-8
        records.append(dict(mode=mode,seconds=elapsed,peak_bytes=peak,max_error=error,logical_evaluations=len(chrom),counters=ev.counters() if mode=='cached' else dict(full_objective_calls=len(chrom))))
    dump(OUT/'benchmarks/performance.json',dict(runs=records,speedup=records[0]['seconds']/records[1]['seconds']))
    numerical_resampling()
    print('Audit completed',len(local),'local cases;',len(exact_rows),'exact instances',flush=True)
if __name__=='__main__': run()
