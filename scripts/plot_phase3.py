"""Publication figures from frozen Phase 3 records; no fitted/smoothed curves."""
import json,itertools,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from scipy.stats import rankdata
import plotly.graph_objects as go
from backend.optimization.artifacts import ROOT,OUT,read_json,write_json,file_hash
from scripts.run_phase3 import load_map,result_path
from scripts.statistics_phase3 import load_views,bootstrap_contrast
from scripts.phase3_support import nondominated_union

METHODS=['M1','M2','M3','M4','M5']; ENVS=['Simple','Urban','Dense','Complex Wind']; COLORS=dict(zip(METHODS,['#777777','#009E73','#CC79A7','#D55E00','#0072B2'])); MARKERS=dict(zip(METHODS,['x','s','D','o','^']))
plt.rcParams.update({'font.family':['Arial','DejaVu Sans'],'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':1.1,'legend.frameon':False,'pdf.fonttype':42,'svg.fonttype':'none','savefig.facecolor':'white'})
FIG=OUT/'figures'; REQUESTED=set(sys.argv[1:]) if __name__=='__main__' else set(); TRACK=read_json(FIG/'figure_manifest.json')['figures'] if REQUESTED and (FIG/'figure_manifest.json').exists() else []
def save(fig,name,sources):
    if REQUESTED and name not in REQUESTED: plt.close(fig); return
    TRACK[:]=[r for r in TRACK if r['figure']!=name]
    fig.tight_layout(pad=1.2) if not name.startswith('Figure01') else fig.canvas.draw(); fig.savefig(FIG/(name+'.png'),dpi=300,facecolor='white'); fig.savefig(FIG/(name+'.pdf'),facecolor='white'); plt.close(fig); TRACK.append(dict(figure=name,sources=sources,png=name+'.png',pdf=name+'.pdf'))
def route(ax,city,s,color='#0072B2',label=None,background=True):
    h,w=city.blocked.shape; extent=[-.5*city.cell,(w-.5)*city.cell,-.5*city.cell,(h-.5)*city.cell]
    if background: ax.imshow(city.blocked,origin='lower',extent=extent,cmap='Greys',vmin=0,vmax=1); ax.scatter(*(city.points[1:]*city.cell).T,s=12,c='black',zorder=4); ax.scatter(*(city.points[0]*city.cell),s=75,c='#E69F00',marker='*',zorder=5)
    if s:
        p=np.array(s['path'])*city.cell; ax.plot(*p.T,lw=1.4,c=color,label=label,zorder=3)
    ax.set_aspect('equal'); ax.set_xlabel('x (m)'); ax.set_ylabel('y (m)')
def pooled(view,method):
    sols=[]
    for e in view['entries']:
        if e['record']['method']==method:
            value=read_json(result_path(e['record']['job_id'])); sols+=value.get('result',{}).get('solutions',[])
    return nondominated_union(sols)
def compromise(sols,span):
    if not sols: return None
    F=np.array([s['f'] for s in sols]); return sols[int(np.argmin(np.linalg.norm((F-F.min(0))/span,axis=1)))]
def group_means(views,env,method,key):
    result=[]
    for v in views:
        if v['environment_type']==env:
            vals=[e['metrics'][key] for e in v['entries'] if e['record']['method']==method and e['metrics'][key] is not None]
            if vals: result.append(float(np.mean(vals)))
    return result

def main():
    FIG.mkdir(parents=True,exist_ok=True); views=load_views('formal'); ab=load_views('ablation'); scale=load_views('scalability'); robust=load_views('robustness')
    if len(views)!=40 or len(ab)!=12 or len(scale)!=25: raise ValueError('Full analyzed datasets required')
    reps={env:next(v for v in views if v['environment_type']==env and v['map_seed']==201) for env in ENVS}
    sources=['statistics/map_views/formal_*','manifest.json']
    # 1: actual sample chromosome plus the implemented pipeline.
    fig=plt.figure(figsize=(13,6)); ax=fig.add_axes([.02,.5,.96,.45]); ax.set_axis_off()
    labels=['City + fields','Directed weighted A*','Permutation + route genes','NSGA-II + switches','Feasible ND archive']
    for i,label in enumerate(labels):
        x=i*.2; ax.add_patch(FancyBboxPatch((x+.01,.35),.17,.3,boxstyle='round,pad=.01',facecolor='#DDEAF5',edgecolor='#0072B2')); ax.text(x+.095,.5,label,ha='center',va='center',wrap=True,fontsize=10)
        if i<4: ax.annotate('',xy=(x+.21,.5),xytext=(x+.18,.5),arrowprops=dict(arrowstyle='->',color='#444444'))
    ax.text(.5,.05,'Heuristic seeding 40% | 2-opt proposals 10% | collision-aware smoothing',ha='center')
    v=reps['Simple']; entry=next(e for e in v['entries'] if e['record']['method']=='M5' and e['record']['seed']==1000); sample=read_json(result_path(entry['record']['job_id']))['result']['solutions'][0]
    ax2=fig.add_axes([.22,.08,.75,.35]); ax2.set_axis_off()
    for row,(name,genes) in enumerate([('Visit permutation',sample['order']),('Route candidate genes',sample['choices'])]):
        y=.65-row*.5; ax2.text(-.03,y+.1,name,ha='right',va='center')
        for j,g in enumerate(genes): ax2.add_patch(FancyBboxPatch((j*.12+.01,y),.1,.22,boxstyle='round,pad=.005',facecolor='white',edgecolor='#0072B2')); ax2.text(j*.12+.06,y+.11,str(g),ha='center',va='center')
    save(fig,'Figure01_architecture_encoding',sources+[entry['record']['job_id']])
    # 2: fixed representative environments, with physical coordinates.
    fig,axs=plt.subplots(4,3,figsize=(12,14))
    for row,env in enumerate(ENVS):
        city,_,_=load_map(reps[env]['map_id']); route(axs[row,0],city,None); axs[row,0].set_title(env+' / hard constraints')
        y,x=np.mgrid[:city.blocked.shape[0],:city.blocked.shape[1]]; axs[row,1].quiver(x[::3,::3]*10,y[::3,::3]*10,city.wind[::3,::3,0],city.wind[::3,::3,1]); axs[row,1].set_aspect('equal'); axs[row,1].set_title('Wind (m/s)')
        im=axs[row,2].imshow(city.risk,origin='lower',extent=[-5,315,-5,315],cmap='magma'); fig.colorbar(im,ax=axs[row,2],shrink=.7); axs[row,2].set_title('Risk proxy')
        for a in axs[row,1:]: a.set_xlabel('x (m)'); a.set_ylabel('y (m)')
    save(fig,'Figure02_formal_environments',sources)
    # 3: per-method compromises with one shared scale.
    v=reps['Dense']; city,_,_=load_map(v['map_id']); span=np.array(v['normalization']['span']); fig,axs=plt.subplots(1,5,figsize=(17,4))
    for ax,m in zip(axs,METHODS):
        s=compromise(pooled(v,m),span); route(ax,city,s,COLORS[m]); ax.set_title(m+('\nD=%.0f m, E=%.2f Wh\nR=%.1f m'%tuple(s['f']) if s else '\nInfeasible'),fontsize=9)
    save(fig,'Figure03_five_method_routes',sources)
    # 4 & 5: pooled nondominated front displays; underlying run records remain intact.
    fig=plt.figure(figsize=(12,10)); fig2,axs=plt.subplots(4,3,figsize=(15,15)); labels=['Distance (m)','Energy (Wh)','Risk integral (m)']
    for row,env in enumerate(ENVS):
        v=reps[env]; ax=fig.add_subplot(2,2,row+1,projection='3d'); html=go.Figure()
        for m in METHODS:
            sols=pooled(v,m)
            if not sols: continue
            F=np.array([s['f'] for s in sols]); ax.scatter(*F.T,c=COLORS[m],marker=MARKERS[m],s=14,label=m)
            html.add_trace(go.Scatter3d(x=F[:,0],y=F[:,1],z=F[:,2],mode='markers',name=m,marker=dict(color=COLORS[m],size=3)))
            for a,(i,j) in zip(axs[row],[(0,1),(0,2),(1,2)]): a.scatter(F[:,i],F[:,j],c=COLORS[m],marker=MARKERS[m],s=14,label=m); a.set_xlabel(labels[i]); a.set_ylabel(labels[j]); a.set_title(env)
        ax.set_xlabel(labels[0]); ax.set_ylabel(labels[1]); ax.set_zlabel(labels[2]); ax.set_title(env); ax.legend(fontsize=8)
        html.update_layout(title=env+' / historical pooled nondominated fronts',scene=dict(xaxis_title=labels[0],yaxis_title=labels[1],zaxis_title=labels[2])); html.write_html(FIG/(env.replace(' ','_')+'_pareto3d.html'),include_plotlyjs=True)
    axs[0,0].legend(); save(fig,'Figure04_pareto3d',sources); save(fig2,'Figure05_pareto_projections',sources)
    # 6: recommendations from actual global feasible ND set.
    v=reps['Complex Wind']; city,_,_=load_map(v['map_id']); fig=plt.figure(figsize=(15,8)); grid=fig.add_gridspec(2,4,height_ratios=[2,1]); names=['distance','energy','risk','compromise']; preference_colors=['#777777','#009E73','#D55E00','#0072B2']
    for i,name in enumerate(names): ax=fig.add_subplot(grid[0,i]); route(ax,city,v['recommendations'][name],preference_colors[i]); ax.set_title(name.capitalize())
    ax=fig.add_subplot(grid[1,:]); F=np.array([v['recommendations'][n]['f'] for n in names]); relative=(F/F[0]-1)*100
    for j,label in enumerate(['Distance','Energy','Risk']): ax.bar(np.arange(4)+(j-1)*.23,relative[:,j],width=.23,label=label)
    ax.axhline(0,c='black',lw=.7); ax.set_xticks(range(4),[n.capitalize() for n in names]); ax.set_ylabel('Change vs distance preference (%)'); ax.legend(ncol=3)
    save(fig,'Figure06_preferences_tradeoffs',sources)
    # 7/8: independent units are map means, not the 400 optimizer seeds.
    for number,key in [(7,'hv'),(8,'igd')]:
        fig,axs=plt.subplots(1,4,figsize=(15,4)); rng=np.random.default_rng(9091)
        for ax,env in zip(axs,ENVS):
            data=[group_means(views,env,m,key) for m in METHODS]; boxes=ax.boxplot(data,positions=range(5),patch_artist=True,manage_ticks=False,showmeans=True)
            for patch,m in zip(boxes['boxes'],METHODS): patch.set_facecolor(COLORS[m]); patch.set_alpha(.6)
            for i,(values,m) in enumerate(zip(data,METHODS)): ax.scatter(i+rng.uniform(-.1,.1,len(values)),values,s=12,c=COLORS[m],marker=MARKERS[m])
            ax.set_xticks(range(5),METHODS); ax.set_ylabel(key.upper()+' / map means'); ax.set_title(env)
        save(fig,f'Figure{number:02d}_{key}_distributions',['statistics/descriptive.json'])
    # 9/10: step plots of recorded archives; carry last observation forward.
    budgets=np.arange(100,4001,100)
    for number,key in [(9,'hv'),(10,'igd')]:
        fig,axs=plt.subplots(2,2,figsize=(12,8))
        for ax,env in zip(axs.ravel(),ENVS):
            for m in ['M3','M4','M5']:
                map_values=[]
                for v in [v for v in views if v['environment_type']==env]:
                    seed_values=[]
                    for e in [e for e in v['entries'] if e['record']['method']==m]:
                        h=e['history']; seed_values.append([next((x[key] for x in reversed(h) if x['evaluations']<=b),None) for b in budgets])
                    a=np.array([[np.nan if x is None else x for x in r] for r in seed_values]); map_values.append(np.nanmean(a,axis=0))
                A=np.array(map_values); mean=np.nanmean(A,axis=0); sd=np.nanstd(A,axis=0,ddof=1); ax.step(budgets,mean,where='post',c=COLORS[m],label=m,lw=1.8 if m=='M5' else 1.2); ax.fill_between(budgets,mean-sd,mean+sd,step='post',color=COLORS[m],alpha=.1)
            ax.set_xlabel('Logical full-route evaluations'); ax.set_ylabel(key.upper()+' (mean ± map SD)'); ax.set_title(env); ax.legend()
        save(fig,f'Figure{number:02d}_{key}_convergence',sources)
    # 11: all map differences, with within-map independent-seed bootstrap CIs.
    comparisons=read_json(OUT/'statistics/comparisons.json'); fig,axs=plt.subplots(1,2,figsize=(12,13)); env_colors=dict(zip(ENVS,['#777777','#009E73','#D55E00','#0072B2']))
    for ax,comp in zip(axs,comparisons['primary']):
        for i,d in enumerate(comp['map_differences']):
            v=next(v for v in views if v['map_id']==d['map_id']); a=[e['metrics'][comp['metric']] for e in v['entries'] if e['record']['method']=='M5']; b=[e['metrics'][comp['metric']] for e in v['entries'] if e['record']['method']=='M4']; sign=1 if comp['metric']=='hv' else -1
            ci=bootstrap_contrast([dict(environment=v['environment_type'],arrays=[a,b])],[sign,-sign]); ax.plot(ci,[i,i],c=env_colors[v['environment_type']],alpha=.6); ax.scatter(d['difference'],i,c=env_colors[v['environment_type']],s=18)
        ax.axvline(0,c='black',ls='--',lw=.8); ax.set_yticks(range(40),[d['map_id'].split('_')[-4]+' '+str(next(v['map_seed'] for v in views if v['map_id']==d['map_id'])) for d in comp['map_differences']],fontsize=7); ax.set_xlabel('Improvement in '+comp['metric'].upper()+' (positive favors M5)'); ax.set_title('M5 vs M4 / map-wise 95% intervals')
    save(fig,'Figure11_paired_improvements',['statistics/comparisons.json']+sources)
    # 12: factorial outcomes on twelve maps (three per environment).
    fig,axs=plt.subplots(1,2,figsize=(12,4))
    for ax,key in zip(axs,['hv','igd']):
        data=[]
        for i in range(8): data.append([np.mean([e['metrics'][key] for e in v['entries'] if e['record']['label']==f'A{i}']) for v in ab])
        boxes=ax.boxplot(data,positions=range(8),patch_artist=True,manage_ticks=False)
        for i,patch in enumerate(boxes['boxes']): patch.set_facecolor('#0072B2' if i==7 else '#AAD4E8')
        ax.set_xticks(range(8),[f'A{i}' for i in range(8)]); ax.set_ylabel(key.upper()+' / map means'); ax.set_title('Full 2³ factorial / 12 maps, 3 generator blocks')
    save(fig,'Figure12_factorial_outcomes',['statistics/map_views/ablation_*'])
    # 13: map-level main and interaction effects, raw metric direction labeled.
    fact=read_json(OUT/'statistics/factorial.json'); fig,axs=plt.subplots(1,2,figsize=(12,5))
    for ax,key in zip(axs,['hv','igd']):
        rs=[r for r in fact['effects'] if r['metric']==key]
        for i,r in enumerate(rs): ax.plot(r['generator_block_ci95'],[i,i],c='#0072B2'); ax.scatter(r['mean_effect'],i,c='#0072B2')
        ax.axvline(0,c='black',ls='--',lw=.8); ax.set_yticks(range(7),[r['mechanism'] for r in rs]); ax.set_xlabel(key.upper()+' enabled-minus-disabled contrast'); ax.set_title('95% generator-block intervals (3 blocks)')
    save(fig,'Figure13_mechanism_effects',['statistics/factorial.json'])
    # 14: within-map quality ranks prevent cross-size reference confusion.
    fig,axs=plt.subplots(1,3,figsize=(13,4)); ns=[5,10,20,30,50]
    for i,key in enumerate(['hv','igd']):
        rank_by_method={m:[] for m in ['M3','M4','M5']}
        for n in ns:
            ranks=[]
            for v in [v for v in scale if v['tasks']==n]:
                vals=[np.mean([e['metrics'][key] for e in v['entries'] if e['record']['method']==m]) for m in ['M3','M4','M5']]; ranks.append(rankdata(-np.array(vals) if key=='hv' else vals))
            for j,m in enumerate(['M3','M4','M5']): rank_by_method[m].append(float(np.mean(np.array(ranks)[:,j])))
        for m in ['M3','M4','M5']: axs[i].plot(ns,rank_by_method[m],marker=MARKERS[m],c=COLORS[m],label=m)
        axs[i].set_xlabel('Tasks'); axs[i].set_ylabel('Mean within-map '+key.upper()+' rank (lower better)'); axs[i].legend()
    for m in ['M3','M4','M5']:
        y=[np.mean([e['summary']['feasibility_rate'] for v in scale if v['tasks']==n for e in v['entries'] if e['record']['method']==m]) for n in ns]; axs[2].plot(ns,y,marker=MARKERS[m],c=COLORS[m],label=m)
    axs[2].set_xlabel('Tasks'); axs[2].set_ylabel('Feasible candidate fraction'); axs[2].legend(); save(fig,'Figure14_scaling_quality',['statistics/map_views/scalability_*'])
    # 15: separately show preprocessing, optimization, end-to-end and RSS.
    fig,axs=plt.subplots(2,2,figsize=(12,8))
    for ax,key,label in zip(axs.ravel(),['precompute_seconds','optimization_seconds','end_to_end_seconds','rss_bytes'],['Candidate precompute (s)','Optimization (s)','End-to-end compute (s)','End RSS (MiB)']):
        for m in ['M3','M4','M5']:
            ys=[]
            for n in ns:
                samples=[np.mean([e['summary'].get(key,0) for e in v['entries'] if e['record']['method']==m]) for v in scale if v['tasks']==n]; ys.append(np.mean(samples)/(1024**2 if key=='rss_bytes' else 1))
            ax.plot(ns,ys,c=COLORS[m],marker=MARKERS[m],label=m)
        ax.set_xlabel('Tasks'); ax.set_ylabel(label); ax.legend()
    save(fig,'Figure15_runtime_memory',['statistics/map_views/scalability_*'])
    # 16-18: independent stress scenarios, one fixed seed (descriptive only).
    wind=sorted([v for v in robust if 'robust_wind_' in v['map_id']],key=lambda v:load_map(v['map_id'])[2]['spec']['variant']['wind_multiplier']); fig,axs=plt.subplots(1,2,figsize=(12,4))
    for pref,color in [('distance','#777777'),('energy','#009E73')]:
        xs=[]; ys=[]
        for v in wind:
            c,_,_=load_map(v['map_id']); xs.append(float(np.linalg.norm(c.wind,axis=2).mean())); ys.append(v['recommendations'][pref]['f'][1] if v['recommendations'] else np.nan)
        axs[0].plot(xs,ys,marker='o',label=pref,c=color)
    axs[0].set_xlabel('Mean wind magnitude (m/s)'); axs[0].set_ylabel('Energy (Wh)'); axs[0].legend()
    v=wind[-1]; c,_,_=load_map(v['map_id']); route(axs[1],c,v['recommendations'].get('distance'),'#777777','Distance'); route(axs[1],c,v['recommendations'].get('energy'),'#009E73','Energy',False); axs[1].legend(); save(fig,'Figure16_wind_energy',['statistics/map_views/robustness_robust_wind_*'])
    risk=[v for v in robust if 'robust_risk_' in v['map_id']]; fig,axs=plt.subplots(1,3,figsize=(13,4))
    for ax,v in zip(axs,risk):
        c,_,meta=load_map(v['map_id']); ax.imshow(c.risk,origin='lower',extent=[-5,315,-5,315],cmap='magma'); route(ax,c,v['recommendations'].get('distance'),'#AAAAAA','Distance',False); route(ax,c,v['recommendations'].get('risk'),'#56B4E9','Risk',False); ax.set_title('Risk shift %s cells; amplitude ×%s'%(meta['spec']['variant'].get('risk_shift',0),meta['spec']['variant'].get('risk_multiplier',1)),fontsize=9); ax.legend()
    save(fig,'Figure17_risk_adaptation',['statistics/map_views/robustness_robust_risk_*'])
    battery=sorted([v for v in robust if 'robust_battery_' in v['map_id']],key=lambda v:load_map(v['map_id'])[0].battery); fig,ax=plt.subplots(figsize=(7,4))
    for m in ['M3','M4','M5']: ax.plot([load_map(v['map_id'])[0].battery for v in battery],[np.mean([e['summary']['feasibility_rate'] for e in v['entries'] if e['record']['method']==m]) for v in battery],marker=MARKERS[m],c=COLORS[m],label=m)
    ax.set_xscale('log'); ax.set_xlabel('Battery capacity (Wh)'); ax.set_ylabel('Feasible candidate fraction'); ax.legend(); save(fig,'Figure18_battery_feasibility',['statistics/map_views/robustness_robust_battery_*'])
    # 19: exact finite references are correctness tests, not formal quality proof.
    fig,axs=plt.subplots(1,3,figsize=(12,4))
    for ax,n in zip(axs,[3,4,5]):
        d=read_json(OUT/f'audit/preflight/physics/audit/exact_{n}.json'); F=np.array([s['f'] for s in d['exact']['solutions']]); ax.scatter(F[:,0],F[:,1],facecolors='none',edgecolors='black',s=90,label='Exact finite set')
        for r in d.get('approximate_runs',[]):
            F=np.array([s['f'] for s in r['result']['solutions']]); ax.scatter(F[:,0],F[:,1],s=25,marker='^' if r['method']=='M4' else 'x',label=r['method'])
        ax.set_title(f'{n} targets'); ax.set_xlabel('Distance (m)'); ax.set_ylabel('Energy (Wh)'); ax.legend(fontsize=7)
    save(fig,'Figure19_exact_reference',['audit/preflight/physics/audit/exact_*.json'])
    # 20: identify the isolated historical benchmark accurately.
    data=read_json(ROOT/'results/phase2/benchmarks/performance.json'); fig,axs=plt.subplots(1,2,figsize=(9,4))
    for ax,key,label in zip(axs,['seconds','peak_bytes'],['Profiled runtime (s)','Peak traced Python bytes']): ax.bar(['Full','Cached'],[r[key] for r in data['runs']],color=['#777777','#0072B2']); ax.set_ylabel(label); ax.set_title('Phase 2 fixed 200-request benchmark')
    save(fig,'Figure20_engineering_speedup',['../phase2/benchmarks/performance.json'])
    write_json(OUT/'figures/figure_manifest.json',dict(figures=TRACK,palette=COLORS,markers=MARKERS,data_policy='All curves/data from stored runs; convergence uses recorded archives and last-observation carry forward, not smoothing',representative_maps={e:v['map_id'] for e,v in reps.items()})); print('20 figure families exported',flush=True)
if __name__=='__main__': main()
