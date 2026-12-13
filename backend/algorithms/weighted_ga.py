from .nsga2 import optimize

def weighted_ga(city,lib,**kwargs):
    return optimize(city,lib,weighted=True,**kwargs)
