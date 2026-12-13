"""Final Web delivery evidence and immutable research checks. Never writes Phase3."""
import json,sys,xml.etree.ElementTree as ET,urllib.request
from pathlib import Path
from PIL import Image
from backend.optimization.artifacts import ROOT,read_json,file_hash
from backend.api.web_storage import write_json
from backend.api.contracts import validate_contract,SCHEMAS

P4=ROOT/'results/phase4'
def main():
    errors=[];snapshot=read_json(ROOT/'snapshots/phase3_manifest.json');protected={p:s for p,s in snapshot['files'].items() if p not in ['README.md','PROJECT_STATE.md','.gitignore']}
    for p,sha in protected.items():
        if not (ROOT/p).exists() or file_hash(ROOT/p)!=sha:errors.append('Protected file changed: '+p)
    if file_hash(ROOT/'snapshots'/snapshot['file'])!=snapshot['sha256']:errors.append('Phase3 snapshot checksum mismatch')
    xml=ET.parse(P4/'tests/all-python.xml').getroot();suites=[xml] if xml.tag=='testsuite' else xml.findall('testsuite');py={k:sum(int(s.attrib.get(k,0)) for s in suites) for k in ['tests','failures','errors','skipped']}
    if py['failures'] or py['errors'] or py['skipped']:errors.append('Python test failure or skip')
    browser=read_json(P4/'tests/browser.json')['stats']
    if browser['unexpected'] or browser['skipped'] or browser['flaky'] or browser['expected']<10:errors.append('Browser suite incomplete')
    unit=(P4/'logs/frontend-unit.log').read_text(encoding='utf-8-sig')
    if '5 passed' not in unit:errors.append('Frontend logic tests incomplete')
    performance=read_json(P4/'tests/performance.json')
    if performance['external_requests']:errors.append('Basic demo requested external resources')
    if len(performance['jobs'])!=5 or any(j['data_source']!='live_computation' for j in performance['jobs']):errors.append('Five fresh real computation evidence missing')
    from backend.api.web_data import WEB
    for job in performance['jobs']:
        result=read_json(WEB/'jobs'/job['job_id']/'result.json')
        validate_contract('PlanningResult',{k:result[k] for k in SCHEMAS['PlanningResult']['properties']})
        if not result['feasible'] or not all(all(s['feasibility_checks'].values()) for s in result['pareto_solutions']):errors.append('Online independent solution validation')
    screenshot_names=['01_dashboard','02_planning','03_editor','04_pareto','05_simulation','06_experiments','07_ablation','08_statistics','09_explorer','10_history'];screens=[]
    for name in screenshot_names:
        path=P4/'screenshots'/(name+'.png')
        if not path.exists():errors.append('Missing screenshot '+name);continue
        with Image.open(path) as im:
            if im.size!=(1440,900):errors.append('Screenshot dimensions '+name)
            screens.append(dict(file=path.relative_to(ROOT).as_posix(),width=im.width,height=im.height,sha256=file_hash(path)))
    for page in ['planning','editor','pareto','simulation','experiments']:
        p=P4/'screenshots'/('projection_1280_'+page+'.png')
        if not p.exists():errors.append('Missing projection screenshot '+page)
    write_json(P4/'screenshots/manifest.json',screens)
    for name in ['WEB_ARCHITECTURE.md','WEB_USER_GUIDE.md','WEB_API_REFERENCE.md','WEB_TEST_REPORT.md','WEB_DEMO_GUIDE.md']:
        if not (ROOT/'docs'/name).exists():errors.append('Missing document '+name)
    with urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=10) as r:health=json.load(r)
    if health['status']!='ok':errors.append('Server unavailable')
    with urllib.request.urlopen('http://127.0.0.1:8000/openapi.json',timeout=10) as r:write_json(P4/'api_openapi.json',json.load(r))
    changes=[]
    for p in ROOT.rglob('*'):
        if not p.is_file():continue
        rel=p.relative_to(ROOT)
        if any(v in rel.parts for v in ['results','snapshots','.vendor','.git','node_modules','dist','__pycache__','.pytest_cache','.venv']):continue
        if p.suffix not in ['.py','.ps1','.ts','.tsx','.css','.md','.json','.txt','.html','.mjs']:continue
        sha=file_hash(p);old=snapshot['files'].get(rel.as_posix())
        if sha!=old:changes.append(dict(path=rel.as_posix(),change='added' if old is None else 'modified',sha256=sha))
    write_json(P4/'file_inventory.json',changes)
    report=dict(passed=not errors,errors=errors,date='2026-12-13',url='http://127.0.0.1:8000',protected_files=len(protected),phase3_snapshot_sha256=snapshot['sha256'],python=py,frontend_unit_passed=5,browser=browser,reviewed_screenshots=len(screens),projection_screenshots=5,five_fresh_algorithms=[j['algorithm'] for j in performance['jobs']],changed_source_files=len(changes),http_paths=len(read_json(P4/'api_openapi.json')['paths']))
    write_json(P4/'audit.json',report);print(json.dumps(report,ensure_ascii=False,indent=2));assert not errors
if __name__=='__main__':main()
