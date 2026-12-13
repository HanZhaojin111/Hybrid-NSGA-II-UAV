"""Actual HTTP continuation evidence with no optimizer mocks."""
import time,json,urllib.request
from backend.optimization.artifacts import ROOT
def call(path,data=None):
    q=urllib.request.Request('http://127.0.0.1:8000/api'+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(q,timeout=90) as r:return json.load(r)
def wait(j):
    for _ in range(180):
        j=call('/planning/jobs/'+j['job_id'])
        if j['status'] not in ['queued','running']:return j
        time.sleep(.3)
    raise RuntimeError('Timeout')
def main():
    spec=dict(width=16,height=16,base=[20,20],targets=[[100,20],[100,100],[20,100]],safety_distance=0,wind_speed=1)
    e=call('/environments/custom',spec);j=wait(call('/planning/jobs',dict(environment_id=e['environment_id'],evaluation_budget=64,population_size=12,random_seed=int(time.time())%2147483647)))
    assert j['status']=='completed',j
    r=call('/planning/jobs/'+j['job_id']+'/result');sid=r['recommended_solutions']['compromise'];d=r['details'][sid];event=next(v for v in d['mission_events'] if v['kind']=='execute_task');spec['wind_speed']=2
    new=wait(call('/simulation/replan',dict(parent_job_id=j['job_id'],solution_id=sid,pause_time=event['t_s'],environment=spec,evaluation_budget=64,random_seed=43)))
    assert new['status']=='completed',new
    result=call('/planning/jobs/'+new['job_id']+'/result');assert result['resume_time']==event['t_s'];assert new['environment_model_hash']!=j['environment_model_hash']
    for s in result['pareto_solutions']:
        detail=result['details'][s['solution_id']];assert s['visit_order'][0]==event['task_id'];assert all(s['feasibility_checks'].values());assert s['trajectory'][0]==r['pareto_solutions'][next(i for i,v in enumerate(r['pareto_solutions']) if v['solution_id']==sid)]['trajectory'][0]
        for key in ['distance','energy','risk']:assert abs(detail['samples'][-1][key]-s[key])<1e-8
        assert [v['task_id'] for v in detail['mission_events'] if v['kind']=='execute_task']==s['visit_order']
    for solution in result['pareto_solutions']:
        samples=result['details'][solution['solution_id']]['samples']
        for key in ['distance','energy','risk']:
            assert all(b[key]>=a[key]-1e-9 for a,b in zip(samples,samples[1:])),key
    spent=next(v for v in d['samples'] if abs(v['t_s']-event['t_s'])<1e-8)['energy']
    low=dict(spec,battery_capacity=spent+.001)
    failed=wait(call('/simulation/replan',dict(parent_job_id=j['job_id'],solution_id=sid,pause_time=event['t_s'],environment=low,evaluation_budget=16,random_seed=44)))
    assert failed['status']=='infeasible',failed
    failure_result=call('/planning/jobs/'+failed['job_id']+'/result')
    assert not failure_result['feasible'] and not failure_result['pareto_solutions']
    assert '预算' in failure_result['error_message']
    (ROOT/'results/phase5/tests/replanning_no_feasible.json').write_text(json.dumps(dict(job=failed,result=failure_result),ensure_ascii=False),encoding='utf-8')
    (ROOT/'results/phase5/tests/replanning_http.json').write_text(json.dumps(dict(parent=j,replanned=new,result=result),ensure_ascii=False),encoding='utf-8');print('Actual continuation passed:',len(result['pareto_solutions']),'solutions')
if __name__=='__main__':main()
