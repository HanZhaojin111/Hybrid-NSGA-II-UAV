"""Extract and run the actual ZIP in a fresh directory, without Node/CDNs."""
import os,sys,time,json,zipfile,subprocess,urllib.request,urllib.error
import psutil
from pathlib import Path
from backend.optimization.artifacts import ROOT,file_hash,read_json
from backend.api.web_storage import write_json

def main():
    package=ROOT/'release/AeroOpt-AI-5.0.0.zip';destination=ROOT/'release'/('clean_verify_'+str(time.time_ns()));destination.mkdir()
    with zipfile.ZipFile(package) as z:
        for name in z.namelist():
            p=(destination/name).resolve()
            if not p.is_relative_to(destination.resolve()):raise ValueError('Unsafe ZIP entry')
        z.extractall(destination)
    clean=destination/'AeroOpt-AI';manifest=read_json(clean/'RELEASE_MANIFEST.json')
    assert all(file_hash(clean/p)==sha for p,sha in manifest['files'].items())
    env=dict(os.environ,PYTHONPATH=str(ROOT/'.vendor'));log=(ROOT/'results/phase5/logs/release-server.log').open('w',encoding='utf-8')
    def call(path,data=None):
        q=urllib.request.Request('http://127.0.0.1:8001'+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(q,timeout=60) as r:return json.load(r)
    def launch(timeout):
        child_env=dict(env,AEROOPT_JOB_TIMEOUT_SECONDS=str(timeout))
        p=subprocess.Popen([sys.executable,'-c',"import uvicorn;uvicorn.run('backend.api.webapp:app',host='127.0.0.1',port=8001)"],cwd=clean,env=child_env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        for _ in range(100):
            try:
                if call('/api/health')['job_timeout_seconds']==timeout:return p
            except OSError:pass
            time.sleep(.2)
        p.terminate();p.wait();raise RuntimeError('Clean package server unavailable')
    def wait(j):
        for _ in range(300):
            j=call('/api/planning/jobs/'+j['job_id'])
            if j['status'] not in ['queued','running']:return j
            time.sleep(.2)
        raise RuntimeError('Job timeout')
    p=launch(600)
    try:
        with urllib.request.urlopen('http://127.0.0.1:8001',timeout=20) as response:assert response.status==200
        assert len(call('/api/demo/scenarios'))==4
        summary=call('/api/project/summary');assert summary['audit']['formal_maps']==40
        e=call('/api/environments/custom',dict(width=16,height=16,base=[20,20],targets=[[100,20],[100,100],[20,100]],safety_distance=0,wind_speed=1))
        j=wait(call('/api/planning/jobs',dict(environment_id=e['environment_id'],evaluation_budget=64,population_size=12,random_seed=719)))
        assert j['status']=='completed',j
        result=call('/api/planning/jobs/'+j['job_id']+'/result');assert result['feasible']
        subprocess.run(['node','e2e/verify_release_phase5.mjs'],cwd=ROOT/'frontend',check=True)
        pending=[]
        for i in range(8):pending.append(call('/api/planning/jobs',dict(environment_id=e['environment_id'],mode='formal',random_seed=80000+i)))
        try:call('/api/planning/jobs',dict(environment_id=e['environment_id'],mode='formal',random_seed=90000));raise AssertionError('Queue limit not enforced')
        except urllib.error.HTTPError as exc:assert exc.code==400
        time.sleep(.5)
        active=[v for v in call('/api/planning/history') if v['status']=='running']
        assert 1<=len(active)<=2
        worker_pids=[v['pid'] for v in active]
        assert all(psutil.pid_exists(pid) for pid in worker_pids)
        for item in pending:assert call('/api/planning/jobs/'+item['job_id']+'/cancel',{})['status']=='cancelled'
        assert all(not psutil.pid_exists(pid) for pid in worker_pids)
    finally:p.terminate();p.wait(15)
    p=launch(1)
    try:
        # The completed record survives the actual process restart.
        assert call('/api/planning/jobs/'+j['job_id'])['status']=='completed'
        timed=wait(call('/api/planning/jobs',dict(environment_id=e['environment_id'],mode='formal',random_seed=920001)))
        assert timed['status']=='failed' and '超过1秒' in timed['error'],timed
        assert not psutil.pid_exists(timed['pid'])
    finally:p.terminate();p.wait(15);log.close()
    report=dict(passed=True,package_sha256=file_hash(package),clean_directory=str(clean),port=8001,manifest_files_verified=len(manifest['files']),static_frontend=True,browser_webgl_formulas_offline=True,historical_demos=4,fresh_real_planning=True,max_concurrent=2,queue_limit=8,cancelled_worker_pids=worker_pids,worker_pid_exit_verified=True,real_timeout_seconds=1,history_survived_restart=True,dependencies='Preinstalled Python packages and browser test tools from current environment; no installation or Internet used',job_id=j['job_id'])
    write_json(ROOT/'results/phase5/audit/clean_release.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
