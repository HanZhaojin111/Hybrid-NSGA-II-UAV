"""Read-only inventory, protection verification and local pre-publication backup."""
import os,json,hashlib,re,zipfile,collections,platform,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/github_release'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,value):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    for folder in ['inventory','audit','reproducibility','logs','screenshots','release_manifest']:(OUT/folder).mkdir(parents=True,exist_ok=True)
    entries=[]
    for base,dirs,files in os.walk(ROOT):
        dirs[:]=[d for d in dirs if d not in ['.git','publication','github_remote_verify']]
        for f in files:
            p=Path(base)/f
            try:entries.append((p,p.stat().st_size))
            except OSError:pass
    groups={'core_source':('backend/algorithms/','backend/environment/','backend/objectives/','backend/optimization/'), 'web_source':('frontend/src/','backend/api/'), 'formal_data':('results/phase3/',), 'historical_results':('results/raw_data/','results/phase2/'), 'scientific_figures':('results/phase3/figures/',),'delivery_archives':('release/AeroOpt-AI-5.0.0.zip','release/AeroOpt-AI-5.0.0-research-source.zip')}
    inventory=dict(total_files=len(entries),total_bytes=sum(n for p,n in entries),categories={k:dict(files=sum(p.relative_to(ROOT).as_posix().startswith(v) for p,n in entries),bytes=sum(n for p,n in entries if p.relative_to(ROOT).as_posix().startswith(v))) for k,v in groups.items()},largest=[dict(path=p.relative_to(ROOT).as_posix(),bytes=n) for p,n in sorted(entries,key=lambda x:-x[1])[:35]])
    save('inventory/filesystem.json',inventory)
    print('Inventory completed',flush=True)
    manifest=json.loads((ROOT/'snapshots/phase3_manifest.json').read_text(encoding='utf-8'))['files'];protected={p:h for p,h in manifest.items() if p not in ['README.md','PROJECT_STATE.md','.gitignore']}
    bad=[p for p,h in protected.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
    checkpoint=json.loads((ROOT/'results/phase2/logs/checkpoint_manifest.json').read_text(encoding='utf-8'))['files']
    checkpoint_bad=[p for p,h in checkpoint.items() if sha(ROOT/'results/phase2'/p)!=h]
    legacy=json.loads((ROOT/'results/phase5/reports/release.json').read_text(encoding='utf-8'));archives=[]
    for item in [legacy,legacy['research_source_package']]:
        p=ROOT/item['path'];actual=sha(p);assert actual==item['sha256']
        with zipfile.ZipFile(p) as z:assert z.testzip() is None
        archives.append(dict(path=item['path'],bytes=p.stat().st_size,sha256=actual,crc_passed=True))
    save('audit/protected_before.json',dict(passed=not bad and not checkpoint_bad,protected_files=len(protected),changed=bad,checkpoints=len(checkpoint),checkpoint_errors=checkpoint_bad,legacy_archives=archives))
    if bad or checkpoint_bad:raise RuntimeError('Historical protection check failed')
    print('Protection and legacy ZIP CRC passed',flush=True)
    # A local backup may contain private metadata: it is deliberately never uploaded.
    dest=ROOT/'snapshots/phase5_pre_github_20261213.zip';contents={}
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p,n in entries:
            rel=p.relative_to(ROOT).as_posix()
            if rel.startswith(('snapshots/','results/github_release/','publication/','release/clean_verify_','release/AeroOpt-AI/','results/phase5/performance/phase4_snapshot/')) or any(v in p.parts for v in ['node_modules','.vendor','.venv','__pycache__','.pytest_cache','browser-artifacts','playwright-report']):continue
            contents[rel]=sha(p);z.write(p,rel)
    data=dict(file=dest.name,sha256=sha(dest),files=contents,profile='Phase1-5 source/data/results and unchanged legacy ZIPs; excludes installed dependencies, rebuildable caches and duplicate extracted copies; local backup only')
    (ROOT/'snapshots/phase5_pre_github_manifest.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    save('audit/snapshot.json',{k:v if k!='files' else len(v) for k,v in data.items()})
    print('Pre-publication snapshot completed',flush=True)
    rules={ 'credential':re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{35,}|AKIA[0-9A-Z]{16}|sk-(?:proj-)?[A-Za-z0-9_-]{30,})\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'), 'local_path':re.compile(rb'[A-Za-z]:[\\/](?:Users|[\\/]|(?:\\u[0-9a-fA-F]{4})|[^\x00-\x7f])|[A-Za-z]:\\\\'), 'machine_id':re.compile(rb'LAPTOP-[A-Z0-9]{5,}|DESKTOP-[A-Z0-9]{5,}'), 'contact':re.compile(rb'(?<![\w.-])[\w.+-]{1,64}@[\w.-]{1,200}\.[A-Za-z]{2,20}') }
    findings=[];scanned=0;zip_entries=0
    text_suffix={'.py','.ts','.tsx','.js','.mjs','.json','.jsonl','.txt','.log','.xml','.md','.csv','.ps1','.bat','.yml','.yaml','.toml','.cff','.bib','.html','.css','.env'}
    def inspect(data,label,scope):
        nonlocal scanned
        scanned+=1
        for kind,pattern in rules.items():
            if kind=='credential' and not any(x in data for x in [b'ghp_',b'gho_',b'ghu_',b'ghs_',b'ghr_',b'github_pat_',b'AKIA',b'sk-',b'PRIVATE KEY']):continue
            if kind=='local_path' and b':\\' not in data and b':/' not in data:continue
            if kind=='machine_id' and b'LAPTOP-' not in data and b'DESKTOP-' not in data:continue
            if kind=='contact':
                found=None
                for marker in re.finditer(b'@',data):
                    pos=marker.start();found=pattern.search(data[max(0,pos-64):pos+256])
                    if found:break
            else:found=pattern.search(data)
            if found:findings.append(dict(path=label,scope=scope,kind=kind,match_sha256=hashlib.sha256(found.group()).hexdigest()))
    for p,n in entries:
        rel=p.relative_to(ROOT).as_posix()
        if p.suffix.lower() in text_suffix and n<12000000:
            inspect(p.read_bytes(),rel,'excluded_dependency' if any(x in p.parts for x in ['node_modules','.vendor','.venv']) else 'local_project')
        if p.name.startswith('.env') or p.suffix.lower() in ['.pem','.key','.p12']:
            findings.append(dict(path=rel,scope='local_project',kind='credential_filename'))
    for item in archives:
        with zipfile.ZipFile(ROOT/item['path']) as z:
            for info in z.infolist():
                zip_entries+=1
                if Path(info.filename).suffix.lower() in text_suffix and info.file_size<12000000:inspect(z.read(info),item['path']+'!'+info.filename,'legacy_archive')
    save('audit/local_scan.json',dict(text_files_scanned=scanned,archive_entries_examined=zip_entries,findings=findings,policy='Only kind/scope/path/digest recorded; no matched credential values. Findings require triage. Local originals never edited. No existing Git history exists.'))
    print('Text and legacy archive scanning completed',len(findings),flush=True)
    print(json.dumps(dict(inventory=inventory,protection='passed',findings=len(findings),snapshot_sha256=data['sha256']),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
