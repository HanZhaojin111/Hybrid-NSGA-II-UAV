import itertools
import numpy as np
import pytest
from backend.environment.city import City,generate
from backend.objectives.evaluator import objectives,validate,smooth
from backend.algorithms.astar import search,build_library
from backend.algorithms.nsga2 import crossover,repair,Evaluator,optimize
from backend.optimization.pareto import fronts,crowding,archive
from backend.optimization.metrics import hypervolume
from backend.optimization.exact import exhaustive

@pytest.fixture
def empty():
    z=np.zeros((10,10),bool)
    return City(z,np.ones((10,10)),np.zeros((10,10,2)),np.array([[1,1],[7,1],[7,7]]),z.copy(),{})

def test_distance_risk(empty):
    f,air=objectives(empty,[[1,1],[4,5]])
    assert f[0]==50 and f[2]==50
    assert f[1]==pytest.approx((120+.08*8**3)*50/8/3600)

def test_wind_direction(empty):
    empty.wind[:,:,0]=3
    a=objectives(empty,[[1,1],[7,1]])[0][1]; b=objectives(empty,[[7,1],[1,1]])[0][1]
    assert a<b

def test_turn_at_joint(empty):
    whole=objectives(empty,[[1,1],[7,1],[7,7]])[0][1]
    split=sum(objectives(empty,p)[0][1] for p in [[[1,1],[7,1]],[[7,1],[7,7]]])
    assert whole-split==pytest.approx(empty.turn*np.pi/2/3600)

@pytest.mark.parametrize('name',['Simple','Urban','Dense','Complex Wind'])
def test_environment(name):
    a=generate(name); b=generate(name)
    assert np.array_equal(a.points,b.points)
    for p in a.points: assert not a.blocked[p[1],p[0]]
    for p in a.points[1:]: assert len(search(a,a.points[0],p)[0])>1
    for p in a.points:
        yy,xx=np.where(a.raw); distance=np.hypot(np.maximum(np.abs(xx-p[0])-.5,0),np.maximum(np.abs(yy-p[1])-.5,0))*a.cell
        assert distance.min()>=a.config['clearance_m']

def test_corner_and_continuous_collision(empty):
    empty.blocked[1,2]=True
    assert not empty.line_safe([1,1],[2,2])
    assert not empty.line_safe([1,1],[7,1])
    p,_=search(empty,[1,1],[2,2]); assert len(p)>2

def test_astar_dijkstra(empty):
    empty.blocked[2:7,4]=True
    for weight in [(1,0,0),(.1,.2,.7)]:
        p,a=search(empty,[1,1],[8,8],weight); q,b=search(empty,[1,1],[8,8],weight,True)
        assert a['cost']==pytest.approx(b['cost']); assert all(empty.line_safe(x,y) for x,y in zip(p[:-1],p[1:]))

def test_infeasible(empty):
    empty.blocked[:,4]=True
    with pytest.raises(ValueError): search(empty,[1,1],[7,7])

def test_battery_and_speed(empty):
    empty.battery=.001
    path=[[1,1],[7,1],[7,7],[1,1]]
    f,c=validate(empty,path,[1,2]); assert not c['battery'] and c['tasks']
    empty.max_air=2; assert not validate(empty,path,[1,2])[1]['airspeed']
    with pytest.raises(ValueError): search(empty,[1,1],[7,1])

def test_permutation_and_missing(empty):
    assert not validate(empty,[[1,1],[7,1],[1,1]],[1,1])[1]['permutation']
    assert not validate(empty,[[1,1],[7,1],[1,1]],[1,2])[1]['tasks']

def test_fronts_crowding():
    F=np.array([[1,3,2],[2,2,2],[3,1,2],[4,4,4]])
    assert set(fronts(F)[0])=={0,1,2}; assert np.isinf(crowding(F[:3])[[0,2]]).all()
    assert fronts([[0,0],[10,10]],[1,0])[0]==[1]

def test_genetics():
    rng=np.random.default_rng(0)
    for _ in range(100):
        a=rng.permutation(10).tolist(); b=rng.permutation(10).tolist(); assert sorted(crossover(a,b,rng))==list(range(10))

def test_smoothing(empty):
    empty.blocked[2:7,4]=True
    p,_=search(empty,[1,1],[8,8]); q=smooth(empty,p)
    assert all(empty.line_safe(a,b) for a,b in zip(q[:-1],q[1:]))
    assert np.linalg.norm(np.diff(q,axis=0),axis=1).sum()<=np.linalg.norm(np.diff(p,axis=0),axis=1).sum()+1e-8

def test_optimizer_budget_reproducible(empty):
    lib,_=build_library(empty)
    kwargs=dict(seed=9,budget=35,population=8,heuristic=True,local=True,smoothing=True)
    a=optimize(empty,lib,**kwargs); b=optimize(empty,lib,**kwargs)
    assert a['evaluations']==35 and a['solutions']==b['solutions']
    assert all(all(s['checks'].values()) for s in a['solutions'])
    for s in a['solutions']: assert s['choices']==repair(s['order'],s['choices'],lib)

def test_exact_and_hv(empty):
    lib,_=build_library(empty); result=exhaustive(empty,lib)
    assert result['evaluations']>=2 and result['solutions']
    assert hypervolume([[0,0,0]],[1,1,1])==1
    assert hypervolume([[.5,0,0],[0,.5,0]],[1,1,1])==pytest.approx(.75)

def test_weighted_runs_budget(empty):
    lib,_=build_library(empty)
    result=optimize(empty,lib,seed=1,budget=49,population=4,weighted=True)
    assert result['evaluations']==49
    assert len(result['weight_runs'])==7
    assert sum(r['evaluations'] for r in result['weight_runs'])==49
    assert all(s['violation']==0 for s in result['solutions'])

def test_finite_reference_domination(empty):
    lib,_=build_library(empty)
    exact=exhaustive(empty,lib)
    approx=optimize(empty,lib,budget=20,population=4)
    for s in approx['solutions']:
        assert any(np.all(np.array(t['f'])<=np.array(s['f'])+1e-8) for t in exact['solutions'])
