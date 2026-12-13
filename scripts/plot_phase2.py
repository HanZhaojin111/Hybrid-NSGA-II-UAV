"""Plots and tables consume checkpointed results; no synthetic performance data."""
import csv,json,itertools
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scripts.audit_phase2 import ROOT,OUT,dump
from backend.environment.city import generate
from backend.optimization.pareto import archive
from backend.visualization.plots import save,results,environment,COLORS

FIG=OUT/'figures'
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def table(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def export_tables():
    rows=[]; allrs={}
    for stage in ['sensitivity','ablation','benchmarks','scalability']:
        rs=read(OUT/f'raw_data/{stage}_scored.json'); allrs[stage]=rs
        for r in rs:
            j=r['job']; F=np.array([s['f'] for s in r['solutions']])
            rows.append(dict(stage=stage,environment=j['environment'],tasks=j.get('tasks',r['environment']['tasks']),map_seed=j['map_seed'],method=j['method'],seed=j['seed'],label=j.get('label',''),budget=j['budget'],population=j['population'],hv=r.get('hv'),igd=r.get('igd'),archive_size=len(F),min_distance=float(F[:,0].min()) if len(F) else None,min_energy=float(F[:,1].min()) if len(F) else None,min_risk=float(F[:,2].min()) if len(F) else None,feasibility_rate=r['feasibility_rate'],task_completion_rate=r.get('task_completion_rate'),seconds=r['seconds'],precompute_seconds=r.get('precompute_seconds'),end_to_end_seconds=r.get('end_to_end_seconds'),evaluations=r['evaluations'],route_computations=r.get('counters',{}).get('route_computations'),route_cache_hits=r.get('counters',{}).get('route_cache_hits')))
    table(OUT/'tables/all_runs.csv',rows)
    table(OUT/'tables/benchmarks.csv',[r for r in rows if r['stage']=='benchmarks'])
    table(OUT/'tables/ablation.csv',[r for r in rows if r['stage']=='ablation'])
    return allrs

def main():
    allrs=export_tables()
    recommendation_audit=[]
    for env in ['Simple','Urban','Dense','Complex Wind']:
        rs=[r for r in allrs['benchmarks'] if r['job']['environment']==env]; city=generate(env,seed=89)
        plotrs=[dict(r,method=r['job']['method']) for r in rs]; rec=results(city,plotrs,FIG); environment(city,FIG); dump(OUT/'raw_data'/(env.replace(' ','_')+'_recommendations.json'),rec)
        pool=archive([s for r in rs for s in r['solutions']]); F=np.array([s['f'] for s in pool]); scale=np.maximum(np.ptp(F,axis=0),1e-9); scores=np.linalg.norm((F-F.min(0))/scale,axis=1)
        passed=all(np.isclose(rec[name]['f'][i],F[:,i].min()) for i,name in enumerate(['Distance','Energy','Risk'])) and np.isclose(np.linalg.norm((np.array(rec['Compromise']['f'])-F.min(0))/scale),scores.min())
        recommendation_audit.append(dict(environment=env,passed=bool(passed),objectives={k:s['f'] for k,s in rec.items()}))
        fig,axs=plt.subplots(1,5,figsize=(17,4))
        for idx,method in enumerate(['M1','M2','M3','M4','M5']):
            pool=archive([s for r in rs if r['job']['method']==method for s in r['solutions']]); A=np.array([s['f'] for s in pool]); idx2=np.argmin(np.linalg.norm((A-A.min(0))/np.maximum(np.ptp(A,axis=0),1e-9),axis=1)); p=np.array(pool[idx2]['path'])
            axs[idx].imshow(city.blocked,origin='lower',cmap='Greys'); axs[idx].plot(*p.T,c=COLORS[idx],lw=1.3); axs[idx].scatter(*city.points[1:].T,s=14,c='#B64342'); axs[idx].scatter(*city.points[0],marker='*',s=80,c='orange'); axs[idx].set_title(method); axs[idx].set_xlabel('x (grid)'); axs[idx].set_ylabel('y (grid)')
        save(fig,FIG,env.replace(' ','_')+'_five_paths')
        fig,axs=plt.subplots(1,2,figsize=(10,4))
        for i,method in enumerate(['M3','M4','M5']):
            for r in [r for r in rs if r['job']['method']==method]:
                h=r['history']
                for ax,metric in zip(axs,['hv','igd']):
                    ax.plot([v['evaluations'] for v in h],[v[metric] for v in h],c=COLORS[i+2],alpha=.55,label=method if r['job']['seed']==10 else None)
        for ax,metric in zip(axs,['HV','IGD']): ax.set_xlabel('Logical full-route evaluations'); ax.set_ylabel(metric)
        axs[0].legend(); save(fig,FIG,env.replace(' ','_')+'_convergence')
    dump(OUT/'audit/recommendation_selection.json',recommendation_audit); assert all(r['passed'] for r in recommendation_audit)
    # Explicit historical M4 vs M5 comparison.
    for name in ['Simple','Urban']:
        city=generate(name); rs=read(ROOT/f'results/raw_data/{name}_runs.json'); city.config['name']='Phase1_'+name
        results(city,[r for r in rs if r['method'] in ['M4','M5']],FIG)
    sensitivity=allrs['sensitivity']; fig,axs=plt.subplots(2,3,figsize=(14,8))
    for row,env in enumerate(['Simple','Urban']):
        for col,metric in enumerate(['hv','igd','seconds']):
            for i,method in enumerate(['M3','M4','M5']):
                rs=sorted([r for r in sensitivity if r['job']['label']=='budget' and r['job']['method']==method and r['job']['environment']==env],key=lambda r:r['job']['budget'])
                axs[row,col].plot([r['job']['budget'] for r in rs],[r[metric] for r in rs],marker='o',c=COLORS[i+2],label=method)
            axs[row,col].set_xlabel('Evaluation budget'); axs[row,col].set_ylabel(metric); axs[row,col].set_title(env)
    axs[0,0].legend(); save(fig,FIG,'budget_sensitivity')
    params=[('population','population',[32,64,100]),('heuristic_ratio','heuristic_ratio',[0,.2,.4]),('local_frequency','local_frequency',[.1,.25,.5]),('candidates','candidate_weights',[1,2,4]),('mutation','mutation_probability',[.1,.2,.4]),('crossover','crossover_probability',[.7,.9,1.])]
    fig,axs=plt.subplots(2,3,figsize=(14,8))
    for ax,(label,key,values) in zip(axs.ravel(),params):
        for i,method in enumerate(['M3','M4','M5']):
            rs=[r for r in sensitivity if r['job']['label']==label and r['job']['method']==method]
            if not rs: continue
            ax.plot(values,[np.mean([r['hv'] for r in rs if r['job'][key]==v]) for v in values],marker='o',label=method,c=COLORS[i+2])
        ax.set_xlabel(key); ax.set_ylabel('Mean normalized HV (two tuning maps)'); ax.legend()
    save(fig,FIG,'parameter_sensitivity')
    ab=allrs['ablation']; fig,axs=plt.subplots(2,2,figsize=(12,8)); effects=[]
    for row,env in enumerate(['Simple','Urban']):
        for ax,metric in zip(axs[row],['hv','igd']):
            means=[]; std=[]
            for label in [f'A{i}' for i in range(8)]:
                values=[r[metric] for r in ab if r['job']['environment']==env and r['job']['label']==label]; means.append(np.mean(values)); std.append(np.std(values,ddof=1))
            ax.bar(range(8),means,yerr=std,color='#3775BA',capsize=3); ax.set_xticks(range(8),[f'A{i}' for i in range(8)]); ax.set_ylabel(metric+' mean ± SD'); ax.set_title(env)
        for bit,name in enumerate(['heuristic','local','smoothing']):
            for metric in ['hv','igd']:
                enabled=[r[metric] for r in ab if r['job']['environment']==env and r['job']['flags'][bit]]; disabled=[r[metric] for r in ab if r['job']['environment']==env and not r['job']['flags'][bit]]
                effects.append(dict(environment=env,mechanism=name,metric=metric,enabled_minus_disabled=float(np.mean(enabled)-np.mean(disabled))))
    save(fig,FIG,'ablation'); table(OUT/'tables/ablation_main_effects.csv',effects)
    perf=read(OUT/'benchmarks/performance.json'); fig,axs=plt.subplots(1,2,figsize=(8,4))
    for ax,key,ylabel in zip(axs,['seconds','peak_bytes'],['Runtime (profiled s)','Peak traced Python bytes']): ax.bar(['Full evaluation','Cached evaluation'],[r[key] for r in perf['runs']],color=['#767676','#0F4D92']); ax.set_ylabel(ylabel)
    save(fig,FIG,'performance')
    scale=sorted(allrs['scalability'],key=lambda r:r['job']['tasks']); fig,axs=plt.subplots(1,3,figsize=(12,4))
    for ax,key,label in zip(axs,['seconds','precompute_seconds','end_to_end_seconds'],['Optimization (s)','Candidate precompute (s)','End-to-end compute (s)']): ax.plot([r['job']['tasks'] for r in scale],[r[key] for r in scale],marker='o',c='#0F4D92'); ax.set_xlabel('Task count'); ax.set_ylabel(label)
    save(fig,FIG,'scalability')
    energy=read(OUT/'audit/energy_analytic.json'); fig,ax=plt.subplots(figsize=(7,4))
    for w in [[0,0],[3,0],[-3,0],[0,3]]:
        rs=[r for r in energy if r['wind']==w]; ax.plot([r['distance_m'] for r in rs],[r['Wh'] for r in rs],marker='o',label=f'Wind {w} m/s')
    ax.set_xlabel('Distance (m)'); ax.set_ylabel('Energy (Wh)'); ax.legend(); save(fig,FIG,'wind_energy')
    data=read(OUT/'audit/integration.json'); fig,axs=plt.subplots(1,2,figsize=(10,4))
    for field in ['constant','linear','variable']:
        rs=[r for r in data if r['field']==field]; x=[r['step_m'] for r in rs]; axs[0].plot(x,[r['absolute_error'] for r in rs],marker='o',label=field); axs[1].plot(x,[r['resampling_error'] for r in rs],marker='o',label=field)
    for ax,y in zip(axs,['Absolute risk integral error','Path resampling discrepancy']): ax.set_xlabel('Integration step (m)'); ax.set_ylabel(y); ax.legend()
    save(fig,FIG,'integration_error'); print('Plots/tables completed',flush=True)
if __name__=='__main__': main()
