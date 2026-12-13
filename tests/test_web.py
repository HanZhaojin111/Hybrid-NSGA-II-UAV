"""Integration checks against the actual local server, never fake solvers."""
import sys,time,json,urllib.request,urllib.error
from pathlib import Path
import pytest
import psutil
from backend.optimization.artifacts import ROOT,OUT,read_json

BASE='http://127.0.0.1:8000/api'
def request(path,data=None,method=None):
    payload=None if data is None else json.dumps(data,allow_nan=False).encode()
    req=urllib.request.Request(BASE+path,data=payload,method=method or ('POST' if payload is not None else 'GET'),headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=60) as r:return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code,json.loads(e.read())

@pytest.fixture(scope='module',autouse=True)
def running():
    try:code,health=request('/health')
    except OSError:pytest.skip('Start local Web service before Web integration suite')
    assert code==200 and health['research_read_only']

@pytest.fixture(scope='module')
def spec():return dict(width=16,height=16,base=[20,20],targets=[[100,20],[100,100],[20,100]],safety_distance=0,wind_speed=1)
@pytest.fixture(scope='module')
def eid(spec):
    code,e=request('/environments/custom',spec);assert code==200,e;return e['environment_id']
def wait_job(jid):
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        code,j=request('/planning/jobs/'+jid);assert code==200
        if j['status'] not in ['queued','running']:return j
        time.sleep(.2)
    raise AssertionError('Job timeout')

def test_health_and_formal_consistency():
    code,s=request('/project/summary');assert code==200
    a=read_json(OUT/'audit/delivery_check.json');assert s['audit']==a
    c=read_json(OUT/'statistics/comparisons.json')['primary'][0]
    assert s['improvements'][0]['absolute']==c['mean_absolute_improvement']
    assert len(request('/environments')[1])>=40
    assert len(request('/demo/scenarios')[1])==4

@pytest.mark.parametrize('method',['M1','M2','M3','M4','M5'])
def test_five_real_algorithms(method,eid):
    code,j=request('/planning/jobs',dict(environment_id=eid,algorithm=method,evaluation_budget=64,population_size=12,random_seed=883));assert code==202,j
    j=wait_job(j['job_id']);assert j['status']=='completed',j
    code,r=request('/planning/jobs/'+j['job_id']+'/result');assert code==200 and r['feasible']
    assert r['evaluations']==(1 if method in ['M1','M2'] else 64)
    for s in r['pareto_solutions']:
        assert all(s['feasibility_checks'].values())
        d=r['details'][s['solution_id']];last=d['samples'][-1]
        for k in ['distance','energy','risk']:assert last[k]==pytest.approx(s[k],rel=1e-9,abs=2e-8)
        assert [e['task_id'] for e in d['mission_events'] if e['kind']=='execute_task']==s['visit_order']
    Path(ROOT/'results/phase5/tests').mkdir(parents=True,exist_ok=True)
    (ROOT/'results/phase5/tests'/f'online_{method}.json').write_text(json.dumps(dict(job=j,result=r),ensure_ascii=False,allow_nan=False),encoding='utf-8')

@pytest.mark.parametrize('change',[dict(targets=[[20,20]]),dict(targets=[]),dict(targets=[[21,20]]),dict(targets=[[999,20]]),dict(base=[0,0]),dict(obstacles=[dict(x=80,y=0,width=40,height=130)]),dict(wind_speed=21),dict(width=1000),dict(unexpected=True)])
def test_illegal_environment(spec,change):
    code,d=request('/environments/validate',dict(spec,**change));assert code in [400,422],d
    assert 'error'in d

@pytest.mark.parametrize('change',[dict(algorithm='M6'),dict(evaluation_budget=5000),dict(population_size=0),dict(random_seed=-1),dict(objective_preferences=[0,0,0]),dict(environment_id='../phase3'),dict(environment_id='missing')])
def test_invalid_planning(eid,change):
    code,j=request('/planning/jobs',dict(dict(environment_id=eid),**change));assert code in [400,404,422],j

def test_cache_isolation_and_reuse(spec,eid):
    c=dict(environment_id=eid,algorithm='M5',evaluation_budget=64,population_size=12,random_seed=992)
    a=request('/planning/jobs',c)[1];assert wait_job(a['job_id'])['status']=='completed'
    b=request('/planning/jobs',c)[1];assert b['status']=='completed' and b['cache_source_job_id']==a['job_id']
    env=request('/environments/custom',dict(spec,wind_speed=3))[1];assert env['environment_id']!=eid
    d=request('/planning/jobs',dict(c,environment_id=env['environment_id']))[1]
    assert d['cache_key']!=b['cache_key'];assert wait_job(d['job_id'])['status']=='completed'

def test_cancel_really_terminates_process(eid):
    j=request('/planning/jobs',dict(environment_id=eid,algorithm='M5',mode='formal',random_seed=88713))[1]
    deadline=time.monotonic()+20
    while time.monotonic()<deadline:
        j=request('/planning/jobs/'+j['job_id'])[1]
        if j['status']=='running' and 'pid' in j:break
        time.sleep(.1)
    assert j['status']=='running';pid=j['pid'];assert psutil.pid_exists(pid)
    code,c=request('/planning/jobs/'+j['job_id']+'/cancel',{});assert code==200 and c['status']=='cancelled'
    assert not psutil.pid_exists(pid)
    assert request('/planning/jobs/'+j['job_id']+'/result')[0]==409

def test_no_feasible_archive(spec):
    e=request('/environments/custom',dict(spec,battery_capacity=.01))[1]
    j=request('/planning/jobs',dict(environment_id=e['environment_id'],algorithm='M5',evaluation_budget=64,population_size=12,random_seed=6))[1]
    assert wait_job(j['job_id'])['status']=='infeasible'
    r=request('/planning/jobs/'+j['job_id']+'/result')[1]
    assert not r['pareto_solutions'] and r['task_completion_rate']==0 and r['error_message']

def test_export_and_reload():
    jobs=request('/planning/history')[1];j=next(j for j in jobs if j['status']=='completed')
    bundle=request('/planning/jobs/'+j['job_id']+'/export?format=json')[1]
    code,b=request('/imports/validate',bundle);assert code==200 and b['archive']['pareto_solutions']==bundle['archive']['pareto_solutions']
    bundle['archive']['pareto_solutions'][0]['energy']+=1
    assert request('/imports/validate',bundle)[0]==400
    assert request('/planning/jobs/'+j['job_id']+'/export?format=exe')[0]==400

def test_whitelist_and_readonly_contract():
    code,files=request('/exports');assert code==200
    assert len([f for f in files if f['format']=='png'])==20
    assert request('/exports/not_whitelisted')[0]==404
    assert request('/planning/jobs/invalid')[0]==404
    assert request('/planning/jobs/'+'a'*32)[0]==404

def test_algorithm_comparison_retains_five_actual_fronts():
    mid=next(e['id'] for e in request('/environments')[1] if e.get('environment')=='Simple')
    code,a=request('/environments/'+mid+'/comparison');assert code==200,a
    assert set(m for s in a['pareto_solutions'] for m in s['source_algorithms'])=={'M1','M2','M3','M4','M5'}
    baseline=next(s for s in a['pareto_solutions'] if 'M1' in s['source_algorithms'])
    code,d=request('/environments/'+mid+'/solutions/'+baseline['solution_id']);assert code==200,d
    assert d['solution']['solution_id']==baseline['solution_id'] and all(d['solution']['feasibility_checks'].values())

@pytest.mark.parametrize('route',['benchmark','ablation','scalability','robustness','statistics','convergence'])
def test_scientific_endpoints(route):assert request('/experiments/'+route)[0]==200
