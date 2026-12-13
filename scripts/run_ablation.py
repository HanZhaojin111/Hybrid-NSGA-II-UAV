"""Optional full 2^3 ablation; not run by the preliminary suite."""
import argparse,itertools
from scripts.run_phase1 import dump,ROOT
from backend.environment.city import generate
from backend.algorithms.astar import build_library
from backend.algorithms.nsga2 import optimize

def main():
    p=argparse.ArgumentParser(); p.add_argument('--budget',type=int,default=400); p.add_argument('--seed',type=int,default=0); args=p.parse_args()
    city=generate('Simple'); lib,stats=build_library(city); runs=[]
    for flags in itertools.product([False,True],repeat=3):
        config=dict(zip(['heuristic','local','smoothing'],flags)); result=optimize(city,lib,seed=args.seed,budget=args.budget,**config); runs.append(dict(flags=config,result=result))
    dump(ROOT/'results/raw_data/ablation.json',dict(precompute=stats,runs=runs))
if __name__=='__main__': main()
