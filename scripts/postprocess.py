"""Additional plots and exact-reference metrics from completed serialized runs."""
import json
import numpy as np
import matplotlib.pyplot as plt
from scripts.run_phase1 import ROOT,dump
from backend.optimization.metrics import indicators
from backend.visualization.plots import save,COLORS

def main():
    for name in ['Simple','Urban']:
        runs=json.loads((ROOT/'results/raw_data'/f'{name}_runs.json').read_text(encoding='utf-8'))
        fig,ax=plt.subplots(figsize=(7,4))
        for method,color in [('M4',COLORS[3]),('M5',COLORS[4])]:
            for r in [r for r in runs if r['method']==method]:
                h=r['history']; ax.plot([v['evaluations'] for v in h],[v['archive_size'] for v in h],c=color,alpha=.7,label=method if r['seed']==0 else None)
        ax.set_xlabel('Full-route objective evaluations'); ax.set_ylabel('Feasible nondominated archive size'); ax.legend(); save(fig,ROOT/'results/figures',name+'_archive_history')
    p=ROOT/'results/raw_data/exact_reference.json'; data=json.loads(p.read_text(encoding='utf-8'))
    F=np.array([s['f'] for s in data['solutions']]); lo=F.min(0); span=np.maximum(np.ptp(F,axis=0),1e-9)
    data['approximate_indicators']=indicators(data['approximate']['solutions'],F,lo,span)
    data['reference_source']='exact enumeration of all task permutations and unsmoothed candidate choices'
    data['normalization']={'lo':lo.tolist(),'span':span.tolist(),'reference':[1.1]*3}
    dump(p,data)
if __name__=='__main__': main()
