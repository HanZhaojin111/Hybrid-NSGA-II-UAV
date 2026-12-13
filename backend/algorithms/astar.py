"""Admissible distance lower bound; turn energy excluded from local additive proxy."""
import heapq
import time
import numpy as np
from backend.environment.identity import model_key
from backend.objectives.evaluator import airspeed_bound

WEIGHTS=[(1.,0.,0.),(.15,.85,0.),(.15,0.,.85),(.34,.33,.33)]

def graph(city):
    identity=model_key(city)
    if hasattr(city,'_graph') and getattr(city,'_graph_key',None)==identity: return city._graph
    h,w=city.blocked.shape; g={}
    for y,x in zip(*np.where(~city.blocked)):
        a=(int(x),int(y)); edges=[]
        for dx,dy in [(i,j) for i in [-1,0,1] for j in [-1,0,1] if i or j]:
            b=(a[0]+dx,a[1]+dy)
            if not(0<=b[0]<w and 0<=b[1]<h) or city.blocked[b[1],b[0]]: continue
            if dx and dy and (city.blocked[y,b[0]] or city.blocked[b[1],x]): continue
            L=np.hypot(dx,dy)*city.cell; direction=np.array([dx,dy])/np.hypot(dx,dy)
            wind=(city.wind[y,x]+city.wind[b[1],b[0]])/2
            air=airspeed_bound(city,[a,b])
            if air>city.max_air: continue
            energy=(city.p0+city.k*air**3)*L/city.speed/3600
            risk=(city.risk[y,x]+city.risk[b[1],b[0]])*.5*L
            edges.append((b,np.array([L,energy,risk])))
        g[a]=edges
    city._graph=g; city._graph_key=identity; return g

def search(city,start,goal,weights=(1.,0.,0.),dijkstra=False):
    t=time.perf_counter(); start=tuple(start); goal=tuple(goal); g=graph(city)
    if start not in g or goal not in g: raise ValueError("Illegal endpoint")
    if np.any(np.asarray(weights)<0): raise ValueError("Negative edge weights")
    # Fixed physical proxy scales, identical for all methods. Nonnegative costs.
    weights=np.asarray(weights)/np.array([city.cell,.05,city.cell*.3])
    def heuristic(a): return 0. if dijkstra else weights[0]*city.cell*np.linalg.norm(np.subtract(a,goal))
    queue=[(heuristic(start),0.,start)]; costs={start:0.}; parent={}; expanded=0
    while queue:
        _,cost,a=heapq.heappop(queue)
        if cost>costs[a]+1e-10: continue
        expanded+=1
        if a==goal:
            path=[a]
            while a!=start: a=parent[a]; path.append(a)
            return np.array(path[::-1]),dict(cost=cost,expanded=expanded,seconds=time.perf_counter()-t)
        for b,f in g.get(a,[]):
            nc=cost+float(f@weights)
            if nc<costs.get(b,np.inf)-1e-10:
                costs[b]=nc; parent[b]=a; heapq.heappush(queue,(nc+heuristic(b),nc,b))
    raise ValueError('No feasible directed path')

def build_library(city,weights=WEIGHTS):
    t=time.perf_counter(); library={}; stats=[]
    for i,a in enumerate(city.points):
        for j,b in enumerate(city.points):
            if i==j: continue
            candidates=[]; seen=set()
            for weight in weights:
                p,s=search(city,a,b,weight); stats.append(s); key=tuple(map(tuple,p))
                if key not in seen: seen.add(key); candidates.append(p)
            library[i,j]=candidates
    return library,dict(seconds=time.perf_counter()-t,expanded=sum(s['expanded'] for s in stats),searches=len(stats))
