"""Offline startup integrity: frozen core and packaged/research evidence."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    frozen=json.loads((ROOT/'configs/phase3_frozen.json').read_text(encoding='utf-8'));files=dict(frozen['source']['files'])
    package=ROOT/'RELEASE_MANIFEST.json';snapshot=ROOT/'snapshots/phase3_manifest.json'
    if package.exists():files.update(json.loads(package.read_text(encoding='utf-8'))['files'])
    elif snapshot.exists():files.update({p:h for p,h in json.loads(snapshot.read_text(encoding='utf-8'))['files'].items() if p.startswith(('results/phase1/','results/phase2/','results/phase3/'))})
    errors=[p for p,h in files.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
    report=dict(passed=not errors,checked=len(files),errors=errors);out=ROOT/'results/phase5/audit/demo_start_integrity.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    if errors:raise RuntimeError('Data integrity check failed: '+', '.join(errors[:5]))
    print('Offline integrity checked:',len(files),'files')
if __name__=='__main__':main()
