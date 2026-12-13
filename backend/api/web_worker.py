from backend.api.web_storage import write_json
"""One killable planning process; numerical search code remains frozen."""
import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']: os.environ[k]='1'
import sys,time,math,traceback
import numpy as np
from backend.api.web_data import WEB,get_environment,city_from_environment
from backend.optimization.artifacts import read_json,digest
from backend.api.contracts import validate_contract
from backend.algorithms import astar
from backend.algorithms.nsga2 import optimize,Evaluator
from backend.objectives.evaluator import smooth
from backend.objectives.independent import interpolate
from scripts.phase3_support import IndependentRouteAudit,solution_id

def detail(city,s,lib,method,audit_engine=None):
    audit=(audit_engine or IndependentRouteAudit(city)).evaluate(s,True)
    if not audit['passed']: raise ValueError('Independent route verification failed: '+str(audit['checks']))
    p=np.array(s['path']); times=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1)*city.cell/city.speed)]
    sid=s.get('solution_id',solution_id('web',s))
    sol=dict(solution_id=sid,visit_order=s['order'],trajectory=[dict(x_m=float(q[0]*city.cell),y_m=float(q[1]*city.cell),t_s=float(t)) for q,t in zip(p,times)],distance=float(s['f'][0]),energy=float(s['f'][1]),risk=float(s['f'][2]),flight_time=audit['flight_time_s'],number_of_turns=audit['turns'],min_clearance=audit['min_clearance_m'],remaining_battery=audit['remaining_battery_Wh'],feasibility_checks=audit['checks'])
    validate_contract('ParetoSolution',sol)
    nodes=[0]+s['order']+[0]; offset=0; events=[dict(kind='takeoff',task_id=0,t_s=0)]; legs=[]; t=0
    for k,(a,b) in enumerate(zip(nodes[:-1],nodes[1:])):
        path=astar.search(city,city.points[a],city.points[b],dijkstra=method=='M1')[0] if method in ['M1','M2'] else lib[a,b][s['choices'][k]]
        if s.get('smoothed'): path=smooth(city,path)
        n=len(path)-1; segments=audit['segments'][offset:offset+n]; offset+=n
        duration=sum(v['duration_s'] for v in segments)
        legs.append(dict(from_task=a,to_task=b,start_time_s=t,end_time_s=t+duration,distance_m=sum(v['distance_m'] for v in segments),energy_Wh=sum(v['energy_Wh'] for v in segments),risk_integral_m=sum(v['risk_integral_m'] for v in segments)))
        t+=duration; events.append(dict(kind='execute_task' if b else 'return_to_base',task_id=b,t_s=t))
    assert offset==len(audit['segments'])
    # Sample the SAME midpoint quadrature bins, preserving spatial risk and wind.
    # Turning cost is a discrete event at the beginning of the outgoing segment.
    samples=integration_samples(city,p,audit,s['f'])
    return dict(solution=sol,segments=audit['segments'],mission_events=events,mission_legs=legs,samples=samples)

def integration_samples(city,p,audit,expected_f):
    samples=[dict(t_s=0,distance=0,energy=0,risk=0,wind=interpolate(city.wind,p[0]).tolist())]; D=E=R=T=0.
    for segment in audit['segments']:
        a=np.array(segment['start_grid']); b=np.array(segment['end_grid']); length=segment['distance_m']; n=max(1,math.ceil(length/city.integration_step)); velocity=(b-a)/np.linalg.norm(b-a)*city.speed; delta=length/n
        E+=segment['turn_energy_Wh']
        if segment['turn_energy_Wh']: samples.append(dict(t_s=T,distance=D,energy=E,risk=R,wind=segment['local_wind_m_s']))
        for i in range(n):
            q=a+(b-a)*(i+.5)/n; wind=interpolate(city.wind,q); risk=float(interpolate(city.risk,q)); dt=delta/city.speed
            E+=(city.p0+city.k*np.linalg.norm(velocity-wind)**3)*dt/3600; R+=risk*delta; D+=delta; T+=dt
            samples.append(dict(t_s=T,distance=D,energy=float(E),risk=R,wind=wind.tolist()))
    assert np.allclose([D,E,R],expected_f,rtol=1e-9,atol=2e-8)
    return samples

def run(jid):
    folder=WEB/'jobs'/jid; job=read_json(folder/'job.json');
    if job.get('kind')=='replanning':
        from backend.api.replanning import run_replan
        return run_replan(jid)
    c=job['request']; start=time.perf_counter()
    def progress(stage,**kw): write_json(folder/'progress.json',dict(stage=stage,elapsed_seconds=time.perf_counter()-start,**kw))
    try:
        progress('加载并验证环境'); e=get_environment(c['environment_id']); city=city_from_environment(e); lib={}; pre=time.perf_counter(); searches=0
        if c['algorithm'] not in ['M1','M2']:
            cache=WEB/'cache'/(e['model_hash']+'.npz')
            if cache.exists():
                with np.load(cache) as z:
                    for key in z.files:
                        a,b,i=map(int,key.split('_')); lib.setdefault((a,b),[]).append((i,z[key]))
                lib={k:[p for _,p in sorted(v,key=lambda x:x[0])] for k,v in lib.items()}; progress('已加载匹配环境哈希的候选库缓存')
            elif c['environment_id'].startswith('formal_'):
                from scripts.run_phase3 import load_map
                _,lib,_=load_map(c['environment_id']); progress('已加载正式地图候选库（仅复用候选，正在真实优化）')
            else:
                original=astar.search; total=len(city.points)*(len(city.points)-1)*len(astar.WEIGHTS)
                def counted(*args,**kwargs):
                    nonlocal searches
                    value=original(*args,**kwargs); searches+=1
                    if searches%8==0: progress('构建有向候选库',searches_completed=searches,searches_total=total)
                    return value
                astar.search=counted
                try: lib,stats=astar.build_library(city)
                finally: astar.search=original
                import io
                from backend.api.web_storage import atomic_bytes
                buf=io.BytesIO(); np.savez_compressed(buf,**{f'{a}_{b}_{i}':p for (a,b),ps in lib.items() for i,p in enumerate(ps)}); atomic_bytes(cache,buf.getvalue())
        preseconds=time.perf_counter()-pre; progress('真实算法优化',evaluations=0,budget=c['evaluation_budget'])
        if c['algorithm'] in ['M1','M2']:
            left=set(range(1,len(city.points))); order=[]; a=0
            while left:
                b=min(left,key=lambda b:np.linalg.norm(city.points[a]-city.points[b])); order.append(b);left.remove(b);a=b
            nodes=[0]+order+[0]
            for a,b in zip(nodes[:-1],nodes[1:]): lib[a,b]=[astar.search(city,city.points[a],city.points[b],dijkstra=c['algorithm']=='M1')[0]]
            ev=Evaluator(city,lib,1); s=ev.evaluate(order,[0]*(len(order)+1)); result=dict(solutions=[s] if s['violation']==0 else [],history=[],evaluations=1,counters=ev.counters())
        else:
            count=0; old=Evaluator.evaluate
            def observed(self,*args,**kwargs):
                nonlocal count
                s=old(self,*args,**kwargs); count+=1
                if count%16==0 or count==c['evaluation_budget']: progress('真实算法优化',evaluations=count,budget=c['evaluation_budget'])
                return s
            Evaluator.evaluate=observed
            try: result=optimize(city,lib,seed=c['random_seed'],budget=c['evaluation_budget'],population=c['population_size'],**job['effective_options'])
            finally: Evaluator.evaluate=old
        optseconds=time.perf_counter()-pre-preseconds; progress('独立路径校验与飞行遥测导出',evaluations=result['evaluations'])
        details={}; sols=[]
        independent=IndependentRouteAudit(city)
        for s in result['solutions']:
            d=detail(city,s,lib,c['algorithm'],independent); sid=d['solution']['solution_id']; details[sid]=d; sols.append(d['solution'])
        rec={}; normalization=None
        if sols:
            F=np.array([[s['distance'],s['energy'],s['risk']] for s in sols]); lo=F.min(0); span=np.maximum(np.ptp(F,axis=0),1e-9); Z=(F-lo)/span
            indices=list(np.argmin(F,axis=0))+[int(np.argmin(np.linalg.norm(Z,axis=1)))];rec={k:sols[int(i)]['solution_id'] for k,i in zip(['distance','energy','risk','compromise'],indices)};normalization=dict(lo=lo.tolist(),span=span.tolist())
        status='completed' if sols else 'infeasible'
        from backend.optimization.metrics import indicators
        history=[]
        for h in result['history']:
            front=np.array(h['front']); metrics=indicators([dict(f=f) for f in front],F,lo,span) if sols else dict(hv=0.,igd=None)
            excluded=int(np.any((front-lo)/span>=1.1,axis=1).sum()) if sols and len(front) else 0
            history.append(dict(evaluations=h['evaluations'],**metrics,hv_excluded=excluded))
        output=dict(job_id=jid,status=status,execution_time=time.perf_counter()-start,feasible=bool(sols),task_completion_rate=1. if sols else 0.,pareto_solutions=sols,recommended_solutions=rec,details=details,convergence_history=history,raw_convergence_history=result['history'],indicator_reference='within_run_final_empirical_front; not comparable to formal Phase3 indicators',error_message=None if sols else '当前模型与评价预算内没有获得可行路线；这不等于证明现实任务不可行。',data_source='live_computation',is_realtime=True,normalization=normalization,timings=dict(precompute_seconds=preseconds,optimization_seconds=optseconds,end_to_end_seconds=time.perf_counter()-start),evaluations=result['evaluations'],counters=result['counters'],environment_id=c['environment_id'],algorithm=c['algorithm'])
        write_json(folder/'result.json',output); write_json(folder/'raw.json',result); progress('完成',evaluations=result['evaluations']); write_json(folder/'worker_done.json',dict(status=status))
    except Exception as exc:
        write_json(folder/'worker_done.json',dict(status='failed',error=str(exc))); (folder/'traceback.log').write_text(traceback.format_exc(),encoding='utf-8')

if __name__=='__main__': run(sys.argv[1])
