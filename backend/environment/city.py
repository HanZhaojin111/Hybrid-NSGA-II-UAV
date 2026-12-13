"""Reproducible 2D city, SI units; occupied cells are closed squares."""
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import distance_transform_edt, label
from matplotlib.path import Path

@dataclass
class City:
    blocked: np.ndarray
    risk: np.ndarray
    wind: np.ndarray
    points: np.ndarray
    raw: np.ndarray
    config: dict
    cell: float = 10.
    speed: float = 8.
    max_air: float = 16.
    battery: float = 160.
    p0: float = 120.
    k: float = .08
    turn: float = 4.
    integration_step: float = 5.

    def line_safe(self, a, b):
        a,b=np.asarray(a,float),np.asarray(b,float)
        h,w=self.blocked.shape
        if np.any(np.minimum(a,b)<0) or np.any(np.maximum(a,b)>[w-1,h-1]): return False
        lo=np.maximum(np.floor(np.minimum(a,b)-.5).astype(int),0)
        hi=np.minimum(np.ceil(np.maximum(a,b)+.5).astype(int),[w-1,h-1])
        yy,xx=np.where(self.blocked[lo[1]:hi[1]+1,lo[0]:hi[0]+1])
        if not len(xx): return True
        centers=np.column_stack([xx+lo[0],yy+lo[1]])
        lower=np.full(len(xx),-np.inf); upper=np.full(len(xx),np.inf)
        for j in range(2):
            delta=b[j]-a[j]
            if abs(delta)<1e-12:
                outside=np.abs(centers[:,j]-a[j])>.5
                lower[outside]=np.inf
            else:
                t1=(centers[:,j]-.5-a[j])/delta; t2=(centers[:,j]+.5-a[j])/delta
                lower=np.maximum(lower,np.minimum(t1,t2)); upper=np.minimum(upper,np.maximum(t1,t2))
        return not np.any(np.maximum(lower,0)<=np.minimum(upper,1)+1e-12)


def generate(name='Simple', seed=41, size=32, tasks=None):
    counts={'Simple':(5,5),'Urban':(10,14),'Dense':(15,25),'Complex Wind':(20,18)}
    n,obs=counts[name]; n=n if tasks is None else tasks
    rng=np.random.default_rng(seed); y,x=np.mgrid[:size,:size]; raw=np.zeros((size,size),bool)
    buildings=[]
    for i in range(obs):
        a,b=rng.integers(3,size-5,2); w,h=rng.integers(2,4,2)
        if i%3:
            raw[b:b+h,a:a+w]=True; buildings.append({'kind':'rectangle','xywh':[int(a),int(b),int(w),int(h)]})
        else:
            vertices=np.array([[a,b],[a+w+1,b+1],[a+w,b+h+1],[a-1,b+h]])
            raw |= Path(vertices).contains_points(np.c_[x.ravel(),y.ravel()],radius=.01).reshape(raw.shape)
            buildings.append({'kind':'polygon','vertices':vertices.tolist()})
    nf=(x-size*.75)**2+(y-size*.75)**2<2.2**2; raw |=nf
    clearance=10.; dist=distance_transform_edt(~raw)*10
    # Center distance minus half diagonal is a conservative lower bound to occupied squares.
    blocked=dist < clearance+10/np.sqrt(2)
    blocked[[0,-1],:]=True; blocked[:,[0,-1]]=True
    labs,_=label(~blocked); ids,c=np.unique(labs[labs>0],return_counts=True)
    if not len(ids): raise ValueError('No free connected component')
    component=ids[np.argmax(c)]; yy,xx=np.where(labs==component)
    chosen=rng.choice(len(xx),n+1,replace=False); points=np.c_[xx[chosen],yy[chosen]]
    weather=np.exp(-((x-size*.35)**2+(y-size*.65)**2)/(size*.18)**2)
    ground=np.exp(-((x-size*.65)**2+(y-size*.3)**2)/(size*.2)**2)
    risk=.4*np.exp(-dist/35)+.3*weather+.3*ground
    strength=3.5 if name=='Complex Wind' else 2.
    wind=np.stack([strength*(1+.4*np.sin(y/6)),strength*.6*np.cos(x/7)],axis=-1)
    config=dict(name=name,seed=seed,size=size,tasks=n,obstacles=buildings,no_fly={'center':[size*.75]*2,'radius':2.2},clearance_m=clearance,cell_m=10.,actual_obstacles=obs,vehicle=dict(speed_m_s=8.,max_air_m_s=16.,battery_Wh=160.,p0_W=120.,k=.08,turn_J_rad=4.))
    return City(blocked,risk,wind,points,raw,config)
