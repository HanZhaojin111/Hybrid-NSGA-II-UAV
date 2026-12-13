import copy
import pytest
from backend.optimization.artifacts import ROOT,read_json
from backend.api.mission_archive import portable,validate_portable

def sample():
    from backend.api.web_data import make_custom,city_from_environment
    from backend.api.web_models import CustomEnvironment
    from backend.algorithms.astar import build_library
    from backend.algorithms.nsga2 import optimize
    from backend.api.web_worker import detail
    e=make_custom(CustomEnvironment(width=16,height=16,base=(20,20),targets=[(100,20),(100,100),(20,100)],safety_distance=0,wind_speed=1))
    c=city_from_environment(e);lib,_=build_library(c);raw=optimize(c,lib,budget=16,population=4,seed=42,heuristic=True,smoothing=True)
    d=detail(c,raw['solutions'][0],lib,'M5');sol=d['solution'];a=dict(feasible=True,pareto_solutions=[sol],recommended_solutions={k:sol['solution_id'] for k in ['distance','energy','risk','compromise']},details={sol['solution_id']:d})
    return dict(environment=e,archive=a,job=dict(job_id='nonlocal-record'))

def test_portable_without_original_record():
    b=portable(sample());r=validate_portable(b)
    assert r['archive']['data_source']=='imported_verified_simulation'
    assert r['archive']['pareto_solutions']==b['archive']['pareto_solutions']

@pytest.mark.parametrize('kind',['energy','clock','events','samples'])
def test_archive_semantics(kind):
    b=sample();s=b['archive']['pareto_solutions'][0]
    if kind=='energy':s['energy']+=1
    elif kind=='clock':s['trajectory'][1]['t_s']+=1
    elif kind=='events':b['archive']['details'][s['solution_id']]['mission_events']=[]
    else:
        b['archive']['details'][s['solution_id']]['samples'][0]['energy']=999
        r=validate_portable(portable(b));assert r['archive']['details'][s['solution_id']]['samples'][0]['energy']==0;return
    with pytest.raises(ValueError):validate_portable(portable(b))


def test_archive_javascript_integral_number_roundtrip():
    import json
    b=portable(sample())
    wire=json.loads(json.dumps(b),parse_float=lambda v:int(float(v)) if float(v).is_integer() else float(v))
    assert validate_portable(wire)['archive']['feasible']

def test_generated_large_environment_obeys_web_boundary_model(tmp_path,monkeypatch):
    import backend.api.web_data as data
    from backend.environment.city import generate
    monkeypatch.setattr(data,'WEB',tmp_path)
    e=data.save_generated(generate('Urban',4305,tasks=50))
    assert len(e['targets'])==50
    assert all(not e['safety_occupancy'][int(p[1]/e['grid_resolution'])][int(p[0]/e['grid_resolution'])] for p in [e['base']]+e['targets'])
