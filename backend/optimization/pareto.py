"""Constraint domination, nondominated sorting and crowding, independently reusable."""
import numpy as np

def fronts(F, violations=None):
    F=np.asarray(F); n=len(F)
    if n==0: return []
    v=np.zeros(n) if violations is None else np.asarray(violations)
    dominates=(np.all(F[:,None]<=F[None,:],axis=2)&np.any(F[:,None]<F[None,:],axis=2))
    dominates=np.where(v[:,None]!=v[None,:],v[:,None]<v[None,:],dominates)
    count=dominates.sum(axis=0); current=list(np.where(count==0)[0]); result=[]
    while current:
        result.append(current); nxt=[]
        for i in current:
            for j in np.where(dominates[i])[0]:
                count[j]-=1
                if count[j]==0: nxt.append(int(j))
        current=nxt
    return result

def crowding(F):
    F=np.asarray(F); n=len(F); d=np.zeros(n)
    if n<=2: return np.full(n,np.inf)
    for j in range(F.shape[1]):
        idx=np.argsort(F[:,j]); span=np.ptp(F[:,j])
        if span<=1e-12: continue
        d[idx[[0,-1]]]=np.inf; d[idx[1:-1]]+=(F[idx[2:],j]-F[idx[:-2],j])/span
    return d

def survivors(items,n):
    F=np.array([x['f'] for x in items]); v=[x['violation'] for x in items]; selected=[]
    for front in fronts(F,v):
        distance=crowding(F[front]); idx=sorted(range(len(front)),key=lambda j:-distance[j])
        selected.extend(front[j] for j in idx[:n-len(selected)])
        if len(selected)==n: break
    return [items[i] for i in selected]

def archive(items):
    good=[i for i in items if i['violation']==0]
    if not good: return []
    unique={tuple(np.round(i['f'],8)):i for i in good}; good=list(unique.values())
    return [good[i] for i in fronts([i['f'] for i in good])[0]]
