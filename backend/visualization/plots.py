import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go
from pathlib import Path

COLORS=['#767676','#42949E','#9A4D8E','#B64342','#0F4D92']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.right':False,'axes.spines.top':False,'legend.frameon':False,'pdf.fonttype':42,'savefig.facecolor':'white'})

def save(fig,folder,name):
    fig.tight_layout(); fig.savefig(folder/f'{name}.png',dpi=300); fig.savefig(folder/f'{name}.pdf'); plt.close(fig)

def environment(city,folder):
    fig,axs=plt.subplots(1,4,figsize=(17,4)); size=city.blocked.shape[0]; y,x=np.mgrid[:size,:size]
    for ax in axs:
        ax.set_aspect('equal'); ax.set_xlabel('x (grid; 10 m/cell)'); ax.set_ylabel('y (grid)')
    axs[0].imshow(city.raw,origin='lower',cmap='Greys'); axs[0].scatter(*city.points[1:].T,c='#B64342',s=20); axs[0].scatter(*city.points[0],marker='*',s=90,c='#0F4D92')
    for i,p in enumerate(city.points): axs[0].annotate(str(i),p,fontsize=7)
    axs[0].set_title('Buildings, no-fly zone, tasks')
    axs[1].imshow(city.blocked,origin='lower',cmap='Greys'); axs[1].set_title('Conservative safety buffer')
    axs[2].quiver(x[::3,::3],y[::3,::3],city.wind[::3,::3,0],city.wind[::3,::3,1]); axs[2].set_title('Wind (m/s)')
    im=axs[3].imshow(city.risk,origin='lower',cmap='magma'); fig.colorbar(im,ax=axs[3],shrink=.7); axs[3].set_title('Risk proxy (dimensionless)')
    save(fig,folder,city.config['name'].replace(' ','_')+'_environment')

def results(city,runs,folder):
    name=city.config['name']; fig,axs=plt.subplots(1,3,figsize=(15,4)); interactive=go.Figure(); fig3=plt.figure(figsize=(7,6)); ax3=fig3.add_subplot(projection='3d')
    labels=['Distance (m)','Energy (Wh)','Risk integral (m)']
    for idx,method in enumerate(['M1','M2','M3','M4','M5']):
        solutions=[s for r in runs if r['method']==method for s in r['solutions']]
        if not solutions: continue
        F=np.array([s['f'] for s in solutions])
        for ax,(a,b) in zip(axs,[(0,1),(0,2),(1,2)]): ax.scatter(F[:,a],F[:,b],s=18,c=COLORS[idx],label=method,alpha=.7); ax.set_xlabel(labels[a]); ax.set_ylabel(labels[b])
        ax3.scatter(*F.T,c=COLORS[idx],label=method,s=15)
        interactive.add_trace(go.Scatter3d(x=F[:,0],y=F[:,1],z=F[:,2],mode='markers',name=method))
    axs[0].legend(); save(fig,folder,name+'_pareto'); ax3.set_xlabel(labels[0]); ax3.set_ylabel(labels[1]); ax3.set_zlabel(labels[2]); ax3.legend(); save(fig3,folder,name+'_pareto3d')
    interactive.update_layout(scene=dict(xaxis_title=labels[0],yaxis_title=labels[1],zaxis_title=labels[2])); interactive.write_html(folder/(name+'_pareto3d.html'),include_plotlyjs=True)
    from backend.optimization.pareto import archive
    pool=archive([s for r in runs for s in r['solutions']])
    if not pool: return {}
    F=np.array([s['f'] for s in pool]); normalized=(F-F.min(0))/np.maximum(np.ptp(F,axis=0),1e-9)
    choices=list(np.argmin(F,axis=0))+[int(np.argmin(np.linalg.norm(normalized,axis=1)))]; recommendations={}
    fig,axs=plt.subplots(1,4,figsize=(16,4))
    for ax,title,i in zip(axs,['Distance','Energy','Risk','Compromise'],choices):
        s=pool[i]; recommendations[title]=s; p=np.array(s['path']); ax.imshow(city.blocked,origin='lower',cmap='Greys'); ax.plot(*p.T,c='#0F4D92',lw=1.3); ax.scatter(*city.points[1:].T,c='#B64342',s=15); ax.scatter(*city.points[0],marker='*',c='orange',s=80); ax.set_title(title); ax.set_xlabel('x (grid)'); ax.set_ylabel('y (grid)')
    save(fig,folder,name+'_recommended_routes'); return recommendations
