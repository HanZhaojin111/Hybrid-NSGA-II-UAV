from .nsga2 import optimize

def hybrid_nsga2(city,lib,**kwargs):
    return optimize(city,lib,heuristic=True,local=True,smoothing=True,**kwargs)
