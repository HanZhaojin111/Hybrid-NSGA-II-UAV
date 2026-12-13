from backend.api.web_storage import write_json
"""Read-only scientific adapter and independently stored user environments."""
import csv,io,math
from functools import lru_cache
import numpy as np
from scipy.ndimage import distance_transform_edt
from backend.optimization.artifacts import ROOT,OUT,read_json,digest
from backend.environment.city import City
from backend.environment.identity import model_key
from backend.api.validation import validate_environment
from backend.api.web_models import CustomEnvironment
from backend.algorithms.astar import search

WEB=ROOT/'results/web_runs'
for name in ['environments','jobs','cache','logs']: (WEB/name).mkdir(parents=True,exist_ok=True)

@lru_cache(maxsize=1)
def manifest(): return read_json(OUT/'manifest.json')
@lru_cache(maxsize=1)
def environment_list():
    return [dict(id=mid,environment=s['environment'],seed=s['map_seed'],tasks=s['tasks'] or {'Simple':5,'Urban':10,'Dense':15,'Complex Wind':20}[s['environment']],source='historical_experiment') for mid,s in manifest()['maps'].items() if s['stage']=='formal']

def get_environment(eid):
    if eid in {e['id'] for e in environment_list()}: return read_json(OUT/'raw_data/web_maps'/(eid+'.json.gz'))
    p=WEB/'environments'/(eid+'.json')
    if not p.exists(): raise KeyError('Unknown environment')
    return read_json(p)['environment']

def city_from_environment(e):
    return City(np.array(e['safety_occupancy'],bool),np.array(e['risk_field'],float),np.array(e['wind_field'],float),np.array([e['base']]+e['targets'])/e['grid_resolution'],np.array(e['hard_occupancy'],bool),dict(clearance_m=e['safety_distance'],name='Web',cell_m=e['grid_resolution']),cell=e['grid_resolution'],battery=e['battery_capacity'])

def make_custom(spec:CustomEnvironment,connectivity=True,validate_points=True):
    s=spec.model_dump(); h,w,cell=spec.height,spec.width,spec.cell; yy,xx=np.mgrid[:h,:w]; x=xx*cell; y=yy*cell
    raw=np.array(spec.hard_occupancy,bool) if spec.hard_occupancy is not None else np.zeros((h,w),bool)
    for b in spec.obstacles:
        raw|=(x+cell/2>=b.x)&(x-cell/2<=b.x+b.width)&(y+cell/2>=b.y)&(y-cell/2<=b.y+b.height)
    for z in spec.no_fly: raw|=(x-z.x)**2+(y-z.y)**2<=z.radius**2
    # The custom domain boundary is a hard occupied wall. This also gives a
    # meaningful finite obstacle clearance in otherwise empty environments.
    raw[[0,-1],:]=True;raw[:,[0,-1]]=True
    blocked=distance_transform_edt(~raw)*cell<spec.safety_distance+cell/np.sqrt(2) if raw.any() else raw.copy()
    blocked[[0,-1],:]=True; blocked[:,[0,-1]]=True
    wind=np.array(spec.wind_field,float) if spec.wind_field is not None else np.broadcast_to([spec.wind_speed*math.cos(math.radians(spec.wind_direction)),spec.wind_speed*math.sin(math.radians(spec.wind_direction))],(h,w,2)).copy()
    risk=np.array(spec.risk_field,float) if spec.risk_field is not None else np.full((h,w),.02)
    for z in spec.risk_zones: risk+=z.strength*np.exp(-((x-z.x)**2+(y-z.y)**2)/z.radius**2)
    risk*=spec.risk_strength
    city=City(blocked,risk,wind,np.array([spec.base]+spec.targets,float)/cell,raw,dict(clearance_m=spec.safety_distance,name='Custom',cell_m=cell),cell=cell,battery=spec.battery_capacity)
    if validate_points: validate_environment(city)
    if connectivity:
        for target in city.points[1:]:
            search(city,city.points[0],target); search(city,target,city.points[0])
    eid='custom_'+model_key(city)[:24]
    e=dict(environment_id=eid,map_width=w,map_height=h,grid_resolution=cell,coordinate_system='XY metres, grid centres',base=list(spec.base),targets=[list(p) for p in spec.targets],obstacles=[dict(kind='rectangle',vertices_m=[[b.x,b.y],[b.x+b.width,b.y],[b.x+b.width,b.y+b.height],[b.x,b.y+b.height]]) for b in spec.obstacles],no_fly_zones=[dict(kind='circle',center_m=[z.x,z.y],radius_m=z.radius) for z in spec.no_fly],safety_distance=spec.safety_distance,wind_field=wind.tolist(),risk_field=risk.tolist(),hard_occupancy=raw.tolist(),safety_occupancy=blocked.tolist(),battery_capacity=spec.battery_capacity,model_hash=model_key(city))
    return e

def save_custom(spec):
    e=make_custom(spec); write_json(WEB/'environments'/(e['environment_id']+'.json'),dict(spec=spec.model_dump(),environment=e)); return e

def save_generated(city):
    spec=CustomEnvironment(width=city.raw.shape[1],height=city.raw.shape[0],cell=city.cell,base=tuple(city.points[0]*city.cell),targets=[tuple(p*city.cell) for p in city.points[1:]],hard_occupancy=city.raw.tolist(),wind_field=city.wind.tolist(),risk_field=city.risk.tolist(),battery_capacity=city.battery,safety_distance=city.config['clearance_m'])
    # Web custom domains have hard boundary walls. Sample generated endpoints
    # AFTER that Web-only buffer rule, rather than moving explicit user points.
    from scipy.ndimage import label
    preview=make_custom(spec,connectivity=False,validate_points=False);labels,_=label(~np.array(preview['safety_occupancy'],bool));ids,counts=np.unique(labels[labels>0],return_counts=True)
    if not len(ids):raise ValueError('No free generated component')
    yy,xx=np.where(labels==ids[np.argmax(counts)])
    if len(xx)<len(city.points):raise ValueError('Not enough free cells for requested generated tasks')
    rng=np.random.default_rng([city.config['seed'],5001]);chosen=rng.choice(len(xx),len(city.points),replace=False);points=np.c_[xx[chosen],yy[chosen]]*city.cell
    spec=spec.model_copy(update=dict(base=tuple(points[0]),targets=[tuple(p) for p in points[1:]]))
    return save_custom(spec)

def read_table(prefix):
    p=next((OUT/'tables').glob(prefix+'*.csv'))
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

@lru_cache(maxsize=1)
def ablation_rows():
    rows=read_table('Table07');views=[read_json(p) for p in (OUT/'statistics/map_views').glob('ablation_*.json.gz')]
    for r in rows:
        means=[float(np.mean([e['summary']['optimization_seconds'] for e in v['entries'] if e['record']['label']==r['combination']])) for v in views if r['environment']=='all' or v['environment_type']==r['environment']]
        r['optimization_seconds_mean']=float(np.mean(means));r['optimization_seconds_sd_maps']=float(np.std(means,ddof=1))
    return rows

@lru_cache(maxsize=1)
def summary():
    audit=read_json(OUT/'audit/delivery_check.json'); comp=read_json(OUT/'statistics/comparisons.json'); improvements=[]
    for c in comp['primary']+comp['supplementary']:
        baseline=float(np.mean([v['right_mean'] for v in c['map_differences']]))
        improvements.append(dict(comparison=c['left']+' vs '+c['right'],metric=c['metric'],percent=100*c['mean_absolute_improvement']/baseline,absolute=c['mean_absolute_improvement'],ci=c['generator_block_ci95'],p_holm=c['generator_block_p_holm'],effect=c['generator_block_test']['rank_biserial'],wins=c['wins'],ties=c['ties'],losses=c['losses']))
    import xml.etree.ElementTree as ET
    xml=ET.parse(OUT/'logs/pytest.xml').getroot();suites=[xml] if xml.tag=='testsuite' else xml.findall('testsuite')
    counts={k:sum(int(s.attrib.get(k,0)) for s in suites) for k in ['tests','failures','errors','skipped']};counts['passed']=counts['tests']-counts['failures']-counts['errors']-counts['skipped']
    return dict(version='5.0.0',algorithm_version=manifest()['protocol']['algorithm'],generated_date=manifest()['protocol']['created'],data_source='historical_experiment',audit=audit,research_tests=counts,improvements=improvements,benchmark=read_table('Table03'),protocol=manifest()['protocol'])

def demo_list():
    return [dict(id=p.name.removesuffix('.json.gz'),name=n) for p,n in zip(sorted((OUT/'demo_data').glob('*.json.gz')),['基础多目标巡检','密集城市障碍','风场与能耗','安全风险权衡'])]

@lru_cache(maxsize=4)
def demo(sid):
    if sid not in {d['id'] for d in demo_list()}: raise KeyError('Unknown demo')
    d=read_json(OUT/'demo_data'/(sid+'.json.gz')); details={v['solution']['solution_id']:v for v in d['recommended_solutions'].values()}
    mid=d['environment']['environment_id'];view=read_json(OUT/'statistics/map_views'/('formal_'+mid+'.json.gz'))
    sources={s['solution_id']:manifest()['jobs'][s['source_job_id']]['config']['method'] for s in view['reference_solutions']}
    for solution in d['pareto_solutions']:solution['source_algorithm']=sources[solution['solution_id']]
    return dict(environment=d['environment'],archive=dict(pareto_solutions=d['pareto_solutions'],recommended_solutions={k:v['solution']['solution_id'] for k,v in d['recommended_solutions'].items()},details=details,data_source=d['data_source'],is_realtime=False,convergence_by_job=d['convergence_by_job']))
