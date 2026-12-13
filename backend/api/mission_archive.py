"""Portable, independently verified Web archives; never grants research trust."""
import time
import numpy as np
from backend.api.contracts import validate_contract
from backend.api.web_data import city_from_environment,WEB
from backend.environment.identity import model_key
from backend.api.web_storage import write_json
from backend.api.validation import validate_environment
from backend.optimization.artifacts import digest
from backend.api.web_worker import detail
from scripts.phase3_support import IndependentRouteAudit

def archive_digest(value):
    def normalize(v):
        if isinstance(v,float) and v.is_integer():return int(v)
        if isinstance(v,(list,tuple)):return [normalize(x) for x in v]
        if isinstance(v,dict):return {k:normalize(x) for k,x in v.items()}
        return v
    return digest(normalize(value))

def portable(bundle):
    value=dict(bundle);value['archive_version']=2
    value['payload_sha256']=archive_digest({k:v for k,v in value.items() if k!='payload_sha256'})
    return value

def validate_portable(bundle):
    started=time.perf_counter()
    if not isinstance(bundle,dict):raise ValueError("Archive must be an object")
    if isinstance(bundle.get("archive"),dict) and bundle["archive"].get("continuation"):raise ValueError("Multi-version continuation archives require original Web history; portable import accepts single-environment missions only")
    if bundle.get('archive_version',1) not in [1,2]:raise ValueError('Unsupported archive version')
    if 'payload_sha256' in bundle and bundle['payload_sha256']!=archive_digest({k:v for k,v in bundle.items() if k!='payload_sha256'}):raise ValueError('Archive checksum mismatch')
    if not isinstance(bundle,dict):raise ValueError('Archive must be an object')
    e=bundle.get('environment',{});a=bundle.get('archive',{})
    if not isinstance(a,dict):raise ValueError('Archive result must be an object')
    try:validate_contract('Environment',e)
    except Exception as exc:raise ValueError('ARCHIVE_SCHEMA: '+str(exc)[:500]) from exc
    if not 12<=e['map_width']<=64 or not 12<=e['map_height']<=64 or not 1<=len(e['targets'])<=50:raise ValueError('Archive environment limits exceeded')
    if not 5<=e['grid_resolution']<=20 or not 0<e['battery_capacity']<=1000 or not 0<=e['safety_distance']<=40:raise ValueError('Archive physical bounds exceeded')
    if np.max(np.abs(e['wind_field']))>20 or np.max(e['risk_field'])>3200:raise ValueError('Archive field bounds exceeded')
    c=city_from_environment(e);validate_environment(c);details={};solutions=a.get('pareto_solutions',[])
    if not isinstance(solutions,list) or not all(isinstance(s,dict) and isinstance(s.get('trajectory'),list) for s in solutions):raise ValueError('Archive solution list is invalid')
    if not isinstance(a.get('details',{}),dict):raise ValueError('Archive details must be an object')
    if sum(len(s.get('trajectory',[])) for s in solutions)>100000:raise ValueError('Total archived trajectory points exceed 100000')
    if not 1<=len(solutions)<=200:raise ValueError('Archive requires 1–200 solutions')
    independent=IndependentRouteAudit(c)
    for sol in solutions:
        try:validate_contract('ParetoSolution',sol)
        except Exception as exc:raise ValueError('ARCHIVE_SCHEMA: '+str(exc)[:500]) from exc
        p=np.array([[v['x_m'],v['y_m']] for v in sol['trajectory']])/c.cell
        if len(p)>10000:raise ValueError('Trajectory limit exceeded')
        times=np.array([v['t_s'] for v in sol['trajectory']]);expected=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1)*c.cell/c.speed)]
        if not np.allclose(times,expected,rtol=1e-9,atol=1e-8):raise ValueError('Trajectory clock differs from fixed-speed model')
        archived_detail=a.get('details',{}).get(sol['solution_id'],{})
        if not isinstance(archived_detail,dict):raise ValueError('Invalid archived solution detail')
        events=archived_detail.get('mission_events',[])
        if not isinstance(events,list) or not all(isinstance(v,dict) and {'kind','task_id','t_s'}<=set(v) for v in events):raise ValueError('Invalid archived event records')
        execution=[v for v in events if v['kind']=='execute_task']
        if [v['task_id'] for v in execution]!=sol['visit_order']:raise ValueError('Formal execution events required in visit order')
        indices=[0]
        for event in execution:
            matches=np.flatnonzero(np.isclose(times,event['t_s'],rtol=0,atol=1e-8))
            if len(matches)!=1 or matches[0]<=indices[-1] or not np.allclose(p[matches[0]],c.points[event['task_id']]):raise ValueError('Invalid mission execution event')
            indices.append(int(matches[0]))
        indices.append(len(p)-1);nodes=[0]+sol['visit_order']+[0]
        lib={(x,y):[p[i:j+1]] for x,y,i,j in zip(nodes[:-1],nodes[1:],indices[:-1],indices[1:])}
        s=dict(solution_id=sol['solution_id'],path=p.tolist(),order=sol['visit_order'],choices=[0]*(len(nodes)-1),f=[sol['distance'],sol['energy'],sol['risk']])
        d=detail(c,s,lib,'archive',independent)
        for k in ['distance','energy','risk','flight_time','number_of_turns','min_clearance','remaining_battery']:
            if not np.isclose(sol[k],d['solution'][k],rtol=1e-9,atol=2e-8):raise ValueError('Archive metric mismatch: '+k)
        details[sol['solution_id']]=d
    ids=set(details)
    if len(ids)!=len(solutions) or set(a.get('recommended_solutions',{}))!={'distance','energy','risk','compromise'} or any(v not in ids for v in a['recommended_solutions'].values()):raise ValueError('Invalid solution references')
    F=np.array([[s['distance'],s['energy'],s['risk']] for s in solutions]);
    if np.any(np.all(F[:,None]<=F[None,:],axis=2)&np.any(F[:,None]<F[None,:],axis=2)):raise ValueError('Archive contains a dominated solution')
    lo=F.min(0);span=np.maximum(np.ptp(F,axis=0),1e-9);indices=list(np.argmin(F,axis=0))+[int(np.argmin(np.linalg.norm((F-lo)/span,axis=1)))];recommendations={k:solutions[int(i)]['solution_id'] for k,i in zip(['distance','energy','risk','compromise'],indices)}
    key=model_key(c);e=dict(e,environment_id='custom_'+key[:24],model_hash=key)
    write_json(WEB/'environments'/(e['environment_id']+'.json'),dict(environment=e,import_provenance='external simulation; independently checked, not formal research'))
    return dict(environment=e,archive=dict(a,job_id=a.get('job_id') or 'imported_'+archive_digest(a)[:24],status='completed',feasible=True,algorithm='Imported verified simulation',comparison_scope=None,normalization=dict(lo=lo.tolist(),span=span.tolist()),recommended_solutions=recommendations,timings=None,execution_time=time.perf_counter()-started,execution_time_scope='independent import verification; original optimizer timing is unverified',details=details,data_source='imported_verified_simulation',is_realtime=False,trust_scope='independently verified imported simulation; not formal research',archive_version=2))
