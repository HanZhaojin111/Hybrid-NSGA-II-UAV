"""Optional scaling experiment; budgets remain explicit and bounded."""
import argparse
from scripts.run_phase1 import dump,ROOT
from backend.environment.city import generate
from backend.algorithms.astar import build_library
from backend.algorithms.nsga2 import optimize

def main():
    p=argparse.ArgumentParser(); p.add_argument('--budget',type=int,default=400); args=p.parse_args(); runs=[]
    for tasks in [5,10,15,20]:
        city=generate('Urban',tasks=tasks); lib,stats=build_library(city)
        for seed in [0,1,2]:
            result=optimize(city,lib,seed=seed,budget=args.budget,heuristic=True,local=True,smoothing=True)
            runs.append(dict(tasks=tasks,seed=seed,precompute=stats,result=result))
    dump(ROOT/'results/raw_data/scalability.json',runs)
if __name__=='__main__': main()
