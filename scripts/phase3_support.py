"""Independent cached segment physics for Phase 3 audit and UI telemetry.

Caches use only geometry plus an immutable reconstructed map; never optimizer
objective values. All boundary turns are recalculated on the full route.
"""
import math
import numpy as np
from backend.objectives.independent import interpolate,rectangle_clearance
from backend.optimization.artifacts import digest

class IndependentRouteAudit:
    def __init__(self,city): self.city=city; self.cache={}; self.hits=0
    def exact_air(self,a,b):
        city=self.city; a=np.array(a,float); b=np.array(b,float); d=b-a; v=d/np.linalg.norm(d)*city.speed; breaks=[0.,1.]
        for j in range(2):
            if abs(d[j])>1e-12:
                for k in range(math.floor(min(a[j],b[j]))+1,math.ceil(max(a[j],b[j]))):
                    t=(k-a[j])/d[j]
                    if 0<t<1: breaks.append(t)
        breaks=sorted(set(breaks)); maximum=0.
        for lo,hi in zip(breaks[:-1],breaks[1:]):
            pa=a+lo*d; pb=a+hi*d; w0=interpolate(city.wind,pa); wm=interpolate(city.wind,(pa+pb)/2); w1=interpolate(city.wind,pb)
            A=2*(w1+w0-2*wm); B=w1-w0-A; c0=v-w0; c1=-B; c2=-A
            coeff=np.array([2*c0@c1,2*(c1@c1+2*c0@c2),6*c1@c2,4*c2@c2]); coeff[np.abs(coeff)<1e-12]=0
            roots=np.polynomial.polynomial.polyroots(np.trim_zeros(coeff,'b')) if np.any(coeff) else []
            candidates=[0.,1.]+[float(r.real) for r in roots if abs(r.imag)<1e-8 and 0<r.real<1]
            maximum=max(maximum,max(float(np.linalg.norm(c0+t*c1+t*t*c2)) for t in candidates))
        return maximum
    def segment(self,a,b):
        key=tuple(map(float,a))+tuple(map(float,b))
        if key in self.cache: self.hits+=1; return self.cache[key]
        city=self.city; a,b=np.asarray(a,float),np.asarray(b,float); delta=(b-a)*city.cell; L=math.hypot(*delta)
        if L<=0: raise ValueError('Repeated adjacent coordinate')
        direction=delta/L; n=max(1,math.ceil(L/city.integration_step)); E=R=0.; winds=[]
        for t in (np.arange(n)+.5)/n:
            q=a+t*(b-a); wind=interpolate(city.wind,q); winds.append(wind)
            E+=(city.p0+city.k*np.linalg.norm(direction*city.speed-wind)**3)*L/n/city.speed
            R+=float(interpolate(city.risk,q))*L/n
        result=dict(f=np.array([L,E/3600,R]),direction=direction,clearance=rectangle_clearance(np.array([a,b]),city.raw)*city.cell,collision=rectangle_clearance(np.array([a,b]),city.blocked)<=1e-10,air_max=self.exact_air(a,b),wind=np.mean(winds,axis=0))
        self.cache[key]=result; return result
    def evaluate(self,solution,telemetry=False):
        city=self.city; p=np.asarray(solution['path'],float); order=solution['order']; errors=[]
        if p.ndim!=2 or p.shape[1]!=2 or len(p)<2 or not np.isfinite(p).all(): raise ValueError('Malformed trajectory')
        segments=[self.segment(a,b) for a,b in zip(p[:-1],p[1:])]; f=np.sum([v['f'] for v in segments],axis=0)
        directions=np.array([v['direction'] for v in segments]); angles=np.arccos(np.clip(np.sum(directions[:-1]*directions[1:],axis=1),-1,1)); f[1]+=city.turn*angles.sum()/3600
        cursor=0; tasks=True
        for k in order:
            if not 0<k<len(city.points): tasks=False; break
            matches=np.flatnonzero(np.all(np.isclose(p[cursor:],city.points[k]),axis=1))
            if not len(matches): tasks=False; break
            cursor+=int(matches[0])
        minimum=min(v['clearance'] for v in segments); air=max(v['air_max'] for v in segments)
        checks=dict(finite=bool(np.isfinite(f).all()),objectives=bool(np.allclose(f,solution['f'],rtol=1e-9,atol=2e-8)),permutation=sorted(order)==list(range(1,len(city.points))),tasks=tasks,closed=bool(np.array_equal(p[0],city.points[0]) and np.array_equal(p[-1],city.points[0])),collision=not any(v['collision'] for v in segments),clearance=minimum>=city.config.get('clearance_m',10)-1e-9,airspeed=air<=city.max_air+1e-8,battery=f[1]<=city.battery+1e-9,bounds=bool(np.all(p>=0) and np.all(p<=np.array(city.blocked.shape[::-1])-1)))
        result=dict(passed=all(checks.values()),checks={k:bool(v) for k,v in checks.items()},objective_max_error=float(np.max(np.abs(f-solution['f']))),flight_time_s=float(f[0]/city.speed),turns=int(np.sum(angles>1e-7)),min_clearance_m=float(minimum),remaining_battery_Wh=float(city.battery-f[1]),max_continuous_airspeed_m_s=float(air))
        if telemetry:
            t=0.; e=0.; frames=[dict(t_s=0.,x_m=float(p[0,0]*city.cell),y_m=float(p[0,1]*city.cell),remaining_battery_Wh=city.battery)]; detail=[]
            for i,seg in enumerate(segments):
                turn=city.turn*angles[i-1]/3600 if i else 0.; fseg=seg['f'].copy(); fseg[1]+=turn; t+=fseg[0]/city.speed; e+=fseg[1]
                detail.append(dict(start_grid=p[i].tolist(),end_grid=p[i+1].tolist(),distance_m=float(fseg[0]),energy_Wh=float(fseg[1]),risk_integral_m=float(fseg[2]),duration_s=float(fseg[0]/city.speed),turn_energy_Wh=float(turn),local_wind_m_s=seg['wind'].tolist(),min_clearance_m=float(seg['clearance']),remaining_battery_Wh=float(city.battery-e)))
                frames.append(dict(t_s=float(t),x_m=float(p[i+1,0]*city.cell),y_m=float(p[i+1,1]*city.cell),remaining_battery_Wh=float(city.battery-e)))
            result.update(segments=detail,keyframes=frames)
        return result

def solution_id(mid,s): return digest(dict(map_id=mid,order=s['order'],path=s['path'],f=s['f']))[:24]

def nondominated_union(solutions):
    unique={tuple(np.round(s['f'],8)):s for s in solutions}; out=[]; F=np.empty((0,3))
    for s in unique.values():
        f=np.array(s['f'])
        if len(F) and np.any(np.all(F<=f,axis=1)): continue
        keep=~np.all(f<=F,axis=1) if len(F) else np.array([],bool)
        out=[v for v,k in zip(out,keep) if k]+[s]; F=np.vstack([F[keep],f])
    return out
