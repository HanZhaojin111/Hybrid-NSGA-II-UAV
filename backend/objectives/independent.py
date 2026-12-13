"""Independent scalar interpolation/objectives and vector geometric audit.

No calls to optimizer/evaluator objectives or City.line_safe.
"""
import math
import numpy as np

def interpolate(field,q):
    x,y=q; x=np.clip(x,0,field.shape[1]-1); y=np.clip(y,0,field.shape[0]-1)
    i,j=int(x),int(y); ii=min(i+1,field.shape[1]-1); jj=min(j+1,field.shape[0]-1); u=x-i; v=y-j
    return (1-u)*(1-v)*field[j,i]+u*(1-v)*field[j,ii]+(1-u)*v*field[jj,i]+u*v*field[jj,ii]

def independent_objectives(city,path,step_m=5.):
    p=np.asarray(path,float); D=E=R=0.; previous=None; air_max=0.
    for a,b in zip(p[:-1],p[1:]):
        d=(b-a)*city.cell; L=math.hypot(*d); direction=d/L; D+=L
        if previous is not None: E+=city.turn*math.acos(float(np.clip(np.dot(previous,direction),-1,1)))
        previous=direction; count=max(1,math.ceil(L/step_m))
        for t in (np.arange(count)+.5)/count:
            q=a+t*(b-a); wind=interpolate(city.wind,q); air=math.hypot(*(direction*city.speed-wind)); air_max=max(air_max,air)
            E+=(city.p0+city.k*air**3)*L/count/city.speed; R+=float(interpolate(city.risk,q))*L/count
    return np.array([D,E/3600,R]),air_max

def rectangle_clearance(path,mask):
    """Exact segment-to-closed-square distance via edge crossings and projections."""
    yy,xx=np.where(mask)
    if not len(xx): return float('inf')
    centers=np.c_[xx,yy]; corners=centers[:,None,:]+np.array([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]])[None,:,:]
    best=np.inf
    for a,b in zip(np.asarray(path)[:-1],np.asarray(path)[1:]):
        d=b-a; L2=float(d@d)
        t=np.clip(np.sum((corners-a)*d,axis=2)/L2,0,1)
        best=min(best,float(np.linalg.norm(corners-(a+t[:,:,None]*d),axis=2).min()))
        for p in [a,b]: best=min(best,float(np.linalg.norm(np.maximum(np.abs(centers-p)-.5,0),axis=1).min()))
        # Orientation test against four square edges.
        c=corners; e=np.roll(c,-1,axis=1); side=e-c
        cross=lambda u,v:u[...,0]*v[...,1]-u[...,1]*v[...,0]
        o1=cross(d,c-a); o2=cross(d,e-a); o3=cross(side,a-c); o4=cross(side,b-c)
        overlap=np.all(np.maximum(np.minimum(a,b),np.minimum(c,e))<=np.minimum(np.maximum(a,b),np.maximum(c,e))+1e-12,axis=2)
        if np.any((o1*o2<=1e-12)&(o3*o4<=1e-12)&overlap): return 0.
    return best

def audit_solution(city,s):
    p=np.asarray(s['path'],float); f,air=independent_objectives(city,p,city.integration_step)
    order=s['order']; cursor=0; tasks=True
    for k in order:
        where=np.flatnonzero(np.all(np.isclose(p[cursor:],city.points[k]),axis=1))
        if not len(where): tasks=False; break
        cursor+=int(where[0])
    # Independent global wind interval proves continuous airspeed feasibility for
    # these bounded benchmark fields, without trusting optimizer flags.
    directions=np.diff(p,axis=0); directions=directions/np.linalg.norm(directions,axis=1)[:,None]
    wind=city.wind.reshape(-1,2); vlo=wind.min(axis=0); vhi=wind.max(axis=0)
    continuous_bound=float(np.linalg.norm(np.maximum(np.abs(directions*city.speed-vlo),np.abs(directions*city.speed-vhi)),axis=1).max())
    clear=rectangle_clearance(p,city.raw)*city.cell
    blocked_clearance=rectangle_clearance(p,city.blocked)
    checks=dict(finite=bool(np.isfinite(p).all() and np.isfinite(f).all()),objectives=bool(np.allclose(f,s['f'],rtol=1e-9,atol=2e-8)),permutation=sorted(order)==list(range(1,len(city.points))),tasks=tasks,closed=bool(np.array_equal(p[0],city.points[0]) and np.array_equal(p[-1],city.points[0])),collision=blocked_clearance>1e-10,clearance=clear>=city.config.get('clearance_m',0)-1e-9,battery=f[1]<=city.battery+1e-9,airspeed=continuous_bound<=city.max_air+1e-9,bounds=bool(np.all(p>=0) and np.all(p<=np.array(city.blocked.shape[::-1])-1)))
    return {'passed':bool(all(checks.values())),'checks':{k:bool(v) for k,v in checks.items()},'minimum_raw_clearance_m':float(clear),'objective_max_error':float(np.max(np.abs(f-s['f'])))}
