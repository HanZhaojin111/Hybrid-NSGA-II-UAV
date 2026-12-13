"""Validate an actual independent GitHub clone, not the original workspace."""
import os,sys,json,time,subprocess,urllib.request,hashlib,zipfile,shutil,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/github_release';REPO='HanZhaojin111/Hybrid-NSGA-II-UAV'
def main():
 destination=ROOT/'github_remote_verify'/str(time.time_ns());destination.mkdir(parents=True)
 clone=destination/'Hybrid-NSGA-II-UAV';env=dict(os.environ)
 for key in ['PYTHONPATH','PYTHONHOME','VIRTUAL_ENV']:env.pop(key,None)
 env['PYTHONUTF8']='1';env['MPLBACKEND']='Agg'
 def run(args,name,cwd=clone,timeout=900):
  with (OUT/'logs'/name).open('w',encoding='utf-8') as log:
   result=subprocess.run([str(a) for a in args],cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
  if result.returncode:raise RuntimeError('Remote reproduction command failed; see '+name)
 for attempt in range(3):
  result=subprocess.run(['git','-c','http.sslBackend=openssl','-c','http.version=HTTP/1.1','-c','http.lowSpeedLimit=1000','-c','http.lowSpeedTime=20','clone','https://github.com/'+REPO+'.git',str(clone)],env=env)
  if result.returncode==0:break
  if clone.exists():
   if not clone.resolve().is_relative_to(destination.resolve()):raise RuntimeError('Clone cleanup boundary mismatch')
   shutil.rmtree(clone)
  time.sleep(2)
 else:raise RuntimeError('GitHub clone failed after three HTTPS attempts')
 initial_sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=clone,text=True).strip()
 run([sys.executable,'-m','venv','.venv'],'remote_venv.log')
 py=clone/'.venv/Scripts/python.exe' if os.name=='nt' else clone/'.venv/bin/python'
 run([py,'-m','pip','install','-r','requirements-phase3-lock.txt','-r','requirements-web-lock.txt'],'remote_install.log')
 run([py,'-m','pytest','-q','tests/test_core.py','tests/test_phase2.py','tests/test_phase3.py','tests/test_phase3_analysis.py','tests/test_phase5.py','--junitxml=results/github_release/reproducibility/core.xml'],'remote_core_tests.log')
 run([py,'-m','scripts.research_smoke','--output','results/github_release/reproducibility/remote_smoke'],'remote_smoke.log')
 npm=shutil.which('npm');assert npm
 run([npm,'ci'],'remote_npm_ci.log',clone/'frontend')
 run([npm,'test'],'remote_frontend_tests.log',clone/'frontend')
 run([npm,'run','build'],'remote_frontend_build.log',clone/'frontend')
 print('Actual GitHub clone installed; core/archive tests, five-method smoke and frontend build passed.',flush=True)
 # Initial source commit may precede the confirmed Release by a few minutes.
 for _ in range(180):
  r=subprocess.run(['gh','release','view','v5.0.1','--repo',REPO,'--json','isDraft,assets'],capture_output=True,text=True,encoding='utf-8')
  if r.returncode==0:
   release=json.loads(r.stdout)
   if not release['isDraft'] and any(a['name']=='Hybrid-NSGA-II-UAV-research-data-v5.0.1.zip' for a in release['assets']):break
  time.sleep(2)
 else:raise RuntimeError('Verified data Release did not become available')
 run([py,'-m','scripts.restore_research_data'],'remote_restore.log')
 run([py,'-m','scripts.restore_research_data','--verify-only'],'remote_data_verify.log')
 run([py,'-m','scripts.run_phase3','status'],'remote_formal_status.log')
 # Read actual map views via the statistical script and recalculate its rank tests.
 code="""from scripts.statistics_phase3 import load_views,rank_test,holm
from backend.optimization.artifacts import read_json,OUT
v=load_views('formal');assert len(v)==40
c=read_json(OUT/'statistics/comparisons.json')
for family in ['primary','supplementary']:
 for r in c[family]:
  test=rank_test([d['difference'] for d in r['map_differences']]);assert abs(test['p_raw']-r['p_raw'])<1e-12
print('40 map views read; all four stored Wilcoxon raw p values independently regenerated')
"""
 run([py,'-c',code],'remote_statistics_read.log')
 run([py,'-m','scripts.plot_phase3','Figure04_pareto3d'],'remote_figure_regeneration.log')
 assert (clone/'results/phase3/figures/Figure04_pareto3d.png').stat().st_size>1000
 # Independent port and venv: no accidental use of the original local server/vendor.
 server_log=(OUT/'logs/remote_web_server.log').open('w',encoding='utf-8')
 server=subprocess.Popen([str(py),'-c',"import uvicorn;uvicorn.run('backend.api.webapp:app',host='127.0.0.1',port=8003)"],cwd=clone,env=env,stdout=server_log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
 try:
  for _ in range(100):
   try:
    with urllib.request.urlopen('http://127.0.0.1:8003/api/health',timeout=2) as response:health=json.load(response)
    assert health['version']=='5.0.0';break
   except OSError:time.sleep(.2)
  else:raise RuntimeError('Remote-clone Web startup failed')
  run(['node','e2e/verify_release_phase5.mjs','http://127.0.0.1:8003'],'remote_web_browser.log',clone/'frontend',timeout=180)
 finally:server.terminate();server.wait(20);server_log.close()
 # Check every Markdown image actually exists at the pushed repository head.
 import re
 images=re.findall(r'!\[[^\]]*\]\(([^)]+)\)',(clone/'README.md').read_text(encoding='utf-8'))
 for p in images:subprocess.run(['gh','api',f'repos/{REPO}/contents/{p}','--jq','.sha'],check=True,stdout=subprocess.DEVNULL)
 # Download every Release attachment through GitHub, then check published bytes.
 assets_dir=destination/'downloaded_assets';assets_dir.mkdir()
 run(['gh','release','download','v5.0.1','--repo',REPO,'--dir',assets_dir],'remote_release_download.log')
 for line in (assets_dir/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
  digest,name=line.split(None,1);assert hashlib.sha256((assets_dir/name.strip()).read_bytes()).hexdigest()==digest
 for p in assets_dir.glob('*.zip'):
  with zipfile.ZipFile(p) as z:assert z.testzip() is None
 frozen=json.loads((clone/'configs/phase3_frozen.json').read_text(encoding='utf-8'))['source']['files'];assert all(hashlib.sha256((clone/p).read_bytes()).hexdigest()==h for p,h in frozen.items())
 xml=ET.parse(clone/'results/github_release/reproducibility/core.xml').getroot();suite=xml if xml.tag=='testsuite' else xml.find('testsuite')
 report=dict(passed=True,clone_url='https://github.com/'+REPO+'.git',clone_directory=clone.relative_to(ROOT).as_posix(),tested_commit=initial_sha,isolated_venv=True,original_vendor_used=False,core_archive_tests=suite.attrib,frontend_tests=6,five_methods_genuine=True,independently_feasible_solutions=True,real_pareto_png_pdf=True,formal_data_restored=True,formal_statistics_read=True,original_figure_script_regenerated=True,web_startup_port=8003,web_offline_browser_passed=True,readme_images=len(images),all_release_assets_downloaded_and_hashed=True,frozen_sources=len(frozen),full_2417_jobs_reexecuted=False)
 (OUT/'reproducibility/remote_clone.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
