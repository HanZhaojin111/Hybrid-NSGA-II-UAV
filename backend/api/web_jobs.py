from backend.api.web_storage import write_json
"""Bounded process jobs, persistent records, real cancellation and restart recovery."""
import os,sys,uuid,time,subprocess,threading
from datetime import datetime,timezone
from backend.api.web_data import WEB,get_environment
from backend.optimization.artifacts import ROOT,read_json,digest

class JobManager:
    def __init__(self): self.timeout_seconds=max(1,min(600,int(os.environ.get('AEROOPT_JOB_TIMEOUT_SECONDS','600'))));self.active={}; self.lock=threading.RLock(); self.stop_event=threading.Event(); self.thread=None
    def path(self,jid):
        if len(jid)!=32 or any(c not in '0123456789abcdef' for c in jid): raise KeyError('Invalid job id')
        return WEB/'jobs'/jid
    def get(self,jid):
        p=self.path(jid)/'job.json'
        if not p.exists(): raise KeyError('Unknown job')
        j=read_json(p); progress=self.path(jid)/'progress.json'
        if progress.exists(): j['progress']=read_json(progress)
        if jid in self.active: j['elapsed_seconds']=time.monotonic()-self.active[jid][1]
        return j
    def history(self): return sorted([read_json(p) for p in (WEB/'jobs').glob('*/job.json')],key=lambda j:j['created_at'],reverse=True)
    def start(self):
        for j in self.history():
            if j['status'] in ['running','queued']: j.update(status='interrupted',error='服务重启，原进程已结束；可重新提交。');write_json(self.path(j['job_id'])/'job.json',j)
        self.stop_event.clear();self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start()
    def submit(self,request):
        with self.lock:
            jobs=self.history()
            if sum(j['status'] in ['queued','running'] for j in jobs)>=8: raise ValueError('QUEUE_FULL: 最多8个等待及运行作业')
            e=get_environment(request.environment_id); c=request.model_dump()
            if c['mode']=='formal': c.update(evaluation_budget=4000,population_size=64,crossover_probability=.7 if c['algorithm']=='M3' else .9,mutation_probability=.4)
            if c['mode']=='quick': c.update(evaluation_budget=min(c['evaluation_budget'],800),population_size=min(c['population_size'],64))
            options=dict(heuristic=c['algorithm']=='M5',local=c['algorithm']=='M5',smoothing=c['algorithm']=='M5',weighted=c['algorithm']=='M3',weighted_seeded=c['algorithm']=='M3',heuristic_ratio=.4,local_frequency=.1,crossover_probability=c['crossover_probability'],mutation_probability=c['mutation_probability'])
            key=digest(dict(environment_model_hash=e['model_hash'],request=c,options=options,algorithm_version='2.0.0',serializer_revision='phase4-telemetry-2'))
            jid=uuid.uuid4().hex; folder=self.path(jid); folder.mkdir()
            j=dict(job_id=jid,status='queued',created_at=datetime.now(timezone.utc).isoformat(),request=c,effective_options=options,cache_key=key,data_version='web-v4.1',data_source='live_computation',environment_model_hash=e['model_hash'])
            previous=next((p for p in jobs if p['cache_key']==key and p['status']=='completed'),None)
            if previous:
                r=read_json(self.path(previous['job_id'])/'result.json');r.update(job_id=jid,data_source='user_history_cache',is_realtime=False,cache_source_job_id=previous['job_id']);write_json(folder/'result.json',r);j.update(status='completed',cache_source_job_id=previous['job_id'],data_source='user_history_cache',pareto_size=len(r['pareto_solutions']),execution_time=r['execution_time'],feasible=r['feasible'],recommended_solutions=r['recommended_solutions'])
            write_json(folder/'job.json',j); return j
    def cancel(self,jid):
        with self.lock:
            j=self.get(jid)
            if j['status'] not in ['queued','running']: return j
            if jid in self.active:
                p,_,log=self.active.pop(jid);p.terminate();p.wait(timeout=10);log.close()
            j.update(status='cancelled',error='用户取消，计算进程已终止。');j.pop('progress',None);write_json(self.path(jid)/'job.json',j); return j
    def loop(self):
        while not self.stop_event.wait(.3):
            with self.lock:
                for jid,(p,start,log) in list(self.active.items()):
                    if time.monotonic()-start>self.timeout_seconds and p.poll() is None:
                        p.terminate();p.wait(10);write_json(self.path(jid)/'worker_done.json',dict(status='failed',error=f'超过{self.timeout_seconds}秒在线运行上限'))
                    if p.poll() is not None:
                        log.close(); j=self.get(jid); done=self.path(jid)/'worker_done.json';j.update(read_json(done) if done.exists() else dict(status='failed',error='计算进程异常退出')); j['worker_exit_code']=p.returncode;j.pop('progress',None)
                        if j['status'] in ['completed','infeasible']:
                            r=read_json(self.path(jid)/'result.json');j.update(pareto_size=len(r['pareto_solutions']),execution_time=r['execution_time'],feasible=r['feasible'],recommended_solutions=r['recommended_solutions'])
                        write_json(self.path(jid)/'job.json',j);del self.active[jid]
                for j in reversed(self.history()):
                    if len(self.active)>=2: break
                    if j['status']=='queued':
                        folder=self.path(j['job_id']); log=(folder/'process.log').open('w',encoding='utf-8'); env=dict(os.environ)
                        for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:env[key]='1'
                        p=subprocess.Popen([sys.executable,'-m','backend.api.web_worker',j['job_id']],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                        self.active[j['job_id']]=(p,time.monotonic(),log);j.update(status='running',pid=p.pid);write_json(folder/'job.json',j)
    def close(self):
        self.stop_event.set()
        if self.thread:self.thread.join(2)
        for jid in list(self.active):self.cancel(jid)

manager=JobManager()
