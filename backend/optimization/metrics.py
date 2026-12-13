"""Exact three-dimensional hypervolume by dimension sweep."""
import numpy as np
from backend.optimization.pareto import fronts

def hypervolume(F,reference):
    F=np.asarray(F,float); ref=np.asarray(reference,float)
    if not np.isfinite(F).all() or not np.isfinite(ref).all(): raise ValueError("Nonfinite hypervolume input")
    if not len(F): return 0.
    F=F[np.all(F<ref,axis=1)]
    if not len(F): return 0.
    if len(ref)==1: return float(ref[0]-F[:,0].min())
    xs=np.unique(np.r_[F[:,0],ref[0]]); total=0.
    for a,b in zip(xs[:-1],xs[1:]):
        total+=(b-a)*hypervolume(F[F[:,0]<=a,1:],ref[1:])
    return float(total)

def indicators(solutions,reference,lo,span):
    solutions=[s for s in solutions if s.get('violation',0)==0]
    if not solutions: return {'hv':0.,'igd':None}
    F=(np.array([s['f'] for s in solutions])-lo)/span; R=(reference-lo)/span
    return {'hv':hypervolume(F,np.full(3,1.1)),'igd':float(np.min(np.linalg.norm(R[:,None]-F[None,:],axis=2),axis=1).mean())}
