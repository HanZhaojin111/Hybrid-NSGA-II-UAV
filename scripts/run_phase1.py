"""Bounded CPU preliminary benchmark. Run: python -m scripts.run_phase1."""
import argparse,csv,json,time,platform,sys
from pathlib import Path
import numpy as np
from backend.environment.city import generate
from backend.algorithms.astar import build_library,search,WEIGHTS
from backend.algorithms.nsga2 import optimize,nearest,Evaluator
from backend.optimization.pareto import archive
from backend.optimization.exact import exhaustive
from backend.optimization.metrics import indicators
from backend.visualization.plots import environment,results

ROOT=Path(__file__).resolve().parents[1]
def dump(path,value): path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--budget',type=int,default=400); parser.add_argument('--population',type=int,default=32); args=parser.parse_args()
    out=ROOT/'results'; rows=[]; local_rows=[]
    config=dict(budget=args.budget,population=args.population,seeds=[0,1,2],environment_seed=41,weights=WEIGHTS,crossover=.9,mutation=.2,python=sys.version,platform=platform.platform(),note='Preliminary budget; no claim of ranking significance')
    dump(ROOT/'configs/preliminary.json',config)
    for name in ['Simple','Urban','Dense','Complex Wind']:
        t=time.perf_counter(); city=generate(name); env_seconds=time.perf_counter()-t; dump(ROOT/'datasets'/(name.replace(' ','_')+'.json'),dict(config=city.config,points=city.points.tolist(),blocked=city.blocked.tolist(),raw=city.raw.tolist(),risk=city.risk.tolist(),wind=city.wind.tolist()))
        environment(city,out/'figures'); print(name,'environment generated',flush=True)
        if name not in ['Simple','Urban']: continue
        lib,stats=build_library(city); print(name,'library',stats,flush=True)
        np.savez_compressed(out/'raw_data'/(name+'_library.npz'),**{f'{a}_{b}_{i}':p for (a,b),ps in lib.items() for i,p in enumerate(ps)})
        runs=[]
        for method in ['M1','M2']:
            
            if hasattr(city,'_graph'): del city._graph
            t=time.perf_counter(); baseline_lib={}; expanded=0
            # Euclidean nearest neighbor fixes the same task order for both baselines.
            left=set(range(1,len(city.points))); order=[]; a=0
            while left:
                b=min(left,key=lambda b:np.linalg.norm(city.points[a]-city.points[b])); order.append(b); left.remove(b); a=b
            nodes=[0]+order+[0]
            for a,b in zip(nodes[:-1],nodes[1:]):
                p,s=search(city,city.points[a],city.points[b],dijkstra=method=='M1'); baseline_lib[a,b]=[p]; expanded+=s['expanded']
                local_rows.append(dict(environment=name,method=method,start=a,goal=b,**s))
            ev=Evaluator(city,baseline_lib,1); sol=ev.evaluate(order,[0]*len(nodes[:-1])); elapsed=time.perf_counter()-t
            r=dict(method=method,seed=0,solutions=archive([sol]),evaluations=1,seconds=elapsed,expanded=expanded,feasibility_rate=float(sol['violation']==0),task_completion_rate=float(sol['checks']['tasks']),history=[])
            runs.append(r)
        for method in ['M3','M4','M5']:
            for seed in config['seeds']:
                r=optimize(city,lib,seed=seed,budget=args.budget,population=args.population,weighted=method=='M3',heuristic=method=='M5',local=method=='M5',smoothing=method=='M5')
                r.update(method=method,seed=seed,expanded=stats['expanded']); runs.append(r); print(name,method,seed,'solutions',len(r['solutions']),'seconds',round(r['seconds'],2),flush=True)
        merged=archive([s for r in runs for s in r['solutions']]); reference=np.array([s['f'] for s in merged]); lo=reference.min(0)
        allF=np.array([s['f'] for r in runs for s in r['solutions']]); span=np.maximum(allF.max(0)-lo,1e-9)
        for r in runs:
            r.update(indicators(r['solutions'],reference,lo,span)); r.update(environment=name,environment_seconds=env_seconds,precompute_seconds=stats['seconds'] if r['method'] not in ['M1','M2'] else 0.)
            r['end_to_end_seconds']=env_seconds+r['precompute_seconds']+r['seconds']; r['reference_source']='empirical union of all methods and seeds'; r['hv_normalization']={'lo':lo.tolist(),'span':span.tolist(),'reference':[1.1]*3}
            rows.append({k:v for k,v in r.items() if k not in ['solutions','history','weights','normalization','hv_normalization','weight_runs']})
        dump(out/'raw_data'/(name+'_runs.json'),runs); dump(out/'raw_data'/(name+'_recommendations.json'),results(city,runs,out/'figures'))
    tiny=generate('Simple',seed=17,size=18,tasks=3); lib,stats=build_library(tiny,weights=WEIGHTS[:3]); exact=exhaustive(tiny,lib); approx=optimize(tiny,lib,budget=args.budget,population=args.population)
    F=np.array([s['f'] for s in exact['solutions']]); exact['approximate']=approx; exact['finite_space_verified']=all(any(np.all(np.array(s['f'])>=f-1e-8) for f in F) for s in approx['solutions']); dump(out/'raw_data/exact_reference.json',exact)
    for filename,data in [('summary.csv',rows),('local_search.csv',local_rows)]:
        with (out/'tables'/filename).open('w',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=list(data[0])); writer.writeheader(); writer.writerows(data)
    print('Completed; exact reference',exact['evaluations'],len(exact['solutions']),exact['finite_space_verified'],flush=True)
if __name__=='__main__': main()
