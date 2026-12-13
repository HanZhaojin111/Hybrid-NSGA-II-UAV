"""Allowlisted local distribution; never includes user history or credentials."""
import json,shutil,zipfile,hashlib
from pathlib import Path
from backend.optimization.artifacts import ROOT,file_hash
def main():
    target=ROOT/'release/AeroOpt-AI'
    target.mkdir(parents=True,exist_ok=True)
    roots=['backend','configs','docs','scripts','frontend/src','frontend/e2e','frontend/dist','results/phase3','results/phase5/reports']
    files=[]
    for root in roots:
        for p in (ROOT/root).rglob('*'):
            if p.is_file() and p.name!='release.json' and p.parent!=ROOT/'results/phase5/reports/video' and not any(v in p.parts for v in ['__pycache__','node_modules','.vendor','.venv']):files.append(p)
    for name in ['README.md','PROJECT_STATE.md','requirements.txt','requirements-phase3.txt','requirements-phase3-lock.txt','requirements-web.txt','requirements-web-lock.txt','frontend/package.json','frontend/package-lock.json','frontend/index.html','frontend/tsconfig.json','frontend/vite.config.ts','frontend/vitest.config.ts','frontend/playwright.config.ts','pyproject.toml','requirements-audit.txt','Start AeroOpt.bat']:
        p=ROOT/name
        if p.exists():files.append(p)
    for relative in ['results/phase5/audit/integrity.json','results/phase5/tests/browser.json','results/phase5/tests/render-guard/browser.json','results/phase5/tests/python.xml','results/phase5/tests/performance.json','results/phase5/tests/replanning_http.json','results/phase5/tests/replanning_no_feasible.json','results/phase5/performance/controlled_before.json','results/phase5/performance/controlled_after.json','results/phase5/performance/bundle_sizes.json','results/phase5/performance/stress_and_navigation.json']:
        p=ROOT/relative
        if p.exists():files.append(p)
    for name in ['01_dashboard','02_planning','03_editor','04_pareto','dual_route_comparison','fine_city','flight_events_telemetry','environment_change','replanning_result','06_experiments','07_ablation','08_statistics','scalability','09_explorer','planning_report']:
        p=ROOT/'results/phase5/screenshots/after'/(name+'.png')
        if p.exists():files.append(p)
    files.extend((ROOT/'results/phase5/screenshots/presentation').glob('*.png'))
    files.append(ROOT/'results/phase5/screenshots/before_after_contact_sheet.jpg')
    files=list(dict.fromkeys(files))
    expected={p.relative_to(ROOT).as_posix() for p in files}
    old_manifest=target/'RELEASE_MANIFEST.json'
    if old_manifest.exists():
        old=json.loads(old_manifest.read_text(encoding='utf-8'))['files']
        for relative,h in old.items():
            obsolete=(target/relative).resolve()
            if relative not in expected and obsolete.is_relative_to(target.resolve()) and obsolete.is_file() and file_hash(obsolete)==h:obsolete.unlink()
    for p in files:
        out=target/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,out)
    manifest={relative:file_hash(target/relative) for relative in sorted(expected)}
    (target/'RELEASE_MANIFEST.json').write_text(json.dumps(dict(version='5.0.0',profile='local demonstration source + built frontend + Phase3 evidence; Python dependencies separately installed',files=manifest),ensure_ascii=False,indent=2),encoding='utf-8')
    package=ROOT/'release/AeroOpt-AI-5.0.0.zip'
    with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for relative in sorted(list(manifest)+['RELEASE_MANIFEST.json']):z.write(target/relative,Path('AeroOpt-AI')/relative)
    record=dict(path=package.relative_to(ROOT).as_posix(),sha256=file_hash(package),size_bytes=package.stat().st_size,files=len(manifest),excludes=['user Web jobs','credentials','node_modules','.vendor','Phase1/2 raw archives'],full_research_project=str(ROOT),phase4_snapshot='snapshots/phase4_20261213.zip')
    source_package=ROOT/'release/AeroOpt-AI-5.0.0-research-source.zip'
    with zipfile.ZipFile(source_package,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        scientific_roots=['backend','configs','docs','scripts','tests','datasets','frontend/src','frontend/e2e','results/raw_data','results/tables','results/figures','results/logs','results/phase1','results/phase2','results/phase3','results/phase4']
        added=set()
        for root in scientific_roots:
            for p in (ROOT/root).rglob('*'):
                if p.is_file() and not any(v in p.parts for v in ['__pycache__','node_modules','.vendor','.venv','browser-artifacts','playwright-report']):
                    rel=p.relative_to(ROOT).as_posix()
                    if rel not in added:z.write(p,Path('AeroOpt-AI')/rel);added.add(rel)
        for p in files:
            rel=p.relative_to(ROOT).as_posix()
            if rel not in added and 'frontend/dist' not in rel:z.write(p,Path('AeroOpt-AI')/rel);added.add(rel)
    record['research_source_package']=dict(path=source_package.relative_to(ROOT).as_posix(),sha256=file_hash(source_package),size_bytes=source_package.stat().st_size,files=len(added))
    (ROOT/'results/phase5/reports/release.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(record,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
