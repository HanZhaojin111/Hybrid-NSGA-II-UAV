"""Explicit abnormal-input outcomes; no infeasible mission is called success."""
import numpy as np
from backend.environment.city import generate,City
from backend.api.validation import validate_environment
from backend.algorithms.astar import build_library,search
from backend.algorithms.nsga2 import optimize
from backend.optimization.artifacts import OUT,write_json

def main():
    rows=[]
    for name in ['target_blocked','base_unavailable','duplicate_targets','empty_tasks']:
        c=generate('Simple',seed=501)
        if name=='target_blocked': c.blocked[c.points[1,1],c.points[1,0]]=True
        if name=='base_unavailable': c.blocked[c.points[0,1],c.points[0,0]]=True
        if name=='duplicate_targets': c.points[1]=c.points[0]
        if name=='empty_tasks': c.points=c.points[:1]
        try: validate_environment(c); passed=False; error=None
        except ValueError as e: passed=True; error=str(e)
        rows.append(dict(case=name,passed=passed,error=error))
    for name in ['unreachable','max_airspeed_insufficient','wind_infeasible','return_infeasible']:
        z=np.zeros((8,8),bool); wind=np.zeros((8,8,2)); c=City(z,np.ones(z.shape),wind,np.array([[1,3],[6,3]]),z.copy(),{})
        if name=='unreachable': c.blocked[:,4]=True; c.raw=c.blocked.copy()
        if name=='max_airspeed_insufficient': c.max_air=2.
        if name=='wind_infeasible': c.wind[:,:,0]=20.; c.max_air=10.
        if name=='return_infeasible': c.wind[:,:,0]=12.; c.max_air=10.
        outbound=None
        try:
            if name=='return_infeasible': outbound=search(c,c.points[0],c.points[1])[0].tolist(); search(c,c.points[1],c.points[0])
            else: build_library(c)
            passed=False; error=None
        except ValueError as e: passed=True; error=str(e)
        rows.append(dict(case=name,passed=passed,error=error,outbound_path=outbound))
    c=generate('Simple',seed=501); c.battery=.00001; lib,_=build_library(c); r=optimize(c,lib,seed=1300,budget=100,population=16)
    lower=2*np.max(np.linalg.norm((c.points[1:]-c.points[0])*c.cell,axis=1))*c.p0/c.speed/3600
    rows.append(dict(case='battery_too_low',passed=bool(not r['solutions'] and c.battery<lower),error='BATTERY_INSUFFICIENT_CERTIFIED',battery_Wh=c.battery,lower_bound_Wh=float(lower),logical_evaluations=r['evaluations'],feasibility_rate=r['feasibility_rate']))
    write_json(OUT/'robustness/abnormal_inputs.json',rows); assert all(v['passed'] for v in rows); print('9 abnormal cases passed')
if __name__=='__main__': main()
