"""Export strict Web contracts and four explicitly historical demo datasets."""
import math,json
from pathlib import Path
import numpy as np
from backend.optimization.artifacts import ROOT,OUT,read_json,write_json,file_hash
from backend.api.contracts import DOCUMENT,validate_contract
from scripts.run_phase3 import load_map,result_path
from scripts.phase3_support import solution_id
from backend.objectives.evaluator import smooth
from backend.algorithms.astar import search

def environment(mid):
    c,lib,meta=load_map(mid); cfg=c.config; obstacles=[]
    for b in cfg['obstacles']:
        if b['kind']=='rectangle':
            x,y,w,h=b['xywh']; vertices=[[x-.5,y-.5],[x+w-.5,y-.5],[x+w-.5,y+h-.5],[x-.5,y+h-.5]]
        else: vertices=b['vertices']
        obstacles.append(dict(kind=b['kind'],vertices_m=(np.array(vertices)*c.cell).tolist(),geometry_role='generation primitive; authoritative collision cells are hard_occupancy'))
    nf=cfg['no_fly']; value=dict(environment_id=mid,map_width=c.blocked.shape[1],map_height=c.blocked.shape[0],grid_resolution=c.cell,coordinate_system='XY metres, origin at grid cell (0,0) centre; nominal raster footprint extends half a cell outside first/last centres',base=(c.points[0]*c.cell).tolist(),targets=(c.points[1:]*c.cell).tolist(),obstacles=obstacles,no_fly_zones=[dict(kind='rasterized_circle',center_m=(np.array(nf['center'])*c.cell).tolist(),radius_m=nf['radius']*c.cell)],safety_distance=cfg['clearance_m'],wind_field=c.wind.tolist(),risk_field=c.risk.tolist(),hard_occupancy=c.raw.tolist(),safety_occupancy=c.blocked.tolist(),battery_capacity=c.battery,model_hash=meta['model_hash'])
    validate_contract('Environment',value); return value

def solution(mid,s,audit):
    c,_,_=load_map(mid); p=np.array(s['path'])*c.cell; times=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))/c.speed]
    value=dict(solution_id=s.get('solution_id',solution_id(mid,s)),visit_order=s['order'],trajectory=[dict(x_m=float(q[0]),y_m=float(q[1]),t_s=float(t)) for q,t in zip(p,times)],distance=float(s['f'][0]),energy=float(s['f'][1]),risk=float(s['f'][2]),flight_time=audit['flight_time_s'],number_of_turns=audit['turns'],min_clearance=audit['min_clearance_m'],remaining_battery=audit['remaining_battery_Wh'],feasibility_checks=audit['checks'])
    validate_contract('ParetoSolution',value); return value

def planning_result(jid,view):
    value=read_json(result_path(jid)); c=value['config']; mid=c['map_id']; result=value.get('result',{}); entry=next(e for e in view['entries'] if e['record']['job_id']==jid); metrics={m['solution_id']:m for m in entry['solutions']}
    sols=[solution(mid,s,metrics[solution_id(mid,s)]) for s in result.get('solutions',[])]; rec={}
    if sols:
        F=np.array([[s['distance'],s['energy'],s['risk']] for s in sols]); span=np.array(view['normalization']['span']); ideal=F.min(0); indices=list(np.argmin(F,axis=0))+[np.argmin(np.linalg.norm((F-ideal)/span,axis=1))]
        rec={k:sols[int(i)]['solution_id'] for k,i in zip(['distance','energy','risk','compromise'],indices)}
    output=dict(job_id=jid,status={'success':'completed','no_feasible_solution':'infeasible','failed':'failed'}[value['summary']['status']],execution_time=value['summary'].get('end_to_end_seconds',value['summary']['optimization_seconds']),feasible=bool(sols),task_completion_rate=value['summary']['task_completion_rate'] if sols else 0.,pareto_solutions=sols,recommended_solutions=rec,convergence_history=entry['history'],error_message=value.get('error') or (None if sols else value['summary'].get('failure_reason','No feasible solution in frozen budget')))
    validate_contract('PlanningResult',output); return output

def mission_legs(mid,s,source_method=None):
    city,lib,_=load_map(mid); nodes=[0]+s['order']+[0]; offset=0; time=0.; legs=[]; decoded=[]; events=[dict(kind='takeoff',task_id=0,t_s=0.)]
    segments=s['audit']['segments']
    for k,(a,b) in enumerate(zip(nodes[:-1],nodes[1:])):
        p=search(city,city.points[a],city.points[b],dijkstra=source_method=='M1')[0] if source_method in ['M1','M2'] else lib[a,b][s['choices'][k]]; p=smooth(city,p) if s.get('smoothed',False) else p
        decoded.extend(p.tolist() if k==0 else p[1:].tolist()); count=len(p)-1; piece=segments[offset:offset+count]; offset+=count
        D=sum(v['distance_m'] for v in piece); E=sum(v['energy_Wh'] for v in piece); R=sum(v['risk_integral_m'] for v in piece); duration=sum(v['duration_s'] for v in piece)
        legs.append(dict(from_task=a,to_task=b,start_time_s=time,end_time_s=time+duration,distance_m=D,energy_Wh=E,risk_integral_m=R,flight_time_s=duration,min_clearance_m=min(v['min_clearance_m'] for v in piece),remaining_battery_Wh=piece[-1]['remaining_battery_Wh'])); time+=duration
        events.append(dict(kind='execute_task' if b else 'return_to_base',task_id=b,t_s=time))
    assert np.array_equal(np.array(decoded),np.array(s['path']))
    assert np.allclose(np.sum([[v['distance_m'],v['energy_Wh'],v['risk_integral_m']] for v in legs],axis=0),s['f'],rtol=1e-9,atol=1e-8)
    return dict(mission_legs=legs,mission_events=events)

def main():
    manifest=read_json(OUT/'manifest.json'); formal=[read_json(p) for p in sorted((OUT/'statistics/map_views').glob('formal_*.json.gz'))]
    if len(formal)!=40: raise ValueError('Forty audited formal maps required')
    write_json(ROOT/'backend/api/phase3_schema.json',DOCUMENT); write_json(OUT/'api_examples/schema.json',DOCUMENT)
    export_count=0
    for view in formal:
        mid=view['map_id']; env=environment(mid); write_json(OUT/'raw_data/web_maps'/(mid+'.json.gz'),env)
        audits=read_json(OUT/'audit/maps'/(mid+'.json.gz'))['solution_audits']
        public_front=[solution(mid,s,audits[s['solution_id']]) for s in view['reference_solutions']]
        recommendations={name:s['solution_id'] for name,s in view['recommendations'].items()}
        write_json(OUT/'raw_data/web_maps'/(mid+'_archive.json.gz'),dict(data_source='historical_experiment_union',algorithm_version='2.0.0',pareto_solutions=public_front,recommended_solutions=recommendations,recommendation_details={name:dict(segments=s['audit']['segments'],keyframes=s['audit']['keyframes'],**mission_legs(mid,s,manifest['jobs'][s['source_job_id']]['config']['method'])) for name,s in view['recommendations'].items()},normalization=view['normalization'],tradeoff=view['tradeoff']))
        if view['map_seed']==201:
            slug={'Simple':'01_basic_patrol','Dense':'02_dense_city','Complex Wind':'03_wind_energy','Urban':'04_risk_sensitive'}[view['environment_type']]
            jid=next(e['record']['job_id'] for e in view['entries'] if e['record']['method']=='M5' and e['record']['seed']==1000)
            request=dict(environment_id=mid,algorithm='M5',random_seed=1000,evaluation_budget=4000,population_size=64,objective_preferences=[1/3]*3,algorithm_options=manifest['jobs'][jid]['config']['options']); validate_contract('PlanningRequest',request)
            result=planning_result(jid,view)
            write_json(OUT/'api_examples'/(slug+'_environment.json'),env); write_json(OUT/'api_examples'/(slug+'_request.json'),request); write_json(OUT/'api_examples'/(slug+'_result.json'),result)
            example=dict(algorithm='M5',environment_type=view['environment_type'],map_id=mid,seed=1000,objective_values=[[s['distance'],s['energy'],s['risk']] for s in result['pareto_solutions']],hv=next(e['metrics']['hv'] for e in view['entries'] if e['record']['job_id']==jid),igd=next(e['metrics']['igd'] for e in view['entries'] if e['record']['job_id']==jid),runtime=result['execution_time'],confidence_intervals={},statistical_results={}); validate_contract('ExperimentSummary',example); write_json(OUT/'api_examples'/(slug+'_experiment.json'),example)
            telemetry={k:dict(solution=solution(mid,s,s['audit']),segments=s['audit']['segments'],keyframes=s['audit']['keyframes'],source_job_id=s['source_job_id'],source_algorithm=manifest['jobs'][s['source_job_id']]['config']['method'],source_seed=manifest['jobs'][s['source_job_id']]['config']['seed'],**mission_legs(mid,s,manifest['jobs'][s['source_job_id']]['config']['method'])) for k,s in view['recommendations'].items()}
            write_json(OUT/'demo_data'/(slug+'.json.gz'),dict(scene_id=slug,data_source='historical_precomputed',is_realtime=False,environment=env,parameters=manifest['protocol'],pareto_solutions=public_front,recommended_solutions=telemetry,convergence_by_job={e['record']['job_id']:e['history'] for e in view['entries'] if e['record']['method'] in ['M3','M4','M5']},tradeoff=view['tradeoff'],display_altitude_m=40,altitude_role='display-only plane, no 3D flight dynamics modeled'))
            export_count+=1
    write_json(OUT/'audit/api_schema_validation.json',dict(formal_environments=40,demo_scenes=export_count,example_contracts=16,passed=True,finite_json=True,schema='JSON Schema 2020-12',recommendation_scope='Global formal map archive for web/demo data; within-run archive for single PlanningResult examples'))
    print('40 environments, 4 historical demos, 16 example contracts exported')
if __name__=='__main__': main()
