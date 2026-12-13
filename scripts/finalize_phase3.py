"""Finish derived artifacts; no repeated completed optimization jobs."""
import sys,subprocess
from backend.optimization.artifacts import ROOT,OUT,read_json

def run(module,args=()):
    log=OUT/'logs'/(module+'_finalize.log')
    with log.open('w',encoding='utf-8') as f: result=subprocess.run([sys.executable,'-m','scripts.'+module,*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
    result.check_returncode(); print(module,'passed',flush=True)
def main():
    run('run_phase3',['status']); status=read_json(OUT/'logs/status.json')
    if status['pending'] or status['invalid']: raise ValueError('Formal computation incomplete')
    run('repair_baseline_timing_phase3'); run('analyze_phase3',['--workers','8']); run('statistics_phase3'); run('robust_errors_phase3'); run('export_phase3'); run('tables_phase3'); run('plot_phase3')
    with (OUT/'logs/pytest.txt').open('w',encoding='utf-8') as f: result=subprocess.run([sys.executable,'-m','pytest','-q','--junitxml=results/phase3/logs/pytest.xml'],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
    result.check_returncode(); run('report_phase3'); run('verify_delivery_phase3'); run('report_phase3')
if __name__=='__main__': main()
