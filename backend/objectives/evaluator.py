"""Vectorized complete-route integration and conservative continuous airspeed bound."""
import numpy as np
from scipy.ndimage import map_coordinates

def airspeed_bound(city,path):
    """Bilinear wind is a convex combination of surrounding grid values.

    Coordinate-wise wind bounds over each segment's grid rectangle imply a
    conservative bound on ||ground-wind|| everywhere on the segment.
    """
    p=np.asarray(path,float); delta=np.diff(p,axis=0); length=np.linalg.norm(delta,axis=1)
    result=0.
    for a,b,d,L in zip(p[:-1],p[1:],delta,length):
        lo=np.maximum(np.floor(np.minimum(a,b)).astype(int),0)
        hi=np.minimum(np.ceil(np.maximum(a,b)).astype(int),np.array(city.wind.shape[:2][::-1])-1)
        w=city.wind[lo[1]:hi[1]+1,lo[0]:hi[0]+1].reshape(-1,2)
        v=d/L*city.speed
        bound=np.linalg.norm(np.maximum(np.abs(v-w.min(0)),np.abs(v-w.max(0))))
        result=max(result,float(bound))
    return result

def objectives(city,path,step_m=None):
    p=np.asarray(path,float)
    if p.ndim!=2 or p.shape[1]!=2 or len(p)<2 or not np.isfinite(p).all(): raise ValueError('Invalid finite path')
    if city.speed<=0: raise ValueError('Ground speed must be positive')
    delta=np.diff(p,axis=0)*city.cell; length=np.linalg.norm(delta,axis=1)
    if np.any(length<=0): raise ValueError('Repeated adjacent waypoint')
    step=city.integration_step if step_m is None else step_m
    if step<=0: raise ValueError('Integration step must be positive')
    counts=np.maximum(1,np.ceil(length/step).astype(int)); ids=np.repeat(np.arange(len(length)),counts)
    offsets=np.repeat(np.cumsum(counts)-counts,counts); ts=(np.arange(counts.sum())-offsets+.5)/counts[ids]
    q=p[:-1][ids]+ts[:,None]*(p[1:]-p[:-1])[ids]; coords=[q[:,1],q[:,0]]
    wind=np.column_stack([map_coordinates(city.wind[:,:,j],coords,order=1,mode='nearest') for j in range(2)])
    unit=delta/length[:,None]; air=np.linalg.norm(unit[ids]*city.speed-wind,axis=1)
    energy=np.sum((city.p0+city.k*air**3)*length[ids]/counts[ids]/city.speed)
    energy+=city.turn*np.arccos(np.clip(np.sum(unit[:-1]*unit[1:],axis=1),-1,1)).sum()
    risk=np.sum(map_coordinates(city.risk,coords,order=1,mode='nearest')*length[ids]/counts[ids])
    return np.array([length.sum(),energy/3600,risk]),airspeed_bound(city,p)

def validate(city,path,order):
    p=np.asarray(path,float); n=len(city.points)-1
    permutation=sorted(order)==list(range(1,n+1))
    checks={'permutation':permutation,'closed':len(p)>1 and np.array_equal(p[0],city.points[0]) and np.array_equal(p[-1],city.points[0])}
    checks['safe']=len(p)>1 and all(city.line_safe(a,b) for a,b in zip(p[:-1],p[1:]))
    cursor=0
    if permutation:
        for task in order:
            matches=np.where(np.all(np.isclose(p[cursor:],city.points[task]),axis=1))[0]
            if not len(matches): cursor=len(p); break
            cursor+=int(matches[0])
    checks['tasks']=bool(permutation and cursor<len(p))
    f,air=objectives(city,p); checks.update(battery=bool(f[1]<=city.battery+1e-12),airspeed=bool(air<=city.max_air+1e-12))
    return f,checks

def smooth(city,path):
    out=[path[0]]; i=0
    while i<len(path)-1:
        j=len(path)-1
        while j>i+1 and not city.line_safe(path[i],path[j]): j-=1
        out.append(path[j]); i=j
    return np.asarray(out)
