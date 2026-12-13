"""Read serialized outputs and independently re-evaluate all published solutions."""
import json
from pathlib import Path
import numpy as np
from backend.environment.city import generate
from backend.objectives.evaluator import validate
from backend.optimization.pareto import fronts
from scripts.run_phase1 import ROOT,dump

def main():
    count=0; errors=[]; budgets=[]; local=[]
    for name in ['Simple','Urban']:
        city=generate(name); runs=json.loads((ROOT/'results/raw_data'/f'{name}_runs.json').read_text(encoding='utf-8'))
        for run in runs:
            if run['method'] in ['M3','M4','M5']: budgets.append(run['evaluations'])
            F=[]
            for s in run['solutions']:
                f,c=validate(city,s['path'],s['order']); count+=1; F.append(f)
                if not all(c.values()) or not np.allclose(f,s['f'],rtol=1e-10,atol=1e-8): errors.append([name,run['method'],run['seed']])
            if F and len(fronts(F)[0])!=len(F): errors.append([name,run['method'],'dominated archive'])
    import csv
    with (ROOT/'results/tables/local_search.csv').open(encoding='utf-8') as f: data=list(csv.DictReader(f))
    for a in [r for r in data if r['method']=='M1']:
        b=next(r for r in data if r['method']=='M2' and all(a[k]==r[k] for k in ['environment','start','goal']))
        if not np.isclose(float(a['cost']),float(b['cost']),atol=1e-9): errors.append(['local cost mismatch',a])
        local.append({'environment':a['environment'],'start':a['start'],'goal':a['goal'],'equal':bool(np.isclose(float(a['cost']),float(b['cost'])))})
    exact=json.loads((ROOT/'results/raw_data/exact_reference.json').read_text(encoding='utf-8'))
    if not exact['finite_space_verified']: errors.append(['finite reference failed'])
    report=dict(published_solutions_checked=count,errors=errors,equal_stochastic_budgets=len(set(budgets))==1,evaluations=sorted(set(budgets)),local_pairs=len(local),local_costs_all_equal=all(r['equal'] for r in local),exact_evaluations=exact['evaluations'],exact_pareto_size=len(exact['solutions']),finite_space_verified=exact['finite_space_verified'])
    dump(ROOT/'results/logs/audit.json',report); print(json.dumps(report,indent=2)); assert not errors and report['equal_stochastic_budgets']
if __name__=='__main__': main()
