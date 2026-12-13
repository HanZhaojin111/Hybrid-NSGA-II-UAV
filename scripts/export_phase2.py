"""Export exact map arrays and candidate-space sizes for every completed job context."""
import json,hashlib
import numpy as np
from scripts.audit_phase2 import ROOT,OUT,dump
from backend.environment.city import generate
from backend.algorithms.astar import build_library,WEIGHTS

def main():
    contexts={}
    for stage in ['sensitivity','ablation','benchmarks','scalability']:
        for r in json.loads((OUT/f'raw_data/{stage}_scored.json').read_text(encoding='utf-8')):
            j=r['job']; ck=(j['environment'],j['map_seed'],j.get('tasks')); contexts[ck]=j
    for ck,j in contexts.items():
        city=generate(ck[0],seed=ck[1],tasks=ck[2]); name=f"{ck[0].replace(' ','_')}_{ck[1]}_{len(city.points)-1}"
        np.savez_compressed(OUT/'raw_data'/f'{name}_environment.npz',blocked=city.blocked,raw=city.raw,wind=city.wind,risk=city.risk,points=city.points)
        dump(OUT/'raw_data'/f'{name}_environment.json',city.config)
    stats=[]
    for env in ['Simple','Urban','Dense','Complex Wind']:
        city=generate(env,seed=89); lib,s=build_library(city); counts=[len(ps) for ps in lib.values()]
        np.savez_compressed(OUT/'raw_data'/f"{env.replace(' ','_')}_89_library.npz",**{f'{a}_{b}_{i}':p for (a,b),ps in lib.items() for i,p in enumerate(ps)})
        stats.append(dict(environment=env,map_seed=89,generation_weights=len(WEIGHTS),directed_pairs=len(lib),actual_candidates_min=min(counts),actual_candidates_max=max(counts),actual_candidates_mean=float(np.mean(counts)),**s))
    dump(OUT/'audit/candidate_library_statistics.json',stats)
if __name__=='__main__': main()
