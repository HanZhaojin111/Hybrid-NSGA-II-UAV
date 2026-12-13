"""Phase 3 preflight; rerun old audits without overwriting Phase 2 artifacts."""
import sys,subprocess
from pathlib import Path
from scripts.audit_phase2 import ROOT,dump
OUT=ROOT/'results/phase3'
def main():
 for d in ['audit/preflight/physics/audit','audit/preflight/physics/benchmarks','logs','formal_benchmark','ablation','scalability','robustness','statistics','figures','tables','raw_data','demo_data','api_examples']: (OUT/d).mkdir(parents=True,exist_ok=True)
 result=subprocess.run([sys.executable,'-m','pytest','-q','--junitxml=results/phase3/logs/pytest_preflight.xml'],cwd=ROOT,capture_output=True,text=True)
 (OUT/'logs/pytest_preflight.txt').write_text(result.stdout+result.stderr,encoding='utf-8'); result.check_returncode()
 import scripts.audit_phase2 as physics
 physics.OUT=OUT/'audit/preflight/physics'
 if not (physics.OUT/'benchmarks/performance.json').exists(): physics.run()
 import scripts.verify_phase2 as previous
 previous.OUT=ROOT/'results/phase2'
 original=previous.OUT
 previous.dump=lambda path,value:dump(OUT/'audit/preflight/phase2_recheck'/Path(path).relative_to(original),value)
 sys.argv=[sys.argv[0],'--workers','8']; previous.main()
 dump(OUT/'audit/preflight_passed.json',dict(passed=True,core_tests=True,physics_and_exact=True,phase2_paths_rechecked=True))
if __name__=='__main__': main()
