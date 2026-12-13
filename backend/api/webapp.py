"""Local-only HTTP application. Formal research files are read-only."""
import sys,time,json,csv,io,logging,html,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.vendor'))
from contextlib import asynccontextmanager
from fastapi import FastAPI,HTTPException,Request,Body
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse,FileResponse,Response,HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.api.web_models import PlanningRequest,CustomEnvironment,GenerateRequest
from backend.api.web_data import *
from backend.api.web_jobs import manager
from backend.environment.city import generate
from backend.api.contracts import DOCUMENT

LOG=ROOT/'results/phase5/logs';LOG.mkdir(parents=True,exist_ok=True)
logger=logging.getLogger('aeroopt.http');logger.setLevel(logging.INFO)
if not logger.handlers:logger.addHandler(logging.FileHandler(LOG/'http.jsonl',encoding='utf-8'))

@asynccontextmanager
async def lifespan(app):
    manager.start()
    yield
    manager.close()

app=FastAPI(title='AeroOpt AI',version='5.0.0',lifespan=lifespan,docs_url='/api/docs',redoc_url=None)
app.add_middleware(CORSMiddleware,allow_origins=['http://127.0.0.1:5173','http://localhost:5173'],allow_methods=['GET','POST','DELETE'],allow_headers=['Content-Type'])

@app.middleware('http')
async def limits_and_log(request:Request,call_next):
    start=time.perf_counter()
    # Count actual streamed bytes too; Content-Length alone is not sufficient.
    if request.method in ['POST','PUT','PATCH']:
        body=bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body)>(20_000_000 if request.url.path in ['/api/imports/validate','/api/reports/render'] else 2_000_000):return JSONResponse(dict(error=dict(code='PAYLOAD_TOO_LARGE',message='JSON请求超过当前端点体积限制（环境2MB，规划档案20MB）')),413)
        request._body=bytes(body)
    response=await call_next(request)
    logger.info(json.dumps(dict(method=request.method,path=request.url.path,status=response.status_code,milliseconds=round((time.perf_counter()-start)*1000,2)),ensure_ascii=False))
    response.headers['X-Content-Type-Options']='nosniff'
    return response

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):return JSONResponse(dict(error=dict(code='VALIDATION_ERROR',message=str(exc))),422)
@app.exception_handler(ValueError)
async def bad(request,exc):return JSONResponse(dict(error=dict(code=str(exc).split(':')[0],message=str(exc))),400)
@app.exception_handler(KeyError)
async def missing(request,exc):return JSONResponse(dict(error=dict(code='NOT_FOUND',message=str(exc))),404)
@app.exception_handler(HTTPException)
async def http_error(request,exc):return JSONResponse(dict(error=dict(code=str(exc.status_code),message=str(exc.detail))),exc.status_code)

@app.get('/api/health')
def health():return dict(status='ok',version='5.0.0',max_concurrent_jobs=2,queue_limit=8,job_timeout_seconds=manager.timeout_seconds,research_read_only=True)
@app.get('/api/project/summary')
@app.get('/api/experiments/summary')
def project_summary():return summary()
@app.get('/api/environments')
def environments():return environment_list()+[dict(id=p.stem,environment='Custom',source='user_environment') for p in (WEB/'environments').glob('*.json')]
@app.post('/api/environments/validate')
def validate(spec:CustomEnvironment):return dict(valid=True,environment=make_custom(spec))
@app.post('/api/environments/preview')
def preview(spec:CustomEnvironment):return make_custom(spec,connectivity=False,validate_points=False)
@app.post('/api/environments/custom')
def custom(spec:CustomEnvironment):return save_custom(spec)
@app.post('/api/environments/generate')
def generated(req:GenerateRequest):return save_generated(generate(req.environment,req.seed,tasks=req.tasks))
@app.get('/api/environments/{eid}')
def environment(eid:str):
    if not eid.replace('_','').replace('-','').isalnum():raise KeyError('Invalid id')
    return get_environment(eid)
@app.get('/api/environments/{eid}/archive')
def archive(eid:str):
    if eid not in {e['id'] for e in environment_list()}:raise KeyError('No formal archive for this environment')
    a=read_json(OUT/'raw_data/web_maps'/(eid+'_archive.json.gz'));v=read_json(OUT/'statistics/map_views'/('formal_'+eid+'.json.gz'))
    sources={s['solution_id']:manifest()['jobs'][s['source_job_id']]['config']['method'] for s in v['reference_solutions']}
    for s in a['pareto_solutions']:s['source_algorithm']=sources[s['solution_id']]
    a['details']={a['recommended_solutions'][name]:d for name,d in a['recommendation_details'].items()};return a
@app.get('/api/environments/{eid}/solutions/{sid}')
def solution_detail(eid:str,sid:str):
    if eid not in {e['id'] for e in environment_list()} or len(sid)!=24:raise KeyError('Unknown formal solution')
    from backend.api.web_worker import detail
    from scripts.run_phase3 import load_map
    v=read_json(OUT/'statistics/map_views'/('formal_'+eid+'.json.gz'));s=next((s for s in v['reference_solutions'] if s['solution_id']==sid),None)
    method=None
    if s is None:
        from scripts.phase3_support import solution_id
        from scripts.run_phase3 import result_path
        entry=next((e for e in v['entries'] if any(a['solution_id']==sid for a in e['solutions'])),None)
        if entry:
            raw=read_json(result_path(entry['record']['job_id']))
            s=next((s for s in raw['result']['solutions'] if solution_id(eid,s)==sid),None)
            if s:s=dict(s,solution_id=sid);method=entry['record']['method']
    if s is None:raise KeyError('Unknown solution')
    c,lib,_=load_map(eid);return detail(c,s,lib,method or manifest()['jobs'][s['source_job_id']]['config']['method'])
@app.get('/api/environments/{eid}/comparison')
def algorithm_comparison(eid:str):
    if eid not in {e['id'] for e in environment_list()}:raise KeyError('Formal map required')
    from scripts.export_phase3 import planning_result
    v=read_json(OUT/'statistics/map_views'/('formal_'+eid+'.json.gz'));solutions={}
    for method in ['M1','M2','M3','M4','M5']:
        entry=next(e for e in v['entries'] if e['record']['method']==method and e['record']['seed']==(0 if method in ['M1','M2'] else 1000))
        r=planning_result(entry['record']['job_id'],v)
        for s in r['pareto_solutions']:
            sid=s['solution_id']
            if sid not in solutions:solutions[sid]=dict(s,source_algorithm=method,source_algorithms=[],source_scope='within_run_front')
            solutions[sid]['source_algorithms'].append(method)
    sols=list(solutions.values());F=np.array([[s['distance'],s['energy'],s['risk']] for s in sols]);nd=[i for i,f in enumerate(F) if not np.any(np.all(F<=f,axis=1)&np.any(F<f,axis=1))];G=F[nd];indices=[nd[int(i)] for i in np.argmin(G,axis=0)]+[nd[int(np.argmin(np.linalg.norm((G-G.min(0))/np.array(v['normalization']['span']),axis=1)))]]
    return dict(pareto_solutions=sols,recommended_solutions={k:sols[i]['solution_id'] for k,i in zip(['distance','energy','risk','compromise'],indices)},details={},normalization=v['normalization'],data_source='historical_algorithm_comparison',is_realtime=False,feasible=True,comparison_scope='五算法各自运行内非支配前沿；M1/M2一次，M3/M4/M5固定种子1000；不是合并非支配前沿。')
@app.get('/api/algorithms')
def algorithms():return [dict(id=k,name=v,deterministic=k in ['M1','M2']) for k,v in [('M1','Nearest Neighbor + Dijkstra'),('M2','Nearest Neighbor + A*'),('M3','Weighted GA + A*'),('M4','Standard NSGA-II + A*'),('M5','Hybrid A*-NSGA-II')]]
@app.post('/api/planning/jobs',status_code=202)
def submit(req:PlanningRequest):return manager.submit(req)
@app.get('/api/planning/history')
def history():return manager.history()
@app.get('/api/planning/jobs/{jid}')
def job(jid:str):return manager.get(jid)
@app.get('/api/planning/jobs/{jid}/result')
def result(jid:str):
    j=manager.get(jid)
    if j['status'] not in ['completed','infeasible']:raise HTTPException(409,'作业尚无可读取结果: '+j['status'])
    return read_json(manager.path(jid)/'result.json')
@app.post('/api/planning/jobs/{jid}/cancel')
def cancel(jid:str):return manager.cancel(jid)
@app.delete('/api/planning/jobs/{jid}')
def delete(jid:str):
    manager.cancel(jid);folder=manager.path(jid)
    assert folder.resolve().parent==(WEB/'jobs').resolve()
    shutil.rmtree(folder);return dict(deleted=jid)
@app.get('/api/demo/scenarios')
def demos():return demo_list()
@app.get('/api/demo/scenarios/{sid}')
def scenario(sid:str):return demo(sid)
@app.get('/api/experiments/benchmark')
def benchmark(environment:str='all'):
    d=read_json(OUT/'statistics/descriptive.json')
    return dict(quality=[r for r in read_table('Table03') if environment=='all' or r['environment']==environment],runtime=[r for r in read_table('Table05') if environment=='all' or r['environment']==environment],map_statistics=d.get('maps',d.get('per_map',[])),level='地图种子均值→环境汇总；同图参考尺度，仅用于成对比较')
@app.get('/api/experiments/ablation')
def ablation():return dict(rows=ablation_rows(),effects=read_json(OUT/'statistics/factorial.json'),matched=read_table('Supplement_representation'),note='12场景仅3个生成种子块；保留A5均值优于A7，机制块级检验未显著。')
@app.get('/api/experiments/scalability')
def scalability():return dict(rows=read_table('Table08'),budget=1000)
@app.get('/api/experiments/robustness')
def robustness():return dict(rows=read_table('Table09'),abnormal=read_json(OUT/'robustness/abnormal_inputs.json'))
@app.get('/api/experiments/statistics')
def statistics():return dict(comparisons=read_json(OUT/'statistics/comparisons.json'),rows=read_table('Table06'),improvements=summary()['improvements'])
@app.get('/api/experiments/convergence')
def convergence(map_id:str|None=None):
    mid=map_id or environment_list()[0]['id']
    if mid not in {e['id'] for e in environment_list()}:raise KeyError('Unknown formal map')
    v=read_json(OUT/'statistics/map_views'/('formal_'+mid+'.json.gz'))
    return dict(map_id=mid,histories=[dict(method=e['record']['method'],seed=e['record']['seed'],history=e['history']) for e in v['entries'] if e['record']['method'] in ['M3','M4','M5']],note='同一张地图、共同尺度，横轴逻辑评价；台阶显示最后实际记录状态。')

def export_files():
    files={}
    for folder in ['figures','tables']:
        for p in (OUT/folder).iterdir():
            if p.suffix in ['.png','.pdf','.csv','.md','.tex','.html']:files[folder+'__'+p.name]=p
    for name in ['FINAL_EXPERIMENT_PROTOCOL.md','FINAL_ALGORITHM.md','LIMITATIONS.md','STATISTICAL_ANALYSIS.md']:
        files['docs__'+name]=ROOT/'docs'/name
    return files
@app.get('/api/exports')
def exports():return [dict(id=k,name=p.name,category=k.split('__')[0],format=p.suffix[1:],size=p.stat().st_size,url='/api/exports/'+k) for k,p in export_files().items()]
@app.get('/api/exports/{key}')
def export(key:str,inline:bool=False):
    p=export_files().get(key)
    if p is None:raise KeyError('Export is not whitelisted')
    return FileResponse(p,filename=p.name,content_disposition_type='inline' if inline and p.suffix in ['.html','.pdf','.png'] else 'attachment')
@app.get('/api/planning/jobs/{jid}/export')
def job_export(jid:str,format:str='json',solution_id:str|None=None):
    r=result(jid);j=manager.get(jid);env=get_environment(j['request']['environment_id']);bundle=dict(environment=env,archive=r,job=j)
    if solution_id:
        if solution_id not in {s['solution_id'] for s in r['pareto_solutions']}:raise ValueError('Unknown report solution')
        bundle['selected_solution_id']=solution_id
    from backend.api.mission_archive import portable
    bundle=portable(bundle)
    if format=='json':return Response(json.dumps(bundle,ensure_ascii=False,allow_nan=False),media_type='application/json',headers={'Content-Disposition':f'attachment; filename="mission-{jid}.json"'})
    if format=='csv':
        out=io.StringIO();fields=['solution_id','distance','energy','risk','flight_time','min_clearance','remaining_battery','visit_order'];w=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(r['pareto_solutions']);return Response('\ufeff'+out.getvalue(),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="mission-{jid}.csv"'})
    if format=='html':
        from backend.api.mission_report import render_report
        return HTMLResponse(render_report(bundle))
    raise ValueError('Unsupported export format')

@app.get('/api/schema')
def schema():return DOCUMENT

@app.post('/api/imports/validate')
def import_bundle(bundle:dict=Body(...)):
    from backend.api.mission_archive import validate_portable
    return validate_portable(bundle)

@app.post('/api/reports/render',response_class=HTMLResponse)
def standalone_report(bundle:dict=Body(...)):
    from backend.api.mission_archive import validate_portable
    from backend.api.mission_report import render_report
    verified=validate_portable(bundle);verified['job']=bundle.get('job',{})
    selected=bundle.get('selected_solution_id')
    if selected:
        if selected not in {s['solution_id'] for s in verified['archive']['pareto_solutions']}:raise ValueError('Unknown report solution')
        verified['selected_solution_id']=selected
    return HTMLResponse(render_report(verified))

from backend.api.replanning import ReplanRequest
@app.post('/api/simulation/replan',status_code=202)
def replan(req:ReplanRequest):
    from backend.api.replanning import submit
    return submit(req)

DIST=ROOT/'frontend/dist'
if DIST.exists():app.mount('/',StaticFiles(directory=DIST,html=True),name='frontend')

def main():
    import uvicorn
    import os
    uvicorn.run('backend.api.webapp:app',host='127.0.0.1',port=8000,log_level='info',reload=os.environ.get('AEROOPT_DEV')=='1',reload_dirs=[str(ROOT/'backend')] if os.environ.get('AEROOPT_DEV')=='1' else None)
if __name__=='__main__':main()
