"""Map-level inference with hierarchical resampling; seeds are not maps."""
import itertools,math
import numpy as np
from scipy.stats import wilcoxon,rankdata,binomtest
from backend.optimization.artifacts import OUT,read_json,write_json,digest

METRICS=['hv','igd','optimization_seconds','end_to_end_seconds','feasibility_rate','pareto_size','cache_hit_rate']
def describe(values):
    x=np.array([v for v in values if v is not None and np.isfinite(v)],float)
    if not len(x): return dict(n=0,mean=None,std=None,median=None,iqr=None,min=None,max=None)
    return dict(n=len(x),mean=float(x.mean()),std=float(x.std(ddof=1)) if len(x)>1 else None,median=float(np.median(x)),iqr=float(np.quantile(x,.75)-np.quantile(x,.25)),min=float(x.min()),max=float(x.max()))
def holm(rows):
    order=sorted(range(len(rows)),key=lambda i:rows[i]['p_raw']); previous=0.
    for rank,i in enumerate(order):
        adjusted=min(1.,max(previous,(len(rows)-rank)*rows[i]['p_raw'])); rows[i]['p_holm']=adjusted; rows[i]['significant_holm_05']=adjusted<.05; previous=adjusted
    return rows

def rank_test(differences):
    d=np.array(differences,float); active=d[np.abs(d)>1e-12]
    if not len(active): return dict(p_raw=1.,rank_biserial=0.,wins=0,ties=len(d),losses=0)
    ranks=rankdata(np.abs(active)); effect=float((ranks[active>0].sum()-ranks[active<0].sum())/ranks.sum())
    return dict(p_raw=float(wilcoxon(active,alternative='two-sided',method='auto').pvalue),rank_biserial=effect,wins=int(np.sum(d>1e-12)),ties=int(np.sum(np.abs(d)<=1e-12)),losses=int(np.sum(d<-1e-12)))

def bootstrap_contrast(maps,weights,repeats=10000,seed=9090):
    """maps=[{environment, arrays:[group seed values,...]}].

    Independent within-map resampling for each method; common outer map draws.
    Environments are fixed strata and are resampled separately.
    """
    rng=np.random.default_rng(seed); M=len(maps)
    if not M: return None
    inner=np.zeros((repeats,M))
    for j,record in enumerate(maps):
        for values,w in zip(record['arrays'],weights):
            x=np.array(values,float); idx=rng.integers(len(x),size=(repeats,len(x))); inner[:,j]+=w*x[idx].mean(axis=1)
    totals=np.zeros(repeats)
    for env in sorted(set(m['environment'] for m in maps)):
        ids=np.array([i for i,m in enumerate(maps) if m['environment']==env]); outer=rng.choice(ids,size=(repeats,len(ids)),replace=True)
        totals+=np.take_along_axis(inner,outer,axis=1).sum(axis=1)/M
    return [float(v) for v in np.quantile(totals,[.025,.975])]

def bootstrap_blocks(maps,weights,repeats=10000,seed=9090):
    if not maps: return None
    rng=np.random.default_rng(seed); inner=np.zeros((repeats,len(maps)))
    for j,record in enumerate(maps):
        for x,w in zip(record['arrays'],weights):
            x=np.array(x,float); inner[:,j]+=w*x[rng.integers(len(x),size=(repeats,len(x)))].mean(axis=1)
    blocks=sorted(set(m['block'] for m in maps)); sums=[]; counts=[]
    for block in blocks:
        ids=[i for i,m in enumerate(maps) if m['block']==block]; sums.append(inner[:,ids].sum(axis=1)); counts.append(len(ids))
    sums=np.array(sums).T; counts=np.array(counts); draw=rng.integers(len(blocks),size=(repeats,len(blocks)))
    distribution=np.take_along_axis(sums,draw,axis=1).sum(axis=1)/counts[draw].sum(axis=1)
    return [float(v) for v in np.quantile(distribution,[.025,.975])]

def block_evidence(differences,blocks):
    values=[float(np.mean([d for d,b in zip(differences,blocks) if b==block])) for block in sorted(set(blocks))]; active=np.array(values); active=active[np.abs(active)>1e-12]
    return dict(blocks=len(values),block_mean_differences=values,**rank_test(values),sign_test_p=float(binomtest(int(np.sum(active>0)),len(active),.5).pvalue) if len(active) else 1.)

def adjust_block_family(comparisons):
    adjusted=holm([dict(p_raw=c['generator_block_test']['p_raw']) for c in comparisons]); signs=holm([dict(p_raw=c['generator_block_test']['sign_test_p']) for c in comparisons])
    for c,a,b in zip(comparisons,adjusted,signs):
        c['generator_block_p_holm']=a['p_holm']; c['generator_sign_p_holm']=b['p_holm']; ci=c['generator_block_ci95']; c['robust_significant_05']=bool(c['significant_holm_05'] and a['p_holm']<.05 and ci is not None and ci[0]*ci[1]>0)
    return comparisons

def values(entry,metric):
    if metric in ['hv','igd']: return entry['metrics'][metric]
    if metric=='cache_hit_rate': return entry['cache_hit_rate']
    return entry['summary'].get(metric)

def load_views(stage): return [read_json(p) for p in sorted((OUT/'statistics/map_views').glob(stage+'_*.json.gz'))]

def compare(views,left,right,metric,label_field='method',scope='all'):
    pairs=[]; differences=[]; relatives=[]; mids=[]
    sign=1 if metric=='hv' else -1
    for view in views:
        if scope!='all' and view['environment_type']!=scope: continue
        a=[values(e,metric) for e in view['entries'] if e['record'][label_field]==left]; b=[values(e,metric) for e in view['entries'] if e['record'][label_field]==right]
        a=[v for v in a if v is not None]; b=[v for v in b if v is not None]
        if not a or not b: continue
        diff=sign*(np.mean(a)-np.mean(b)); differences.append(float(diff)); baseline=np.mean(b); relatives.append(float(diff/abs(baseline)) if abs(baseline)>=1e-8 else None); mids.append(dict(map_id=view['map_id'],difference=float(diff),relative=relatives[-1],left_mean=float(np.mean(a)),right_mean=float(baseline),environment=view['environment_type'],block=view['map_seed']))
        pairs.append(dict(environment=view['environment_type'],block=view['map_seed'],arrays=[a,b]))
    return dict(left=left,right=right,metric=metric,scope=scope,maps=len(pairs),mean_absolute_improvement=float(np.mean(differences)) if pairs else None,median_absolute_improvement=float(np.median(differences)) if pairs else None,relative_improvement=describe(relatives),ci95=bootstrap_contrast(pairs,[sign,-sign]) if pairs else None,**rank_test(differences),map_differences=mids,generator_block_ci95=bootstrap_blocks(pairs,[sign,-sign]),generator_block_test=block_evidence(differences,[p['block'] for p in pairs]))

def main():
    views=load_views('formal')
    if len(views)!=40: raise ValueError('All 40 formal map views are required for final statistics')
    per_map=[]; aggregate=[]
    for view in views:
        for method in ['M1','M2','M3','M4','M5']:
            entries=[e for e in view['entries'] if e['record']['method']==method]
            row=dict(map_id=view['map_id'],environment=view['environment_type'],method=method,map_seed=view['map_seed'],metrics={m:describe([values(e,m) for e in entries]) for m in METRICS},failed_runs=sum(e['summary']['status']!='success' for e in entries))
            # Per-map bootstrap describes within-map seed uncertainty; deterministic n=1 gets no fabricated CI.
            for metric in METRICS:
                x=[values(e,metric) for e in entries if values(e,metric) is not None]
                row['metrics'][metric]['ci95']=bootstrap_contrast([dict(environment=view['environment_type'],arrays=[x])],[1.]) if len(x)>1 else None
            per_map.append(row)
    for scope in ['all','Simple','Urban','Dense','Complex Wind']:
        selected=[v for v in views if scope=='all' or v['environment_type']==scope]
        for method in ['M1','M2','M3','M4','M5']:
            summary=dict(scope=scope,method=method,map_count=len(selected),unit='map means; within-map seed variation is not independent map replication',metrics={})
            for metric in METRICS:
                maps=[]; means=[]
                for v in selected:
                    x=[values(e,metric) for e in v['entries'] if e['record']['method']==method and values(e,metric) is not None]
                    if x: means.append(float(np.mean(x))); maps.append(dict(environment=v['environment_type'],arrays=[x]))
                summary['metrics'][metric]=dict(**describe(means),ci95=bootstrap_contrast(maps,[1.]) if maps else None)
            aggregate.append(summary)
    primary=holm([compare(views,'M5','M4',m) for m in ['hv','igd']]); supplement=holm([compare(views,'M5','M3',m) for m in ['hv','igd']]); exploratory=holm([compare(views,'M5','M4',m,scope=env) for env in ['Simple','Urban','Dense','Complex Wind'] for m in ['hv','igd']])
    primary=adjust_block_family(primary); supplement=adjust_block_family(supplement); exploratory=adjust_block_family(exploratory)
    write_json(OUT/'statistics/descriptive.json',dict(per_map=per_map,aggregates=aggregate)); write_json(OUT/'statistics/comparisons.json',dict(primary=primary,supplementary=supplement,environment_exploratory=exploratory,bootstrap_replicates=10000,bootstrap_seed=9090))
    ab=load_views('ablation')
    if len(ab)!=12: raise ValueError('All 12 ablation maps required')
    flags=[(0,0,0),(1,0,0),(0,1,0),(0,0,1),(1,1,0),(1,0,1),(0,1,1),(1,1,1)]; effects=[]
    for metric in ['hv','igd']:
        family=[]
        for k in [1,2,3]:
            for bits in itertools.combinations(range(3),k):
                weights=[np.prod([2*f[b]-1 for b in bits])*(2**k)/8 for f in flags]; groups=[]; d=[]
                for v in ab:
                    arrays=[[e['metrics'][metric] for e in v['entries'] if e['record']['label']==f'A{i}' and e['metrics'][metric] is not None] for i in range(8)]
                    if not all(arrays): continue
                    d.append(float(sum(w*np.mean(x) for w,x in zip(weights,arrays)))); groups.append(dict(environment=v['environment_type'],block=v['map_seed'],arrays=arrays))
                family.append(dict(metric=metric,mechanism=':'.join(['heuristic','local','smoothing'][b] for b in bits),effect_order=k,mean_effect=float(np.mean(d)),ci95=bootstrap_contrast(groups,weights),maps=len(groups),**rank_test(d),map_effects=d,generator_block_ci95=bootstrap_blocks(groups,weights),generator_block_test=block_evidence(d,[g['block'] for g in groups])))
        family=holm(family); family=adjust_block_family(family); effects+=family
    matched=holm([compare(ab,a,b,m,label_field='label') for a,b in [('A4','A0'),('A7','A3'),('A3','A0'),('A7','A4')] for m in ['hv','igd']])
    matched=adjust_block_family(matched)
    write_json(OUT/'statistics/factorial.json',dict(effects=effects,matched_controls=matched))
    print('Statistics completed: 40 maps; 12 factorial maps; map-level inference',flush=True)
if __name__=='__main__': main()
