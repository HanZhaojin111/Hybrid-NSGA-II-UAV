"""Controlled local Phase4 snapshot / Phase5 browser comparison."""
import os,sys,zipfile,subprocess,time,urllib.request,json
from pathlib import Path
from backend.optimization.artifacts import ROOT,file_hash

def main():
    folder=ROOT/'results/phase5/performance/phase4_snapshot';folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(ROOT/'snapshots/phase4_20261213.zip') as z:
        for name in z.namelist():
            if not (folder/name).resolve().is_relative_to(folder.resolve()):raise ValueError('Unsafe archive')
        z.extractall(folder)
    # Snapshot paths are relative to its project root.
    env=dict(os.environ,PYTHONPATH=str(ROOT/'.vendor'))
    with (ROOT/'results/phase5/logs/baseline-server.log').open('w') as log:
        p=subprocess.Popen([sys.executable,'-c',"import uvicorn;uvicorn.run('backend.api.webapp:app',host='127.0.0.1',port=8002)"],cwd=folder,env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen('http://127.0.0.1:8002/api/health',timeout=2) as r:assert json.load(r)['version']=='4.0.0'
                    break
                except OSError:time.sleep(.2)
            for port,label in [(8002,'controlled_before'),(8000,'controlled_after')]:
                subprocess.run(['node','e2e/runtime_benchmark_phase5.mjs',f'http://127.0.0.1:{port}',f'../results/phase5/performance/{label}.json'],cwd=ROOT/'frontend',check=True)
        finally:p.terminate();p.wait(15)
    def sizes(root):
        values=list(root.rglob('*'));return dict(total_bytes=sum(p.stat().st_size for p in values if p.is_file()),js_bytes=sum(p.stat().st_size for p in values if p.suffix=='.js'),files=sum(p.is_file() for p in values))
    (ROOT/'results/phase5/performance/bundle_sizes.json').write_text(json.dumps(dict(before=sizes(folder/'frontend/dist'),after=sizes(ROOT/'frontend/dist')),indent=2))
if __name__=='__main__':main()
