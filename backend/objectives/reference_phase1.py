"""Independent full-route objective and hard constraint evaluation."""
import numpy as np
from scipy.ndimage import map_coordinates

def objectives(city, path):
    p=np.asarray(path,float); delta=np.diff(p,axis=0)*city.cell
    length=np.linalg.norm(delta,axis=1)
    if np.any(length<=0): raise ValueError('Repeated adjacent waypoint')
    # Composite midpoint integration, at most half a grid cell per subsegment.
    energy=risk=0.; max_air=0.
    for a,b,d,L in zip(p[:-1],p[1:],delta,length):
        n=max(1,int(np.ceil(L/(city.cell*.5)))); ts=(np.arange(n)+.5)/n
        q=a[None,:]+ts[:,None]*(b-a)
        wind=np.column_stack([map_coordinates(city.wind[:,:,j],[q[:,1],q[:,0]],order=1,mode='nearest') for j in range(2)])
        air=np.linalg.norm(d/L*city.speed-wind,axis=1); max_air=max(max_air,float(air.max()))
        energy+=float(np.mean(city.p0+city.k*air**3)*L/city.speed)
        risk+=float(np.mean(map_coordinates(city.risk,[q[:,1],q[:,0]],order=1,mode='nearest'))*L)
    if len(delta)>1:
        unit=delta/length[:,None]; angles=np.arccos(np.clip(np.sum(unit[:-1]*unit[1:],axis=1),-1,1))
        energy+=city.turn*angles.sum()
    return np.array([length.sum(),energy/3600,risk]),max_air

def validate(city,path,order):
    p=np.asarray(path,float); n=len(city.points)-1
    checks={'permutation':sorted(order)==list(range(1,n+1)), 'closed':len(p)>1 and np.array_equal(p[0],city.points[0]) and np.array_equal(p[-1],city.points[0])}
    checks['safe']=len(p)>1 and all(city.line_safe(a,b) for a,b in zip(p[:-1],p[1:]))
    # Formal executions occur in order; incidental transit through a task is not an execution.
    cursor=0
    for task in order:
        matches=np.where(np.all(np.isclose(p[cursor:],city.points[task]),axis=1))[0]
        if not len(matches): cursor=len(p); break
        cursor+=int(matches[0])
    checks['tasks']=cursor<len(p) and checks['permutation']
    f,air=objectives(city,p)
    checks.update(battery=bool(f[1]<=city.battery),airspeed=bool(air<=city.max_air))
    return f,checks

def smooth(city,path):
    out=[path[0]]; i=0
    while i<len(path)-1:
        j=len(path)-1
        while j>i+1 and not city.line_safe(path[i],path[j]): j-=1
        out.append(path[j]); i=j
    return np.asarray(out)
