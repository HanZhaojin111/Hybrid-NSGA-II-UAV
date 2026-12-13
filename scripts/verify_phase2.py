"""All-solution re-audit and robustness probes, no optimizer internal objectives used."""
import argparse,json,hashlib,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from pymoo.indicators.hv import HV
from pymoo.indicators.igd import IGD
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting
from scripts.audit_phase2 import ROOT,OUT,dump
from backend.environment.city import generate
from backend.objectives.independent import audit_solution
from backend.objectives.evaluator import validate
from backend.algorithms.astar import build_library,search
from backend.algorithms.nsga2 import optimize
_CACHE={}
def verify_one(item):
    ck,s=item; name,seed,tasks=ck[:3]; size=ck[3] if len(ck)>3 else 32
    if ck not in _CACHE: _CACHE[ck]=generate(name,seed=seed,tasks=tasks,size=size)
    return audit_solution(_CACHE[ck],s)

def robust():
    rows=[]
    for density in ['Simple','Dense']:
        for factor in [.5,1.,2.]:
            city=generate(density,seed=111); city.wind*=factor; city.config['wind_multiplier']=factor
            lib,stats=build_library(city); r=optimize(city,lib,budget=400,population=32,seed=90)
            rows.append(dict(case='density_wind',environment=density,obstacle_primitives=city.config['actual_obstacles'],wind_multiplier=factor,feasibility=r['feasibility_rate'],solutions=len(r['solutions']),precompute_seconds=stats['seconds'],seconds=r['seconds']))
    for battery in [.01,1.,160.]:
        city=generate('Simple',seed=111); city.battery=battery; lib,_=build_library(city); r=optimize(city,lib,budget=200,population=16,seed=90)
        rows.append(dict(case='battery',battery_Wh=battery,feasibility=r['feasibility_rate'],solutions=len(r['solutions'])))
    for shift in [0,8,16]:
        city=generate('Simple',seed=111); city.risk=np.roll(city.risk,shift,axis=1); lib,_=build_library(city); r=optimize(city,lib,budget=200,population=16,seed=90)
        rows.append(dict(case='risk_distribution',shift_cells=shift,feasibility=r['feasibility_rate'],solutions=len(r['solutions']),minimum_risk=min(s['f'][2] for s in r['solutions'])))
    city=generate('Simple',seed=111); x,y=city.points[1]; city.blocked[y,x]=True
    try: build_library(city); unreachable=False
    except ValueError: unreachable=True
    rows.append(dict(case='unreachable_task',correctly_reported=unreachable))
    from backend.environment.city import City
    z=np.zeros((8,8),bool); wind=np.zeros((8,8,2)); wind[:,:,0]=12.
    city=City(z,np.ones(z.shape),wind,np.array([[1,3],[6,3]]),z.copy(),{},max_air=10.)
    outbound=bool(len(search(city,city.points[0],city.points[1])[0])>1)
    try: search(city,city.points[1],city.points[0]); return_infeasible=False
    except ValueError: return_infeasible=True
    rows.append(dict(case='outbound_possible_return_impossible',outbound=outbound,return_infeasible=return_infeasible))
    dump(OUT/'audit/robustness.json',rows)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--workers',type=int,default=4); args=p.parse_args(); t=time.perf_counter()
    unique={}; references=0; failed_runs=[]; budget_errors=[]; parameter_errors=[]; metric_errors=[]; archive_errors=[]
    for stage in ['sensitivity','ablation','benchmarks','scalability']:
        rs=json.loads((OUT/f'raw_data/{stage}_scored.json').read_text(encoding='utf-8'))
        for r in rs:
            j=r['job']; ck=(j['environment'],j['map_seed'],j.get('tasks'))
            if r.get('status')=='failed': failed_runs.append(j)
            if j['method'] not in ['M1','M2'] and r['evaluations']!=j['budget']: budget_errors.append(j)
            if stage=='benchmarks' and j['method'] in ['M4','M5']:
                if j.get('mutation_probability')!=json.loads((ROOT/'configs/phase2_frozen.json').read_text())['shared_mutation_probability']: parameter_errors.append(j)
            if r['solutions'] and 'normalization' in r:
                if len(NonDominatedSorting().do(np.array([v['f'] for v in r['solutions']]),only_non_dominated_front=True))!=len(r['solutions']): archive_errors.append(j)
                norm=r['normalization']; lo=np.array(norm['lo']); span=np.array(norm['span'])
                values=(np.array([v['f'] for v in r['solutions']])-lo)/span
                ref=(np.array(norm['front'])-lo)/span
                if not np.isclose(HV(ref_point=np.array(norm['ref']))(values),r['hv'],atol=1e-9) or not np.isclose(IGD(ref)(values),r['igd'],atol=1e-9): metric_errors.append(j)
            def collect(result):
                nonlocal references
                for s in result['solutions']:
                    references+=1; k=hashlib.sha256(repr((ck,s['order'],s['path'],s['f'])).encode()).hexdigest(); unique[k]=(ck,s)
                for sub in result.get('weight_runs',[]): collect(sub)
            collect(r)
    # Include all superseded/interrupted checkpoint outputs; never silently discard inconvenient results.
    for stage in ['sensitivity','ablation','benchmarks','scalability']:
        for p in (OUT/stage).glob('*.json'):
            r=json.loads(p.read_text(encoding='utf-8'))
            if 'job' not in r: continue
            j=r['job']; ck=(j['environment'],j['map_seed'],j.get('tasks'))
            collect(r)
    for tasks,seed in [(3,17),(4,19),(5,23)]:
        ck=('Simple',seed,tasks)
        data=json.loads((OUT/f'audit/exact_{tasks}.json').read_text())
        # These exact instances use size22 rather than the standard32.
        for v in data['exact']['solutions']:
            references+=1; fullck=(ck[0],ck[1],tasks,22); k=hashlib.sha256(repr((fullck,v['order'],v['path'],v['f'])).encode()).hexdigest(); unique[k]=(fullck,v)
        ck=(ck[0],ck[1],tasks,22)
        for row in data.get('approximate_runs',[]): collect(row['result'])
    for row in json.loads((OUT/'audit/M3_before_after.json').read_text()):
        ck=(row['environment'],41,None); collect(row['result'])
    for name in ['Simple','Urban']:
        ck=(name,41,None)
        for row in json.loads((ROOT/f'results/raw_data/{name}_runs.json').read_text()): collect(row)
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        audits=list(executor.map(verify_one,unique.values(),chunksize=10))
    errors=[dict(key=k,**a) for k,a in zip(unique,audits) if not a['passed']]
    report=dict(serialized_solution_references=references,unique_solutions=len(unique),passed=sum(a['passed'] for a in audits),failed=len(errors),errors=errors,failed_runs=failed_runs,budget_errors=budget_errors,shared_operator_errors=parameter_errors,metric_crosscheck_errors=metric_errors,archive_dominance_errors=archive_errors,max_objective_error=max(a['objective_max_error'] for a in audits),minimum_raw_clearance_m=min(a['minimum_raw_clearance_m'] for a in audits),seconds=time.perf_counter()-t)
    dump(OUT/'audit/independent_solution_audit.json',report); print(json.dumps({k:v for k,v in report.items() if k!='errors'},indent=2),flush=True)
    robust(); assert not errors and not failed_runs and not budget_errors and not parameter_errors and not metric_errors and not archive_errors
if __name__=='__main__': main()
