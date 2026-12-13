"""Small genuine reproduction experiment; never writes formal Phase3 results."""
import argparse,time,json,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from backend.environment.city import generate
from backend.algorithms.astar import build_library,search
from backend.algorithms.nsga2 import optimize,Evaluator,nearest
from scripts.phase3_support import IndependentRouteAudit
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',default='results/github_release/reproducibility/smoke');args=p.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((ROOT/'configs/phase3_frozen.json').read_text(encoding='utf-8'))['source']['files']
    assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in frozen.items()),'Frozen source checksum mismatch'
    start=time.perf_counter();city=generate('Simple',seed=2027,tasks=3);lib,stats=build_library(city)
    pa,sa=search(city,city.points[0],city.points[1]);pd,sd=search(city,city.points[0],city.points[1],dijkstra=True);assert abs(sa['cost']-sd['cost'])<1e-9
    results={};audits={};checker=IndependentRouteAudit(city)
    for method in ['M1','M2','M3','M4','M5']:
        if method in ['M1','M2']:
            order=nearest(city,lib);nodes=[0]+order+[0];routes={(a,b):[search(city,city.points[a],city.points[b],dijkstra=method=='M1')[0]] for a,b in zip(nodes[:-1],nodes[1:])};ev=Evaluator(city,routes,1);s=ev.evaluate(order,[0]*(len(order)+1));r=dict(solutions=[s] if s['violation']==0 else [],evaluations=1)
        else:
            r=optimize(city,lib,seed=2027,budget=128,population=12,weighted=method=='M3',weighted_seeded=method=='M3',heuristic=method=='M5',local=method=='M5',smoothing=method=='M5',heuristic_ratio=.4,local_frequency=.1,mutation_probability=.4,crossover_probability=.7 if method=='M3' else .9)
        assert r['solutions'],method+' has no feasible smoke solution'
        audits[method]=[checker.evaluate(s) for s in r['solutions']];assert all(a['passed'] for a in audits[method]),(method,audits[method]);results[method]=r
    fig=plt.figure(figsize=(8,5));ax=fig.add_subplot(111,projection='3d')
    for method,r in results.items():
        f=np.array([s['f'] for s in r['solutions']]);ax.scatter(f[:,0],f[:,1],f[:,2],label=method,s=25)
    ax.set(xlabel='Distance (m)',ylabel='Energy (Wh)',zlabel='Risk integral (m)',title='Small reproduction experiment (not formal results)');ax.legend();fig.tight_layout();fig.savefig(out/'pareto_smoke.png',dpi=180);fig.savefig(out/'pareto_smoke.pdf');plt.close(fig)
    report=dict(passed=True,scope='new small reproduction smoke, excluded from formal statistics',seed=2027,tasks=3,budget=128,source_files_verified=len(frozen),astar_cost=sa['cost'],dijkstra_cost=sd['cost'],results=results,independent_audits=audits,seconds=time.perf_counter()-start)
    (out/'smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(dict(passed=True,source_files=len(frozen),methods={k:len(v['solutions']) for k,v in results.items()},seconds=report['seconds']),indent=2))
if __name__=='__main__':main()
