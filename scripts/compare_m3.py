import json,numpy as np
from scripts.audit_phase2 import ROOT,OUT,dump
from backend.environment.city import generate
from backend.algorithms.astar import build_library
from backend.algorithms.nsga2 import optimize
from backend.optimization.pareto import archive
from backend.optimization.metrics import indicators
rows=[]
for name in ['Simple','Urban']:
 city=generate(name); lib,_=build_library(city)
 old=json.loads((ROOT/f'results/raw_data/{name}_runs.json').read_text())
 new=[optimize(city,lib,seed=seed,budget=400,population=32,weighted=True) for seed in [0,1,2]]
 allsolutions=[s for r in old+new for s in r['solutions']]; reference=np.array([s['f'] for s in archive(allsolutions)]); allF=np.array([s['f'] for s in allsolutions]); lo=allF.min(0); span=np.maximum(np.ptp(allF,axis=0),1e-9)
 for seed,r in zip([0,1,2],new):
  before=next(r for r in old if r['method']=='M3' and r['seed']==seed)
  rows.append(dict(environment=name,seed=seed,before=indicators(before['solutions'],reference,lo,span),after=indicators(r['solutions'],reference,lo,span),old_effective_population=32,new_effective_populations=[max(2,s['evaluations']//6) for s in r['weight_runs']],new_generations=[s['generations'] for s in r['weight_runs']],result=r,reference=dict(lo=lo.tolist(),span=span.tolist(),front=reference.tolist())))
dump(OUT/'audit/M3_before_after.json',rows)
e=json.loads((OUT/'audit/phase1_segment_comparison.json').read_text())
for name in ['Simple','Urban']:
 rs=[r for r in e if r['environment']==name]; print(name,'same costs',all(r['equal_cost'] for r in rs),'different paths',sum(not r['same_path'] for r in rs)); print('M3 HV before/after',[(r['before']['hv'],r['after']['hv']) for r in rows if r['environment']==name])
