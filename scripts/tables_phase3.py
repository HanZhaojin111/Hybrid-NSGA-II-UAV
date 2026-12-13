"""Ten report table families in CSV, Markdown and LaTeX from audited data."""
import csv,json,math
from pathlib import Path
import numpy as np
from backend.optimization.artifacts import ROOT,OUT,read_json,write_json
from scripts.statistics_phase3 import load_views,describe
from scripts.run_phase3 import load_map

def cell(v):
    if v is None: return 'NA'
    if isinstance(v,float): return f'{v:.6g}'
    if isinstance(v,(dict,list,tuple)): return json.dumps(v,ensure_ascii=False)
    return str(v)
def latex(v):
    text=cell(v); replacements={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}'}
    return ''.join(replacements.get(c,c) for c in text)
def emit(name,rows):
    if not rows: raise ValueError('Empty table '+name)
    headers=list(rows[0]); folder=OUT/'tables'; folder.mkdir(parents=True,exist_ok=True)
    with (folder/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=headers); w.writeheader(); w.writerows({k:cell(v) for k,v in row.items()} for row in rows)
    md='| '+' | '.join(headers)+' |\n|'+'|'.join(['---']*len(headers))+'|\n'+'\n'.join('| '+' | '.join(cell(r[k]).replace('|','\\|') for k in headers)+' |' for r in rows)+'\n'; (folder/(name+'.md')).write_text(md,encoding='utf-8')
    tex='\\begin{tabular}{'+'l'*len(headers)+'}\n\\toprule\n'+' & '.join(latex(k) for k in headers)+r' \\'+'\n\\midrule\n'+'\n'.join(' & '.join(latex(r[k]) for k in headers)+r' \\' for r in rows)+'\n\\bottomrule\n\\end{tabular}\n'; (folder/(name+'.tex')).write_text(tex,encoding='utf-8')

def main():
    manifest=read_json(OUT/'manifest.json'); formal=load_views('formal'); ab=load_views('ablation'); scale=load_views('scalability'); robust=load_views('robustness'); desc=read_json(OUT/'statistics/descriptive.json'); comp=read_json(OUT/'statistics/comparisons.json'); factor=read_json(OUT/'statistics/factorial.json')
    if len(formal)!=40: raise ValueError('40 formal map views required')
    parameter_rows=[]
    for m in ['M1','M2','M3','M4','M5']:
        job=next(j for j in manifest['jobs'].values() if j['config']['method']==m); c=job['config']; 
        parameter_rows.append(dict(category='algorithm',parameter=m+' logical budget',value=c['budget'],unit='evaluations'))
        if m not in ['M1','M2']:
            for key,value in [('requested population cap',c['population']),('crossover',c['options']['crossover_probability']),('mutation',c['options']['mutation_probability'])]: parameter_rows.append(dict(category='algorithm',parameter=m+' '+key,value=value,unit='count' if 'population' in key else 'probability'))
            parameter_rows.append(dict(category='algorithm',parameter=m+' effective heuristic ratio',value=.2 if m=='M3' else (.4 if m=='M5' else 0.),unit='fraction'))
        if m=='M5': parameter_rows.append(dict(category='algorithm',parameter='M5 local frequency',value=.1,unit='probability'))
    city,_,_=load_map(formal[0]['map_id'])
    for key,unit in [('cell','m'),('speed','m/s'),('max_air','m/s'),('battery','Wh'),('p0','W'),('k','W/(m/s)^3'),('turn','J/rad'),('integration_step','m')]: parameter_rows.append(dict(category='model',parameter=key,value=getattr(city,key),unit=unit))
    emit('Table01_parameters',parameter_rows)
    rows=[]
    for env in ['Simple','Urban','Dense','Complex Wind']:
        vs=[v for v in formal if v['environment_type']==env]; metas=[load_map(v['map_id'])[2] for v in vs]; rows.append(dict(environment=env,maps=len(vs),map_seeds=[v['map_seed'] for v in vs],grid_width=32,grid_height=32,resolution_m=10,targets=vs[0]['tasks'],obstacle_primitives=metas[0]['environment']['actual_obstacles'],safety_distance_m=10,battery_Wh=160))
    emit('Table02_environments',rows)
    rows=[]
    for group in desc['aggregates']:
        if group['scope']=='all': continue
        row=dict(environment=group['scope'],method=group['method'],independent_maps=group['map_count'])
        for key in ['hv','igd']:
            d=group['metrics'][key]
            for stat in ['mean','std','median','iqr','min','max']: row[key+'_'+stat]=d[stat]
            row[key+'_ci95']=d['ci95']
        rows.append(row)
    emit('Table03_formal_quality',rows)
    rows=[]
    for env in ['Simple','Urban','Dense','Complex Wind']:
        for method in ['M1','M2','M3','M4','M5']:
            D=[]; E=[]; R=[]; time=[]; end=[]; feasible=[]; coverage=[]; rss=[]
            for view in [v for v in formal if v['environment_type']==env]:
                entries=[e for e in view['entries'] if e['record']['method']==method]; extremes=[e['extreme_objectives'] for e in entries if e['extreme_objectives']]
                if extremes:
                    a=np.mean(extremes,axis=0); D.append(float(a[0])); E.append(float(a[1])); R.append(float(a[2]))
            rows.append(dict(environment=env,method=method,min_distance_over_archive_m=describe(D)['mean'],min_energy_over_archive_Wh=describe(E)['mean'],min_risk_over_archive_m=describe(R)['mean'],note='Separate objective minima, not a single trajectory'))
    emit('Table04_objective_extremes',rows)
    rows=[]
    for group in desc['aggregates']:
        if group['scope']=='all': continue
        row=dict(environment=group['scope'],method=group['method'],maps=group['map_count'])
        for key in ['optimization_seconds','end_to_end_seconds','feasibility_rate','pareto_size','cache_hit_rate']:
            row[key+'_mean']=group['metrics'][key]['mean']; row[key+'_sd_maps']=group['metrics'][key]['std']
        metas=[load_map(v['map_id'])[2] for v in formal if v['environment_type']==group['scope']]; row['candidate_library_seconds_mean']=0. if group['method'] in ['M1','M2'] else float(np.mean([m['library_stats']['seconds'] for m in metas])); rows.append(row)
    emit('Table05_runtime_feasibility',rows)
    rows=[]
    for family,key in [('primary','primary'),('supplementary','supplementary'),('environment_exploratory','environment_exploratory')]:
        for c in comp[key]: rows.append(dict(family=family,comparison=c['left']+' vs '+c['right'],scope=c['scope'],metric=c['metric'],maps=c['maps'],mean_absolute_improvement=c['mean_absolute_improvement'],relative_improvement_mean=c['relative_improvement']['mean'],ci95=c['ci95'],generator_block_ci95=c['generator_block_ci95'],generator_blocks=c['generator_block_test']['blocks'],generator_block_p_holm=c['generator_block_p_holm'],generator_sign_p_holm=c['generator_sign_p_holm'],robust_significant=c['robust_significant_05'],rank_biserial=c['rank_biserial'],wins=c['wins'],ties=c['ties'],losses=c['losses'],p_raw=c['p_raw'],p_holm=c['p_holm'],significant=c['significant_holm_05']))
    emit('Table06_inference',rows)
    rows=[]
    for env in ['all','Simple','Urban','Dense','Complex Wind']:
        for label in [f'A{i}' for i in range(8)]:
            vals={key:[] for key in ['hv','igd']}; sizes=[]
            for v in ab:
                if env!='all' and v['environment_type']!=env: continue
                es=[e for e in v['entries'] if e['record']['label']==label]
                for key in vals: vals[key].append(float(np.mean([e['metrics'][key] for e in es if e['metrics'][key] is not None])))
                sizes.append(float(np.mean([e['summary']['pareto_size'] for e in es])))
            rows.append(dict(environment=env,combination=label,map_scenarios=len(sizes),generator_blocks=len(set(v['map_seed'] for v in ab if env=='all' or v['environment_type']==env)),hv_mean=describe(vals['hv'])['mean'],hv_sd_maps=describe(vals['hv'])['std'],igd_mean=describe(vals['igd'])['mean'],igd_sd_maps=describe(vals['igd'])['std'],archive_size_mean=describe(sizes)['mean']))
    emit('Table07_ablation',rows)
    rows=[]
    for n in [5,10,20,30,50]:
        for method in ['M3','M4','M5']:
            values={k:[] for k in ['hv','igd','precompute_seconds','optimization_seconds','end_to_end_seconds','rss_bytes','feasibility_rate']}; sizes=[]
            for v in [v for v in scale if v['tasks']==n]:
                es=[e for e in v['entries'] if e['record']['method']==method]
                for k in values:
                    x=[e['metrics'].get(k) if k in ['hv','igd'] else e['summary'].get(k) for e in es]; x=[a for a in x if a is not None]
                    if x: values[k].append(float(np.mean(x)))
                sizes.append(load_map(v['map_id'])[2]['library_stats']['candidates'])
            row=dict(tasks=n,method=method,budget=1000,maps=5,seeds_per_map=5,candidate_library_size_mean=float(np.mean(sizes)))
            for k,samples in values.items(): d=describe(samples); row[k+'_mean']=d['mean']; row[k+'_sd_maps']=d['std']
            rows.append(row)
    emit('Table08_scalability',rows)
    rows=[]
    for v in robust:
        meta=load_map(v['map_id'])[2]
        for e in v['entries']:
            rows.append(dict(map_id=v['map_id'],family=e['record']['label'],method=e['record']['method'],variant=meta['spec']['variant'],status=e['summary']['status'],failure_reason=e['summary'].get('failure_reason'),hv=e['metrics']['hv'],igd=e['metrics']['igd'],feasible_candidate_fraction=e['summary']['feasibility_rate'],archive_size=e['summary']['pareto_size']))
    for r in read_json(OUT/'robustness/abnormal_inputs.json'): rows.append(dict(map_id='abnormal_input',family=r['case'],method='validation',variant={},status='expected_error_pass' if r['passed'] else 'failed',failure_reason=r['error'],hv=None,igd=None,feasible_candidate_fraction=None,archive_size=0))
    emit('Table09_robustness',rows)
    rows=[]
    for v in formal:
        for name,s in v['recommendations'].items(): rows.append(dict(map_id=v['map_id'],preference=name,solution_id=s['solution_id'],source_job_id=s['source_job_id'],distance_m=s['f'][0],energy_Wh=s['f'][1],risk_integral_m=s['f'][2],flight_time_s=s['audit']['flight_time_s'],turns=s['audit']['turns'],min_clearance_m=s['audit']['min_clearance_m'],remaining_battery_Wh=s['audit']['remaining_battery_Wh']))
    emit('Table10_recommendations',rows)
    emit('Supplement_factorial_effects',[{k:v for k,v in r.items() if k not in ['map_effects']} for r in factor['effects']])
    emit('Supplement_representation_matched',[{k:v for k,v in r.items() if k not in ['map_differences']} for r in factor['matched_controls']])
    print('10 table families + 2 supplements exported in CSV/Markdown/LaTeX')
if __name__=='__main__': main()
