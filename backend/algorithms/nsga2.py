"""Shared two-layer GA/NSGA-II with content-addressed caches and logical budgets."""
import time
import numpy as np
from backend.environment.identity import model_key
from backend.objectives.evaluator import objectives,validate,smooth
from backend.optimization.pareto import fronts,crowding,survivors,archive

VERSION='2.0.0'
WEIGHT_SET=[[1,0,0],[0,1,0],[0,0,1],[1/3]*3,[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]]

def nearest(city,lib,objective=0):
    left=set(range(1,len(city.points))); order=[]; a=0
    while left:
        b=min(left,key=lambda b:min(objectives(city,p)[0][objective] for p in lib[a,b]))
        order.append(b); left.remove(b); a=b
    return order

def repair(order,choices,lib):
    if len(choices)!=len(order)+1: raise ValueError('Invalid candidate gene length')
    nodes=[0]+list(order)+[0]
    return [int(c)%len(lib[a,b]) for c,a,b in zip(choices,nodes[:-1],nodes[1:])]

def crossover(a,b,rng):
    n=len(a); lo,hi=sorted(rng.choice(n+1,2,replace=False)); out=[None]*n; out[lo:hi]=a[lo:hi]
    it=iter([v for v in b if v not in out]); return [next(it) if v is None else v for v in out]

def mutate(order,rng):
    out=list(order)
    if len(out)>1:
        i,j=sorted(rng.choice(len(out),2,replace=False)); out[i:j+1]=out[i:j+1][::-1]
    return out

class Evaluator:
    """Caches are local to one immutable model/library snapshot.

    Every request consumes budget, including full-route cache hits. Leg totals
    include internal turns, and route composition adds EVERY boundary turn.
    """
    def __init__(self,city,lib,budget):
        self.city=city; self.lib={k:[np.array(p,copy=True) for p in v] for k,v in lib.items()}
        self.budget=budget; self.count=0; self.all=[]; self.identity=model_key(city)
        self.legs={}; self.routes={}; self.actual=0; self.hits=0; self.leg_hits=0; self.leg_computations=0
        self.pareto=[]; self.history=[]
    def leg(self,a,b,index,smoothing=False):
        key=(a,b,index,smoothing)
        if key in self.legs: self.leg_hits+=1; return self.legs[key]
        p=self.lib[a,b][index]; p=smooth(self.city,p) if smoothing else p
        f,air=objectives(self.city,p); delta=np.diff(p,axis=0); norms=np.linalg.norm(delta,axis=1)
        safe=all(self.city.line_safe(x,y) for x,y in zip(p[:-1],p[1:]))
        endpoints=np.array_equal(p[0],self.city.points[a]) and np.array_equal(p[-1],self.city.points[b])
        value=(p,f,air,safe and endpoints,delta[0]/norms[0],delta[-1]/norms[-1]); self.legs[key]=value; self.leg_computations+=1
        return value
    def evaluate(self,order,choices,smoothing=False):
        if self.count>=self.budget: raise RuntimeError('Evaluation budget exhausted')
        if model_key(self.city)!=self.identity: raise ValueError('Model mutated during optimization; create a new evaluator')
        if sorted(order)!=list(range(1,len(self.city.points))): raise ValueError('Invalid task permutation')
        self.count+=1; choices=repair(order,choices,self.lib); key=(tuple(order),tuple(choices),smoothing)
        if key in self.routes:
            self.hits+=1; result=dict(self.routes[key])
        else:
            self.actual+=1; nodes=[0]+list(order)+[0]
            legs=[self.leg(a,b,choices[k],smoothing) for k,(a,b) in enumerate(zip(nodes[:-1],nodes[1:]))]
            f=np.sum([leg[1] for leg in legs],axis=0)
            f[1]+=self.city.turn*sum(np.arccos(np.clip(a[5]@b[4],-1,1)) for a,b in zip(legs[:-1],legs[1:]))/3600
            checks=dict(permutation=True,closed=True,safe=all(leg[3] for leg in legs),tasks=all(leg[3] for leg in legs),battery=bool(f[1]<=self.city.battery+1e-12),airspeed=bool(max(leg[2] for leg in legs)<=self.city.max_air+1e-12))
            violation=sum(not v for k,v in checks.items() if k!='battery')+max(0.,f[1]/self.city.battery-1)
            path=np.concatenate([legs[0][0]]+[leg[0][1:] for leg in legs[1:]])
            result=dict(order=list(map(int,order)),choices=choices,path=path.tolist(),f=f.tolist(),checks=checks,violation=float(violation),smoothed=smoothing)
            self.routes[key]=result
        result=dict(result,evaluation=self.count); self.all.append(result)
        if result['violation']==0:
            f=np.array(result['f'])
            if not self.pareto or not np.any(np.all(np.array([p['f'] for p in self.pareto])<=f,axis=1)):
                self.pareto=[p for p in self.pareto if not np.all(f<=p['f'])]; self.pareto.append(result)
        if self.count%100==0 or self.count==self.budget:
            self.history.append(dict(evaluations=self.count,front=[p['f'] for p in archive(self.pareto)],archive_size=len(archive(self.pareto))))
        return result
    def counters(self):
        return dict(logical_evaluations=self.count,route_computations=self.actual,route_cache_hits=self.hits,leg_computations=self.leg_computations,leg_cache_hits=self.leg_hits)

def optimize(city,lib,seed=0,budget=800,population=40,heuristic=False,local=False,smoothing=False,weighted=False,crossover_probability=.9,mutation_probability=.2,fixed_weight=None,heuristic_ratio=.2,local_frequency=.25,adaptive=False,weighted_seeded=False):
    if budget<1 or population<2: raise ValueError('Positive budget and population >=2 required')
    if weighted and fixed_weight is None:
        if budget<7: raise ValueError('Weighted GA needs at least seven evaluations')
        start=time.perf_counter(); runs=[]
        for i,w in enumerate(WEIGHT_SET):
            allocation=budget//7+(i<budget%7)
            # Reserve multiple generations instead of spending most of a tiny allocation on initialization.
            p=min(population,max(2,allocation//6))
            runs.append(optimize(city,lib,int(np.random.SeedSequence([seed,i]).generate_state(1)[0]),allocation,p,weighted=True,fixed_weight=w,heuristic=weighted_seeded,heuristic_ratio=.2,mutation_probability=mutation_probability,crossover_probability=crossover_probability))
        history=[]; cumulative=0; pool=[]
        for r in runs:
            for h in r['history']: history.append(dict(evaluations=cumulative+h['evaluations'],front=[s['f'] for s in archive(pool+[dict(f=f,violation=0) for f in h['front']])]))
            pool+=r['solutions']; cumulative+=r['evaluations']
        counters={k:sum(r['counters'][k] for r in runs) for k in runs[0]['counters']}
        return dict(version=VERSION,solutions=archive(pool),evaluations=cumulative,seconds=time.perf_counter()-start,feasibility_rate=sum(r['feasibility_rate']*r['evaluations'] for r in runs)/budget,task_completion_rate=sum(r['task_completion_rate']*r['evaluations'] for r in runs)/budget,history=history,weights=WEIGHT_SET,weight_runs=runs,counters=counters,baseline_revision='nn-seeded-v2' if weighted_seeded else 'random-init-v2')
    start=time.perf_counter(); rng=np.random.default_rng(seed); ev=Evaluator(city,lib,budget); n=len(city.points)-1
    def random_choices(order):
        nodes=[0]+list(order)+[0]; return [int(rng.integers(len(lib[a,b]))) for a,b in zip(nodes[:-1],nodes[1:])]
    initial=[]; target=min(population,max(1,budget//(2 if smoothing else 1)))
    seeds=[]
    if heuristic:
        for j in range(3): seeds.append(nearest(city,lib,j))
    for i in range(target):
        if ev.count>=budget: break
        order=seeds[i%3][:] if heuristic and i<int(target*heuristic_ratio) else rng.permutation(np.arange(1,n+1)).tolist()
        if heuristic and 3<=i<int(target*heuristic_ratio): order=mutate(order,rng)
        c=random_choices(order); initial.append(ev.evaluate(order,c))
        if smoothing and ev.count<budget: initial.append(ev.evaluate(order,c,True))
    pop=survivors(initial,min(population,len(initial)))
    # Fixed, shared physical scales, independent of weight and random initialization.
    lo=np.zeros(3); span=np.array([city.cell*max(city.blocked.shape)*(n+1),city.battery,city.cell*max(city.blocked.shape)*(n+1)])
    weight=np.asarray(fixed_weight if fixed_weight is not None else [1/3]*3)
    generation=0
    while ev.count<budget:
        F=np.array([p['f'] for p in pop]); rank=np.zeros(len(pop)); cd=np.zeros(len(pop))
        for r,fr in enumerate(fronts(F,[p['violation'] for p in pop])): rank[fr]=r; cd[fr]=crowding(F[fr])
        def key(i): return (pop[i]['violation'],float((F[i]/span)@weight)) if weighted else (rank[i],-cd[i])
        def tournament():
            a,b=rng.integers(len(pop),size=2); return pop[min([a,b],key=key)]
        children=[]
        for _ in range(len(pop)):
            if ev.count>=budget: break
            a,b=tournament(),tournament(); order=crossover(a['order'],b['order'],rng) if rng.random()<crossover_probability else a['order'][:]
            c=np.where(rng.random(n+1)<.5,a['choices'],b['choices']).tolist()
            probability=min(.8,mutation_probability*(1+generation/20)) if adaptive else mutation_probability
            if rng.random()<probability: order=mutate(order,rng)
            c=repair(order,c,lib)
            if rng.random()<probability:
                j=int(rng.integers(n+1)); nodes=[0]+order+[0]; c[j]=int(rng.integers(len(lib[nodes[j],nodes[j+1]])))
            child=ev.evaluate(order,c); children.append(child)
            if smoothing and ev.count<budget: child=ev.evaluate(order,c,True); children.append(child)
            if local and rng.random()<local_frequency and ev.count<budget:
                trial=ev.evaluate(mutate(order,rng),c,smoothing)
                # Archives contain every proposal; population accepts Pareto nonworsening proposals.
                if trial['violation']<=child['violation'] and np.all(np.array(trial['f'])<=np.array(child['f'])): children.append(trial)
        combined=pop+children
        if weighted:
            combined.sort(key=lambda p:(p['violation'],float((np.array(p['f'])/span)@weight))); pop=combined[:population]
        else: pop=survivors(combined,population)
        generation+=1
    return dict(version=VERSION,solutions=archive(ev.pareto),evaluations=ev.count,seconds=time.perf_counter()-start,feasibility_rate=sum(p['violation']==0 for p in ev.all)/ev.count,task_completion_rate=sum(p['checks']['tasks'] for p in ev.all)/ev.count,history=ev.history,weights=weight.tolist() if weighted else None,normalization=dict(lo=lo.tolist(),span=span.tolist()),counters=ev.counters(),generations=generation)
