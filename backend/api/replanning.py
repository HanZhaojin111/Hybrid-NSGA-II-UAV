"""Event-triggered synthetic mission continuation. Separate from frozen benchmarks."""
import time,traceback
import numpy as np
from backend.api.web_data import WEB,get_environment,city_from_environment,save_custom
from backend.api.web_models import CustomEnvironment,PlanningRequest,Strict
from pydantic import Field
from backend.api.web_storage import write_json,read_json
from backend.optimization.artifacts import digest
from backend.algorithms.astar import build_library
from backend.algorithms.nsga2 import crossover,mutate
from backend.optimization.pareto import survivors,archive
from backend.objectives.evaluator import objectives,smooth
from backend.api.validation import validate_environment
from scripts.phase3_support import IndependentRouteAudit

class ReplanRequest(Strict):
    parent_job_id:str=Field(pattern=r'^[a-f0-9]{32}$')
    solution_id:str=Field(max_length=100)
    pause_time:float=Field(ge=0)
    environment:CustomEnvironment
    evaluation_budget:int=Field(default=128,ge=16,le=800)
    random_seed:int=Field(default=42,ge=0,le=2147483647)

def submit(req):
    from backend.api.web_jobs import manager
    parent=manager.get(req.parent_job_id)
    if parent['status']!='completed':raise ValueError('Completed synthetic Web mission required')
    old=read_json(manager.path(req.parent_job_id)/'result.json');env=get_environment(parent['request']['environment_id'])
    if not env['environment_id'].startswith('custom_'):raise ValueError('Only synthetic custom environments support this demonstration')
    if old.get('continuation'):raise ValueError('This demonstration supports one environment change per mission; start a new synthetic mission for another event')
    sol=next((s for s in old['pareto_solutions'] if s['solution_id']==req.solution_id),None)
    if sol is None:raise ValueError('Unknown parent solution')
    detail=old['details'][req.solution_id];events=detail['mission_events']
    allowed=[e['t_s'] for e in events if e['kind']=='execute_task']
    if not any(abs(t-req.pause_time)<1e-8 for t in allowed):raise ValueError('Pause at an executed task event to preserve an exact grid-centre state')
    if len(req.environment.targets)!=len(env['targets']) or list(req.environment.base)!=env['base']:raise ValueError('Keep original task identities and home base')
    completed=[e['task_id'] for e in events if e['kind']=='execute_task' and e['t_s']<=req.pause_time+1e-8]
    for k in completed:
        if list(req.environment.targets[k-1])!=env['targets'][k-1]:raise ValueError('Executed task positions are immutable')
    new=save_custom(req.environment)
    if new['model_hash']==env['model_hash']:raise ValueError('Change environment or remaining tasks before replanning')
    with manager.lock:
        j=manager.submit(PlanningRequest(environment_id=new['environment_id'],evaluation_budget=req.evaluation_budget,random_seed=req.random_seed))
        j.update(status='queued',cache_key=digest(req.model_dump()),kind='replanning',continuation=dict(parent_job_id=req.parent_job_id,solution_id=req.solution_id,pause_time=req.pause_time,completed_tasks=completed,old_environment_id=env['environment_id'],new_environment_id=new['environment_id'],event=req.model_dump()))
        j['request'].update(algorithm='Web OpenRoute NSGA-II',mode='simulation_continuation',population_size=16);j['effective_options']=dict(adapter='web-open-route-nsga-v1',closed_tour=False,fixed_home=True)
        write_json(manager.path(j['job_id'])/'job.json',j)
    return j

def run_replan(jid):
    from backend.api.web_worker import integration_samples
    folder=WEB/'jobs'/jid;j=read_json(folder/'job.json');ctx=j['continuation'];start=time.perf_counter()
    def progress(stage,**kw):write_json(folder/'progress.json',dict(stage=stage,elapsed_seconds=time.perf_counter()-start,**kw))
    try:
        old=read_json(WEB/'jobs'/ctx['parent_job_id']/'result.json');s=next(s for s in old['pareto_solutions'] if s['solution_id']==ctx['solution_id']);d=old['details'][s['solution_id']];t=ctx['pause_time'];idx=next(i for i,p in enumerate(s['trajectory']) if abs(p['t_s']-t)<1e-8);prefix=s['trajectory'][:idx+1];spent=next(v for v in d['samples'] if abs(v['t_s']-t)<1e-8)
        e=get_environment(ctx['new_environment_id']);city=city_from_environment(e);remaining=[i for i in range(1,len(e['targets'])+1) if i not in ctx['completed_tasks']];home=city.points[0].copy();current=np.array([prefix[-1]['x_m'],prefix[-1]['y_m']])/city.cell
        city.points=np.vstack([current,city.points[remaining],home]);city.battery=e['battery_capacity']-spent['energy']
        if city.battery<=0:raise ValueError('Remaining battery is exhausted')
        validate_environment(city);progress('为新环境构建剩余任务有向候选库');lib,_=build_library(city);n=len(remaining);end=n+1;rng=np.random.default_rng(j['request']['random_seed']);pool=[];pop=[];budget=j['request']['evaluation_budget']
        for evaluation in range(budget):
            if len(pop)<16:order=rng.permutation(np.arange(1,n+1)).tolist()
            else:
                a,b=rng.choice(len(pop),2,replace=True);order=crossover(pop[a]['order'],pop[b]['order'],rng) if n>1 else list(pop[a]['order']);order=mutate(order,rng)
            nodes=[0]+order+[end];pieces=[lib[a,b][int(rng.integers(len(lib[a,b])))] for a,b in zip(nodes[:-1],nodes[1:])];pieces=[smooth(city,p) for p in pieces];path=np.concatenate([pieces[0]]+[p[1:] for p in pieces[1:]]);f,air=objectives(city,path)
            extra=0.
            if len(prefix)>1:
                before=np.array([prefix[-1]['x_m']-prefix[-2]['x_m'],prefix[-1]['y_m']-prefix[-2]['y_m']]);after=path[1]-path[0];extra=city.turn*np.arccos(np.clip(before@after/np.linalg.norm(before)/np.linalg.norm(after),-1,1))/3600
            violation=max(0,float(f[1]+extra-city.battery))+max(0,air-city.max_air)
            item=dict(order=order,path=path.tolist(),f=f.tolist(),violation=violation,pieces=[p.tolist() for p in pieces],extra=extra);pool.append(item);pop=survivors(pop+[item],16)
            if evaluation%16==0:progress('真实剩余任务进化求解',evaluations=evaluation+1,budget=budget)
        front=archive(pool);public=[];details={}
        independent=IndependentRouteAudit(city)
        for candidate in front:
            path=np.array(candidate['path']);future_order=candidate['order']+[end];audit=independent.evaluate(dict(candidate,order=future_order),True)
            audit['checks']['closed']=bool(np.array_equal(path[0],current) and np.array_equal(path[-1],home));audit['checks']['battery']=bool(candidate['f'][1]+candidate['extra']<=city.battery+1e-9)
            if not all(audit['checks'].values()):raise ValueError('Independent future-route check failed')
            fs=integration_samples(city,path,audit,candidate['f']);future_times=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1)*city.cell/city.speed)];trajectory=prefix+[dict(x_m=float(q[0]*city.cell),y_m=float(q[1]*city.cell),t_s=float(t+dt)) for q,dt in zip(path[1:],future_times[1:])];order=ctx['completed_tasks']+[remaining[k-1] for k in candidate['order']];f=np.array(candidate['f'])+np.array([spent['distance'],spent['energy']+candidate['extra'],spent['risk']]);sid=digest(dict(jid=jid,path=trajectory))[:24]
            events=[v for v in d['mission_events'] if v['t_s']<=t+1e-8];offset=0
            for local,piece in zip(candidate['order']+[end],candidate['pieces']):
                offset+=len(piece)-1;events.append(dict(kind='return_to_base' if local==end else 'execute_task',task_id=0 if local==end else remaining[local-1],t_s=float(t+future_times[offset])))
            samples=[v for v in d['samples'] if v['t_s']<t-1e-8]+[spent]+[dict(v,t_s=v['t_s']+t,distance=v['distance']+spent['distance'],energy=v['energy']+spent['energy']+candidate['extra'],risk=v['risk']+spent['risk']) for v in fs]
            delta=np.diff(np.array([[v['x_m'],v['y_m']] for v in trajectory]),axis=0);unit=delta/np.linalg.norm(delta,axis=1)[:,None];turn_count=int(np.sum(np.arccos(np.clip(np.sum(unit[:-1]*unit[1:],axis=1),-1,1))>1e-7))
            sol=dict(solution_id=sid,visit_order=order,trajectory=trajectory,distance=float(f[0]),energy=float(f[1]),risk=float(f[2]),flight_time=float(trajectory[-1]['t_s']),number_of_turns=turn_count,min_clearance=min([v['min_clearance_m'] for v in d['segments'][:idx]]+[audit['min_clearance_m']]),remaining_battery=float(e['battery_capacity']-f[1]),feasibility_checks=audit['checks']);public.append(sol);details[sid]=dict(solution=sol,samples=samples,mission_events=events,segments=audit['segments'],validation_scope='future route in new environment; flown prefix retains old-version physics')
        rec={}
        if public:
            F=np.array([[s['distance'],s['energy'],s['risk']] for s in public]);indices=list(np.argmin(F,axis=0))+[int(np.argmin(np.linalg.norm((F-F.min(0))/np.maximum(np.ptp(F,axis=0),1e-9),axis=1)))];rec={k:public[int(i)]['solution_id'] for k,i in zip(['distance','energy','risk','compromise'],indices)}
        status='completed' if public else 'infeasible';out=dict(job_id=jid,status=status,feasible=bool(public),pareto_solutions=public,recommended_solutions=rec,details=details,execution_time=time.perf_counter()-start,task_completion_rate=1 if public else 0,data_source='live_computation',is_realtime=True,continuation=ctx,resume_time=t,error_message=None if public else '新环境和有限预算内未找到可行剩余路线',convergence_history=[])
        write_json(folder/'result.json',out);write_json(folder/'worker_done.json',dict(status=status));write_json(WEB.parent/'phase5/replanning_demo'/(jid+'.json'),dict(context=ctx,result=out))
    except Exception as exc:
        write_json(folder/'worker_done.json',dict(status='failed',error=str(exc)));(folder/'traceback.log').write_text(traceback.format_exc(),encoding='utf-8')
