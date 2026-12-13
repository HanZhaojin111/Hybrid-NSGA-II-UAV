"""JSON Schema 2020-12 contracts for the future Web boundary."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if (ROOT/'.vendor').exists(): sys.path.insert(0,str(ROOT/'.vendor'))
from jsonschema import Draft202012Validator

N={'type':'number'}; NN={'type':'number','minimum':0}; MAYBE={'type':['number','null']}
def array(items,min_items=0): return dict(type='array',items=items,minItems=min_items)
def obj(properties,required=None,additional=False): return dict(type='object',properties=properties,required=required or list(properties),additionalProperties=additional)
POINT=obj(dict(x_m=N,y_m=N,t_s=NN))
CHECKS={'type':'object','additionalProperties':{'type':'boolean'},'required':['tasks','closed','collision','clearance','airspeed','battery']}
SCHEMAS={}
SCHEMAS['Environment']=obj(dict(environment_id={'type':'string'},map_width={'type':'integer','minimum':1},map_height={'type':'integer','minimum':1},grid_resolution={'type':'number','exclusiveMinimum':0},coordinate_system={'type':'string'},base=array(N,2),targets=array(array(N,2),1),obstacles=array({'type':'object'}),no_fly_zones=array({'type':'object'}),safety_distance=NN,wind_field=array(array(array(N,2))),risk_field=array(array(NN)),hard_occupancy=array(array({'type':'boolean'})),safety_occupancy=array(array({'type':'boolean'})),battery_capacity=NN,model_hash={'type':'string'}))
SCHEMAS['PlanningRequest']=obj(dict(environment_id={'type':'string'},algorithm={'enum':['M1','M2','M3','M4','M5']},random_seed={'type':'integer','minimum':0},evaluation_budget={'type':'integer','minimum':1},population_size={'type':'integer','minimum':2},objective_preferences=array(NN,3),algorithm_options={'type':'object'}))
SCHEMAS['ParetoSolution']=obj(dict(solution_id={'type':'string'},visit_order=array({'type':'integer','minimum':1},1),trajectory=array(POINT,2),distance=NN,energy=NN,risk=NN,flight_time=NN,number_of_turns={'type':'integer','minimum':0},min_clearance=NN,remaining_battery={'type':'number','minimum':-1e-8},feasibility_checks=CHECKS))
SCHEMAS['PlanningResult']=obj(dict(job_id={'type':'string'},status={'enum':['queued','running','completed','infeasible','failed']},execution_time=NN,feasible={'type':'boolean'},task_completion_rate={'type':'number','minimum':0,'maximum':1},pareto_solutions=array({'$ref':'#/$defs/ParetoSolution'}),recommended_solutions={'type':'object','additionalProperties':{'type':'string'}},convergence_history=array(obj(dict(evaluations={'type':'integer','minimum':1},hv=NN,igd=MAYBE,hv_excluded={'type':'integer','minimum':0}))),error_message={'type':['string','null']}))
SCHEMAS['ExperimentSummary']=obj(dict(algorithm={'type':'string'},environment_type={'type':'string'},map_id={'type':'string'},seed={'type':'integer'},objective_values=array(array(N,3)),hv=NN,igd=MAYBE,runtime=NN,confidence_intervals={'type':'object'},statistical_results={'type':'object'}))
SCHEMAS['Environment']['properties']['base']['maxItems']=2
SCHEMAS['Environment']['properties']['targets']['items']['maxItems']=2
SCHEMAS['Environment']['properties']['wind_field']['items']['items']['maxItems']=2
SCHEMAS['ExperimentSummary']['properties']['objective_values']['items']['maxItems']=3
DOCUMENT=dict(**{'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':SCHEMAS})

def validate_contract(kind,value):
    json.dumps(value,allow_nan=False)
    schema=dict(DOCUMENT,**{'$ref':'#/$defs/'+kind}); Draft202012Validator(schema).validate(value)
    if kind=='Environment':
        h,w=value['map_height'],value['map_width']
        for field in ['wind_field','risk_field','hard_occupancy','safety_occupancy']:
            if len(value[field])!=h or any(len(row)!=w for row in value[field]): raise ValueError('Field dimensions do not match grid')
    if kind=='PlanningRequest' and (len(value['objective_preferences'])!=3 or sum(value['objective_preferences'])<=0): raise ValueError('Three nonnegative preferences with positive sum required')
    if kind=='ParetoSolution':
        if not all(value['feasibility_checks'].values()): raise ValueError('ParetoSolution requires passed feasibility checks')
        if len(set(value['visit_order']))!=len(value['visit_order']): raise ValueError('Repeated formal task execution')
        if any(a['t_s']>=b['t_s'] for a,b in zip(value['trajectory'][:-1],value['trajectory'][1:])): raise ValueError('Trajectory time must increase')
    if kind=='PlanningResult':
        if value['feasible'] and set(value['recommended_solutions'])!={'distance','energy','risk','compromise'}: raise ValueError('Four recommendation preferences required')
        if value['status']=='completed' and not value['feasible']: raise ValueError('Completed planning requires a feasible archive')
        if value['status'] in ['infeasible','failed'] and not value['error_message']: raise ValueError('Failed/infeasible planning requires an explanation')
        ids={s['solution_id'] for s in value['pareto_solutions']}
        if any(s not in ids for s in value['recommended_solutions'].values()): raise ValueError('Recommendation not in Pareto set')
        for s in value['pareto_solutions']: validate_contract('ParetoSolution',s)
        if value['feasible']!=(bool(value['pareto_solutions'])): raise ValueError('Feasibility/result mismatch')
    return True
