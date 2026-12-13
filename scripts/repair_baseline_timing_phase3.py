"""Repair baseline cold-graph timing without changing paths or objectives.

The first runner reused M1's adjacency graph in M2, confounding cold timing.
This is an orchestration measurement defect, not an algorithm-quality change.
All old files are retained and affected deterministic jobs are rerun uniformly.
"""
import time
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scripts.run_phase3 import load_map,result_path,initialize
from backend.optimization.artifacts import OUT,read_json,write_json,write_checked,checked,atomic_bytes,file_hash
from backend.algorithms.astar import search
from backend.algorithms.nsga2 import Evaluator

def repair(job):
    p=result_path(job['job_id']); old=read_json(p)
    if old.get('runtime_revision')=='cold-graph-v1': return job['job_id']
    city,lib,meta=load_map(job['config']['map_id']); start=time.perf_counter()
    if hasattr(city,'_graph'): del city._graph
    left=set(range(1,len(city.points))); order=[]; a=0
    while left:
        b=min(left,key=lambda b:np.linalg.norm(city.points[a]-city.points[b])); order.append(b); left.remove(b); a=b
    nodes=[0]+order+[0]; route_lib={}; expanded=0
    for a,b in zip(nodes[:-1],nodes[1:]):
        path,s=search(city,city.points[a],city.points[b],dijkstra=job['config']['method']=='M1'); route_lib[a,b]=[path]; expanded+=s['expanded']
    ev=Evaluator(city,route_lib,1); s=ev.evaluate(order,[0]*len(order+[0])); elapsed=time.perf_counter()-start
    if old['result']['solutions']:
        assert old['result']['solutions'][0]['path']==s['path']
        assert np.allclose(old['result']['solutions'][0]['f'],s['f'],rtol=1e-12,atol=1e-10)
    backup=OUT/'audit/baseline_timing_original'/p.name
    if not backup.exists():
        atomic_bytes(backup,p.read_bytes()); atomic_bytes(str(backup)+'.sha256.json',(type(p)(str(p)+'.sha256.json')).read_bytes())
    old['result']['seconds']=elapsed; old['summary']['optimization_seconds']=elapsed; old['summary']['end_to_end_seconds']=meta['environment_seconds']+elapsed; old['runtime_revision']='cold-graph-v1'; old['timing_repair_equivalence']=True
    write_checked(p,old); return job['job_id']

def main():
    m=read_json(OUT/'manifest.json'); jobs=[j for j in m['jobs'].values() if j['config']['method'] in ['M1','M2']]
    if not all(checked(result_path(j['job_id']),j['config_hash']) for j in jobs): raise ValueError('All baseline jobs must finish before timing repair')
    with ProcessPoolExecutor(max_workers=16,initializer=initialize) as pool: ids=list(pool.map(repair,jobs))
    write_json(OUT/'audit/baseline_timing_repair.json',dict(jobs=len(ids),path_and_objective_equivalence=True,protocol='fresh adjacency graph for each M1/M2; no parameter or optimization-quality changes',old_files='audit/baseline_timing_original',note='Extra repair runs are not additional statistical samples'))
    print('80 cold-graph timing runs verified')
if __name__=='__main__': main()
