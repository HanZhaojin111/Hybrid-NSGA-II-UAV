import numpy as np
import pytest
from scripts.phase3_support import IndependentRouteAudit
from backend.environment.city import generate,City
from backend.objectives.evaluator import airspeed_bound,objectives
from backend.api.contracts import validate_contract
from scripts.statistics_phase3 import rank_test,holm,bootstrap_contrast

def test_exact_continuous_air_extrema():
    z=np.zeros((6,6),bool); y,x=np.mgrid[:6,:6]
    c=City(z,np.ones((6,6)),np.stack([.1*x*y,.2*x-.1*y],axis=-1),np.array([[1,1],[4,4]]),z.copy(),{})
    audit=IndependentRouteAudit(c); exact=audit.exact_air([1,1],[4,4]); ts=np.linspace(0,1,10001); q=np.array([1,1])+ts[:,None]*[3,3]
    from backend.objectives.independent import interpolate
    v=np.array([1,1])/np.sqrt(2)*8; dense=max(np.linalg.norm(v-interpolate(c.wind,p)) for p in q)
    assert abs(exact-dense)<1e-6 and exact<=airspeed_bound(c,[[1,1],[4,4]])+1e-8

def test_holm_and_hierarchical_units():
    rows=holm([{'p_raw':.01},{'p_raw':.04},{'p_raw':.03}])
    assert [r['p_holm'] for r in rows]==pytest.approx([.03,.06,.06])
    assert rank_test([0,0,0])['p_raw']==1
    assert rank_test([1,1,1])['rank_biserial']==1
    maps=[dict(environment='Simple',arrays=[[2]*10,[1]*10]) for _ in range(4)]
    assert bootstrap_contrast(maps,[1,-1],repeats=100)==[1.,1.]

def test_schema_request_finite_and_units():
    request=dict(environment_id='map',algorithm='M5',random_seed=1000,evaluation_budget=4000,population_size=64,objective_preferences=[1,1,1],algorithm_options={})
    assert validate_contract('PlanningRequest',request)
    request['objective_preferences']=[0,0,0]
    with pytest.raises(ValueError): validate_contract('PlanningRequest',request)
    request['objective_preferences']=[1,float('nan'),0]
    with pytest.raises(ValueError): validate_contract('PlanningRequest',request)

def test_generator_blocks_not_map_pseudoreplication():
    from scripts.statistics_phase3 import block_evidence,bootstrap_blocks
    differences=[1.]*4+[-1.]*4; blocks=[201]*4+[202]*4
    evidence=block_evidence(differences,blocks)
    assert evidence['blocks']==2 and evidence['wins']==1 and evidence['losses']==1 and evidence['sign_test_p']==1
    cases=[dict(environment=str(i%4),block=b,arrays=[[v]*10,[0.]*10]) for i,(v,b) in enumerate(zip(differences,blocks))]
    assert bootstrap_blocks(cases,[1,-1],repeats=1000)==[-1.,1.]

def test_infeasible_api_is_not_success():
    value=dict(job_id='failed-plan',status='infeasible',execution_time=1.,feasible=False,task_completion_rate=0.,pareto_solutions=[],recommended_solutions={},convergence_history=[],error_message='BATTERY_INSUFFICIENT_CERTIFIED')
    assert validate_contract('PlanningResult',value)
    value['recommended_solutions']={'distance':'missing'}
    with pytest.raises(ValueError): validate_contract('PlanningResult',value)

def test_baseline_mission_decode_uses_own_search(monkeypatch):
    from backend.algorithms.astar import search
    from backend.algorithms.nsga2 import Evaluator
    from scripts.export_phase3 import mission_legs
    import scripts.export_phase3 as exporter
    c=generate('Simple',seed=41); order=list(range(1,len(c.points))); nodes=[0]+order+[0]; local={}
    for a,b in zip(nodes[:-1],nodes[1:]): local[a,b]=[search(c,c.points[a],c.points[b],dijkstra=True)[0]]
    sol=Evaluator(c,local,1).evaluate(order,[0]*(len(order)+1)); sol['audit']=IndependentRouteAudit(c).evaluate(sol,True)
    # A deterministic baseline is independent of the shared multi-cost library.
    monkeypatch.setattr(exporter,'load_map',lambda mid:(c,{},{}))
    result=mission_legs('unit-map',sol,'M1')
    assert len(result['mission_legs'])==len(order)+1
    assert [e['task_id'] for e in result['mission_events'] if e['kind']=='execute_task']==order

def test_abnormal_inputs_native_json_booleans(tmp_path,monkeypatch):
    import scripts.robust_errors_phase3 as module
    from backend.optimization.artifacts import read_json
    monkeypatch.setattr(module,'OUT',tmp_path); module.main()
    rows=read_json(tmp_path/'robustness/abnormal_inputs.json')
    assert len(rows)==9 and all(type(r['passed']) is bool and r['passed'] for r in rows)
