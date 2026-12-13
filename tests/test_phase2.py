"""Phase 2 regression and independent-reference verification."""
import numpy as np
import pytest
from pymoo.indicators.hv import HV
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting
from backend.environment.city import City,generate
from backend.algorithms.astar import search,build_library
from backend.algorithms.nsga2 import Evaluator,optimize,crossover,mutate
from backend.objectives.evaluator import objectives,validate,airspeed_bound,smooth
from backend.objectives.reference_phase1 import objectives as old_objectives
from backend.objectives.independent import independent_objectives,rectangle_clearance,audit_solution
from backend.optimization.pareto import fronts,crowding,survivors,archive
from backend.optimization.metrics import hypervolume,indicators

@pytest.fixture
def city():
    z=np.zeros((12,12),bool)
    return City(z,np.ones(z.shape),np.zeros((*z.shape,2)),np.array([[1,1],[9,1],[9,9]]),z.copy(),{})

@pytest.mark.parametrize('wind',[(0,0),(3,0),(-3,0),(0,3)])
@pytest.mark.parametrize('length',[20,50,90])
def test_analytic_energy(city,wind,length):
    city.wind[:]=wind; f,_=objectives(city,[[1,1],[1+length/10,1]])
    expect=(120+.08*np.linalg.norm(np.array([8,0])-wind)**3)*length/8/3600
    assert f[1]==pytest.approx(expect,abs=1e-12)

@pytest.mark.parametrize('angle',[0,np.pi/4,np.pi/2,np.pi])
def test_turn_radians(city,angle):
    p=np.array([[2,2],[5,2],[5+2*np.cos(angle),2+2*np.sin(angle)]])
    f,_=objectives(city,p); base=(120+.08*8**3)*50/8/3600
    assert f[1]==pytest.approx(base+4*angle/3600,abs=1e-10)

def test_vectorized_and_independent(city):
    y,x=np.mgrid[:12,:12]; city.wind[:,:,0]=x*.3; city.risk[:]=.2*x+.1*y
    path=[[1,1],[8,2],[9,9],[1,1]]
    a=objectives(city,path)[0]; b=old_objectives(city,path)[0]; c=independent_objectives(city,path)[0]
    assert np.allclose(a,b,atol=1e-9) and np.allclose(a,c,atol=1e-9)

@pytest.mark.parametrize('step',[10,5,2.5,1])
def test_linear_risk_sampling(city,step):
    y,x=np.mgrid[:12,:12]; city.risk[:]=x+y
    p=np.array([[1,1],[9,9]]); f,_=objectives(city,p,step)
    assert f[2]==pytest.approx(np.linalg.norm(p[1]-p[0])*10*10)
    f2,_=objectives(city,np.linspace(p[0],p[1],13),step); assert np.allclose(f,f2,atol=1e-8)

def test_continuous_speed_conservative(city):
    city.wind[1,1]=[-10,0]
    p=[[1,1],[9,1]]; f,bound=objectives(city,p)
    assert bound>=18
    city.max_air=17; city.battery=.001
    checks=validate(city,[[1,1],[9,1],[9,9],[1,1]],[1,2])[1]
    assert not checks['airspeed'] and not checks['battery']

def test_graph_cache_invalidation(city):
    search(city,[1,1],[9,1]); city.max_air=.01
    with pytest.raises(ValueError): search(city,[1,1],[9,1])

def test_cache_equivalence_and_immutability(city):
    lib,_=build_library(city); ev=Evaluator(city,lib,3); s=ev.evaluate([1,2],[0,0,0]); again=ev.evaluate([1,2],[0,0,0]); f,c=validate(city,s['path'],s['order'])
    assert np.allclose(f,s['f']) and all(c.values()) and s['f']==again['f']
    assert ev.counters()['route_cache_hits']==1 and ev.count==2
    city.risk[0,0]+=.01
    with pytest.raises(ValueError): ev.evaluate([1,2],[0,0,0])

def test_library_snapshot(city):
    lib,_=build_library(city); ev=Evaluator(city,lib,1)
    lib[0,1][0][:]=0
    s=ev.evaluate([1,2],[0,0,0]); assert all(s['checks'].values())

def test_leg_join_and_smoothing(city):
    city.blocked[4:8,5]=True; lib,_=build_library(city); ev=Evaluator(city,lib,4)
    for order in [[1,2],[2,1]]:
        for sm in [False,True]:
            s=ev.evaluate(order,[0,0,0],sm); f,c=validate(city,s['path'],order)
            assert all(c.values()) and np.allclose(f,s['f'],atol=1e-9)
            assert audit_solution(city,s)['passed']

def test_independent_geometry(city):
    city.blocked[2,2]=True
    assert rectangle_clearance([[1,1],[3,3]],city.blocked)==0
    assert rectangle_clearance([[1,2],[3,2]],city.blocked)==0
    assert rectangle_clearance([[1,1],[1,3]],city.blocked)==pytest.approx(.5)
    assert not city.line_safe([1,1],[2,2])

@pytest.mark.parametrize('dim',[2,3])
def test_hv_crosscheck(dim):
    rng=np.random.default_rng(98); F=rng.random((30,dim)); ref=np.ones(dim)*1.1
    assert hypervolume(F,ref)==pytest.approx(HV(ref_point=ref)(F),abs=1e-12)
    assert hypervolume([[0]*dim],[1]*dim)==1
    assert hypervolume([[.5,0],[0,.5]],[1,1])==pytest.approx(.75)
    assert hypervolume([[.5,0,0],[0,.5,0]],[1,1,1])==pytest.approx(.75)
    with pytest.raises(ValueError): hypervolume([[np.nan]*dim],ref)

def test_sort_no_tolerance_cycle():
    e=1e-10; F=np.array([[0,0,0],[-2*e,e,e],[-e,-e,2*e]])
    assert sum(map(len,fronts(F)))==3

def test_sort_and_constraint_elitism():
    F=np.random.default_rng(4).random((100,3))
    assert [set(x) for x in fronts(F)]==[set(x) for x in NonDominatedSorting().do(F)]
    items=[dict(f=[i]*3,violation=0) for i in range(5)]+[dict(f=[-1]*3,violation=1)]
    assert [x['f'][0] for x in survivors(items,3)]==[0,1,2]
    assert len(archive(items))==1

def test_budget_all_flags(city):
    import itertools
    lib,_=build_library(city)
    for h,l,s in itertools.product([False,True],repeat=3):
        r=optimize(city,lib,budget=17,population=32,heuristic=h,local=l,smoothing=s)
        assert r['evaluations']==17 and r['counters']['logical_evaluations']==17
        assert r['counters']['route_computations']+r['counters']['route_cache_hits']==17

def test_genetic_mutation_legal():
    rng=np.random.default_rng(7)
    for n in [1,3,10,50]:
        order=list(range(n))
        for _ in range(30): assert sorted(mutate(crossover(order,rng.permutation(n).tolist(),rng),rng))==order

def test_no_feasible_battery(city):
    lib,_=build_library(city); city.battery=1e-6
    r=optimize(city,lib,budget=30,population=4)
    assert not r['solutions'] and r['feasibility_rate']==0

def process_probe(seed):
    """Spawn-safe independent optimizer task for RNG regression."""
    city=generate('Simple',seed=123,tasks=3,size=20); lib,_=build_library(city)
    r=optimize(city,lib,seed=seed,budget=40,population=8)
    return [s['f'] for s in r['solutions']]

def test_process_rng_isolation():
    from concurrent.futures import ProcessPoolExecutor
    expected=[process_probe(21),process_probe(22),process_probe(21)]
    with ProcessPoolExecutor(max_workers=2) as pool: observed=list(pool.map(process_probe,[21,22,21]))
    assert observed==expected and observed[0]==observed[2]

def test_seeded_weighted_baseline(city):
    lib,_=build_library(city)
    a=optimize(city,lib,seed=44,budget=140,population=16,weighted=True,weighted_seeded=True)
    b=optimize(city,lib,seed=44,budget=140,population=16,weighted=True,weighted_seeded=True)
    assert a['evaluations']==140 and a['baseline_revision']=='nn-seeded-v2'
    assert a['solutions']==b['solutions']
    assert all(all(s['checks'].values()) for s in a['solutions'])

def test_igd_analytic_and_infeasible_filter():
    ref=np.array([[0.,0.,0.],[1.,0.,0.]])
    result=indicators([dict(f=[0.,0.,0.],violation=0)],ref,np.zeros(3),np.ones(3))
    assert result['igd']==pytest.approx(.5)
    infeasible=indicators([dict(f=[0.,0.,0.],violation=1)],ref,np.zeros(3),np.ones(3))
    assert infeasible==dict(hv=0.,igd=None)

def test_reference_isolation_by_task_count(tmp_path,monkeypatch):
    import scripts.run_phase2 as runner
    (tmp_path/'raw_data').mkdir(); monkeypatch.setattr(runner,'OUT',tmp_path)
    runs=[dict(job=dict(environment='Urban',map_seed=97,tasks=n),solutions=[dict(f=[float(n)]*3,violation=0)],history=[]) for n in [5,50]]
    results=runner.score_group(runs,'reference_regression')
    assert all(r['igd']==0 for r in results)
    assert len(__import__('json').loads((tmp_path/'raw_data/reference_regression_reference.json').read_text()))==2

def test_variable_wind_resampling(city):
    y,x=np.mgrid[:12,:12]; city.wind[:]=np.stack([.2*x,.15*y],axis=-1)
    p=np.array([[1.,1.],[9.,9.]])
    f,_=objectives(city,p,step_m=5); ref,_=objectives(city,p,step_m=.1)
    dense,_=objectives(city,np.linspace(p[0],p[-1],101),step_m=5)
    assert abs(f[1]-ref[1])/ref[1]<2e-4
    assert abs(f[1]-dense[1])/ref[1]<2e-4
