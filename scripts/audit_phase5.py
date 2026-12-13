"""Read-only historical checks and final delivery evidence."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
from backend.optimization.artifacts import ROOT,file_hash,read_json
from backend.api.web_storage import write_json

def main():
    previous=read_json(ROOT/'snapshots/phase3_manifest.json')
    files={p:h for p,h in previous['files'].items() if p not in ['README.md','PROJECT_STATE.md','.gitignore']}
    errors=[p for p,h in files.items() if not (ROOT/p).is_file() or file_hash(ROOT/p)!=h]
    phase4=read_json(ROOT/'snapshots/phase4_manifest.json')
    assert file_hash(ROOT/'snapshots'/phase4['file'])==phase4['sha256']
    assert file_hash(ROOT/'snapshots'/previous['file'])==previous['sha256']
    checkpoints=read_json(ROOT/'results/phase2/logs/checkpoint_manifest.json')['files']
    errors.extend('Checkpoint: '+p for p,h in checkpoints.items() if file_hash(ROOT/'results/phase2'/p)!=h)
    suites=ET.parse(ROOT/'results/phase5/tests/python.xml').getroot()
    if suites.tag!='testsuite':suites=suites.find('testsuite')
    browser=read_json(ROOT/'results/phase5/tests/browser.json')['stats']
    guard=read_json(ROOT/'results/phase5/tests/render-guard/browser.json')['stats']
    assert guard['expected']==3 and guard['unexpected']==0
    assert '6 passed' in (ROOT/'results/phase5/logs/frontend-unit-final.log').read_text(encoding='utf-8-sig')
    report=dict(frontend_unit_passed=6,additional_browser_regression=guard,passed=not errors and not int(suites.attrib['failures']) and not int(suites.attrib['errors']) and browser['unexpected']==0,protected_files=len(files),historical_checkpoint_files=len(checkpoints),errors=errors,phase3_snapshot_sha256=previous['sha256'],phase4_snapshot_sha256=phase4['sha256'],phase4_snapshot_files=len(phase4['files']),python=suites.attrib,browser=browser)
    write_json(ROOT/'results/phase5/audit/integrity.json',report)
    changes=[]
    for root in ['backend','frontend/src','frontend/e2e','scripts','docs']:
        for p in (ROOT/root).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:
                rel=p.relative_to(ROOT).as_posix();h=file_hash(p)
                if phase4['files'].get(rel)!=h:changes.append(dict(path=rel,status='added' if rel not in phase4['files'] else 'modified',sha256=h))
    for relative in ['README.md','PROJECT_STATE.md','frontend/package.json','frontend/package-lock.json','frontend/playwright.config.ts']:
        p=ROOT/relative;h=file_hash(p)
        if phase4['files'].get(relative)!=h:changes.append(dict(path=relative,status='modified',sha256=h))
    write_json(ROOT/'results/phase5/audit/changed_files.json',changes)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if not report['passed']:raise RuntimeError('Final audit failed')
if __name__=='__main__':main()
