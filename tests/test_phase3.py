import json
import numpy as np
import pytest
from backend.optimization.artifacts import digest,write_checked,checked,read_json,write_json
from backend.api.validation import validate_environment
from backend.environment.city import generate
from scripts.run_phase3 import make_manifest

def test_manifest_counts_and_aliases():
    m=make_manifest()
    assert len(m['jobs'])==2417 and m['counts']['by_stage']['formal']==1280
    assert m['counts']['by_stage']['ablation']==960
    formal={r['job_id'] for r in m['records'] if r['stage']=='formal'}
    ab=[r for r in m['records'] if r['stage']=='ablation']
    assert sum(r['job_id'] in formal for r in ab)==240
    assert all(m['jobs'][r['job_id']]['config']['budget']==4000 for r in ab)
    assert {s['map_seed'] for s in m['maps'].values() if s['stage']=='formal'}==set(range(201,211))

def test_frozen_method_options():
    m=make_manifest()
    for j in m['jobs'].values():
        c=j['config']; o=c['options']
        if c['method']=='M3': assert o['weighted_seeded'] and o['crossover_probability']==.7
        if c['method'] in ['M4','M5']: assert o['crossover_probability']==.9 and o['mutation_probability']==.4

def test_atomic_corruption_and_config_hash(tmp_path):
    p=tmp_path/'job.json.gz'; cfg=digest({'seed':1000}); write_checked(p,dict(config_hash=cfg,message='正式实验'))
    assert checked(p,cfg) and read_json(p)['message']=='正式实验'
    assert not checked(p,digest({'seed':1001}))
    p.write_bytes(p.read_bytes()+b'bad'); assert not checked(p,cfg)
    with pytest.raises(ValueError): write_json(tmp_path/'invalid.json',{'hv':float('nan')})

@pytest.mark.parametrize('case,code',[('empty','EMPTY_TASKS'),('duplicate','DUPLICATE_TARGETS'),('base','BASE_UNAVAILABLE'),('target','TARGET_BLOCKED'),('coordinate','INVALID_COORDINATES'),('airspeed','INVALID_PHYSICS')])
def test_explainable_input_errors(case,code):
    c=generate('Simple')
    if case=='empty': c.points=c.points[:1]
    if case=='duplicate': c.points[1]=c.points[0]
    if case=='base': c.blocked[c.points[0,1],c.points[0,0]]=True
    if case=='target': c.blocked[c.points[1,1],c.points[1,0]]=True
    if case=='coordinate': c.points[1]=[-1,0]
    if case=='airspeed': c.max_air=0
    with pytest.raises(ValueError,match=code): validate_environment(c)
