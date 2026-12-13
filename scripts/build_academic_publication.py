"""Create an audited publishing COPY and academic release companions.

Original data/source/legacy ZIPs are never edited. Numerical jobs/checkpoints
must retain byte identity. Only private path/host metadata may be deidentified.
"""
import os,json,hashlib,re,gzip,zipfile,shutil,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/github_release'
STAGE=ROOT/'publication/Hybrid-NSGA-II-UAV';ASSETS=OUT/'release_assets'
def sha(data):return hashlib.sha256(data).hexdigest()
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def save(name,value):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
TEXT={'.py','.md','.json','.jsonl','.xml','.log','.txt','.csv','.tex','.ps1','.bat','.ts','.tsx','.mjs','.js','.css','.html','.yml','.yaml','.toml','.bib','.cff'}
SECRET=re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{35,}|AKIA[0-9A-Z]{16}|sk-(?:proj-)?[A-Za-z0-9_-]{30,})\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')
HOST=re.compile(r'\b(?:LAPTOP|DESKTOP)-[A-Z0-9]{5,}\b')
USER=re.compile(r'(?i)\b[A-Z]:[\\/](?:Users|Documents and Settings)[\\/][^\\/\s\"\'<>]+')
ROOT_FORMS=[str(ROOT),str(ROOT).replace('\\','/'),str(ROOT).replace('\\','\\\\')]
def sensitive(text):return any(x in text for x in ROOT_FORMS) or bool(HOST.search(text) or USER.search(text))
def clean_text(text):
 for prefix in sorted(ROOT_FORMS,key=len,reverse=True):text=text.replace(prefix,'PROJECT_ROOT')
 text=HOST.sub('REDACTED_HOST',text);text=USER.sub('USER_DIRECTORY',text)
 # Known machine identity in a case-insensitive JSON/XML metadata field.
 text=re.sub(r'(?i)("hostname"\s*:\s*")[^"]+("|$)',r'\1REDACTED_HOST\2',text)
 text=re.sub(r'(?i)(hostname=")[^"]+(")',r'\1REDACTED_HOST\2',text)
 return text
def treatment(relative,content):
 raw=content
 if relative.endswith('.json.gz'):
  decoded=gzip.decompress(content)
  if SECRET.search(decoded):raise ValueError('Credential candidate in compressed evidence: '+relative)
  text=decoded.decode('utf-8')
  if sensitive(text):raise ValueError('Private metadata in protected compressed numerical evidence; needs explicit review: '+relative)
  return raw,'unchanged'
 if Path(relative).suffix.lower() in TEXT:
  if SECRET.search(content):raise ValueError('Credential candidate in selected publication text: '+relative)
  try:text=content.decode('utf-8-sig')
  except UnicodeDecodeError:
   text=content.decode('utf-16') if content.startswith((b'\xff\xfe',b'\xfe\xff')) else content.decode('gb18030')
  if SECRET.search(text.encode('utf-8')):raise ValueError('Credential candidate in decoded metadata: '+relative)
  if sensitive(text):content=clean_text(text).encode('utf-8')
 if Path(relative).suffix.lower()=='.xml':
  import xml.etree.ElementTree as ET
  ET.fromstring(content)
 return content,'metadata_deidentified' if content!=raw else 'unchanged'
def source_files():
 for folder in ['backend','configs','datasets','scripts','tests','frontend/src','frontend/e2e','docs']:
  for p in (ROOT/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:yield p
 for p in ROOT.glob('requirements*.txt'):yield p
 for name in ['README.md','README_CN.md','PROJECT_STATE.md','CHANGELOG.md','pyproject.toml','references.bib','claim_evidence.csv','figure_index.csv','Start AeroOpt.bat','frontend/package.json','frontend/package-lock.json','frontend/tsconfig.json','frontend/index.html','frontend/vite.config.ts','frontend/vitest.config.ts','frontend/playwright.config.ts','.gitignore','.gitattributes']:
  p=ROOT/name
  if p.exists():yield p
 for p in (ROOT/'.github').rglob('*'):
  if p.is_file():yield p
def formal_git(p):
 rel=p.relative_to(ROOT).as_posix()
 return rel=='results/phase3/manifest.json' or rel.startswith(('results/phase3/figures/','results/phase3/tables/','results/phase3/demo_data/','results/phase3/api_examples/')) or rel in ['results/phase3/statistics/comparisons.json','results/phase3/statistics/descriptive.json','results/phase3/statistics/factorial.json','results/phase3/audit/final_audit.json','results/phase3/audit/delivery_check.json','results/phase3/audit/generator_seed_block_dependence.json','results/phase3/audit/preflight_passed.json']
def main():
 if not (ROOT/'snapshots/phase5_pre_github_manifest.json').exists():raise RuntimeError('Snapshot missing')
 STAGE.mkdir(parents=True,exist_ok=True);ASSETS.mkdir(parents=True,exist_ok=True)
 transforms=[];git_files={};data_records=[];checkpoint=read('results/phase2/logs/checkpoint_manifest.json')['files'];frozen=read('configs/phase3_frozen.json')['source']['files']
 def publish(p):
  rel=p.relative_to(ROOT).as_posix();original=p.read_bytes();content,mode=treatment(rel,original)
  if rel in frozen and sha(content)!=frozen[rel]:raise ValueError('Frozen source cannot be changed: '+rel)
  target=STAGE/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content);git_files[rel]=sha(content)
  if mode!='unchanged':transforms.append(dict(path=rel,kind=mode,original_sha256=sha(original),published_sha256=sha(content)))
 for p in dict.fromkeys(source_files()):publish(p)
 for p in (ROOT/'results/phase3').rglob('*'):
  if p.is_file() and formal_git(p):publish(p)
 # Historical verification records retain counts and traceability, not machine identity.
 for rel in ['results/phase5/tests/python.xml','results/phase5/tests/browser.json','results/phase5/audit/integrity.json','results/phase5/audit/release_contents.json','results/phase5/logs/frontend-unit-final.log','results/github_release/audit/reference_metadata.json','results/github_release/reproducibility/environment.json','results/github_release/audit/action_pins.json']:
  p=ROOT/rel
  if p.exists():publish(p)
 data_name='Hybrid-NSGA-II-UAV-research-data-v5.0.1.zip';data_zip=ASSETS/data_name
 with zipfile.ZipFile(data_zip,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for folder in ['results/raw_data','results/figures','results/tables','results/phase2','results/phase3']:
   for p in sorted((ROOT/folder).rglob('*')):
    if not p.is_file() or '__pycache__' in p.parts:continue
    rel=p.relative_to(ROOT).as_posix()
    if rel in git_files:continue
    original=p.read_bytes();content,mode=treatment(rel,original)
    if rel.startswith('results/phase2/') and rel.removeprefix('results/phase2/') in checkpoint and sha(content)!=checkpoint[rel.removeprefix('results/phase2/')]:raise ValueError('Historical checkpoint payload changed: '+rel)
    if rel.startswith('results/phase3/raw_data/') and content!=original:raise ValueError('Raw formal evidence must be byte-identical: '+rel)
    z.writestr(rel,content);data_records.append(dict(path=rel,bytes=len(content),sha256=sha(content),original_sha256=sha(original),treatment=mode,stage='Phase3' if '/phase3/' in rel else 'Phase2' if '/phase2/' in rel else 'Phase1',purpose='per-job/map/candidate/analysis/historical evidence; restore to this repository-relative path'))
    if mode!='unchanged':transforms.append(dict(path=rel,kind=mode,original_sha256=sha(original),published_sha256=sha(content)))
 manifest=dict(version=1,repository='HanZhaojin111/Hybrid-NSGA-II-UAV',tag='v5.0.1',asset=data_name,archive_bytes=data_zip.stat().st_size,archive_sha256=sha(data_zip.read_bytes()),storage_url='https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV/releases/tag/v5.0.1',download='gh release download v5.0.1 --repo HanZhaojin111/Hybrid-NSGA-II-UAV --pattern '+data_name,restore='python -m scripts.restore_research_data --archive <downloaded-zip>',files=data_records)
 mp=STAGE/'data/RESEARCH_DATA_MANIFEST.json';mp.parent.mkdir(exist_ok=True);mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');git_files[mp.relative_to(STAGE).as_posix()]=sha(mp.read_bytes())
 (ROOT/'data').mkdir(exist_ok=True);shutil.copy2(mp,ROOT/'data/RESEARCH_DATA_MANIFEST.json')
 save('release_manifest/data_manifest.json',manifest)
 # Published historical source snapshots allow inspection of earlier algorithm revisions
 # without duplicating all scientific data or changing the current frozen implementation.
 history=ASSETS/'Hybrid-NSGA-II-UAV-historical-code-v5.0.1.zip';history_records=[]
 with zipfile.ZipFile(history,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for phase,name in [('phase1','phase1_20261212.zip'),('phase2','phase2_20261212.zip'),('phase3','phase3_20261213.zip'),('phase4','phase4_20261213.zip')]:
   with zipfile.ZipFile(ROOT/'snapshots'/name) as old:
    for info in old.infolist():
     rel=info.filename
     if not (rel.startswith(('backend/','configs/','scripts/','tests/','docs/','frontend/src/')) or rel in ['README.md','PROJECT_STATE.md','pyproject.toml'] or rel.startswith('requirements')) or '__pycache__' in rel:continue
     original=old.read(info);content,mode=treatment(rel,original);name2=phase+'/'+rel;z.writestr(name2,content);history_records.append(dict(path=name2,bytes=len(content),sha256=sha(content),original_sha256=sha(original),treatment=mode))
 hist_manifest=STAGE/'data/HISTORICAL_CODE_MANIFEST.json';hist_manifest.write_text(json.dumps(dict(asset=history.name,sha256=sha(history.read_bytes()),files=history_records),indent=2),encoding='utf-8');git_files[hist_manifest.relative_to(STAGE).as_posix()]=sha(hist_manifest.read_bytes())
 transformed=STAGE/'data/PUBLICATION_TREATMENTS.json';transformed.write_text(json.dumps(dict(policy='Local originals remain unchanged. Paths/hostnames only are deidentified in publication copies. Numerical formal raw files and all337 checkpoint payloads remain byte-identical. Legacy ZIPs are not uploaded.',modified=transforms,excluded=['node_modules','.vendor','.venv','local user Web histories','duplicate extracted copies','raw local backup ZIPs','legacy AeroOpt-AI ZIP attachments with local metadata']),ensure_ascii=False,indent=2),encoding='utf-8');git_files[transformed.relative_to(STAGE).as_posix()]=sha(transformed.read_bytes())
 source_zip=ASSETS/'Hybrid-NSGA-II-UAV-research-source-v5.0.1.zip'
 with zipfile.ZipFile(source_zip,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for rel in sorted(git_files):z.write(STAGE/rel,Path('Hybrid-NSGA-II-UAV')/rel)
 auxiliary=ASSETS/'Hybrid-NSGA-II-UAV-supplementary-web-v5.0.1.zip'
 with zipfile.ZipFile(auxiliary,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for rel in sorted(git_files):z.write(STAGE/rel,Path('Hybrid-NSGA-II-UAV')/rel)
  with zipfile.ZipFile(data_zip) as data:
   for info in data.infolist():
    if info.filename.startswith('results/phase3/'):z.writestr('Hybrid-NSGA-II-UAV/'+info.filename,data.read(info))
  for p in (ROOT/'frontend/dist').rglob('*'):
   if p.is_file():z.write(p,Path('Hybrid-NSGA-II-UAV')/p.relative_to(ROOT))
 stats=ASSETS/'research_statistics_summary.json';stats.write_text(json.dumps(dict(manuscript_status='in preparation',core='2.0.0',web='5.0.0',counts=read('results/phase3/manifest.json')['counts'],comparisons=read('results/phase3/statistics/comparisons.json'),independent_audit=read('results/phase3/audit/final_audit.json')),ensure_ascii=False,indent=2),encoding='utf-8')
 shutil.copy2(mp,ASSETS/mp.name)
 assets=[]
 for p in [data_zip,source_zip,auxiliary,history,stats,ASSETS/mp.name]:
  assets.append(dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p.read_bytes())));assert p.stat().st_size<2*1024**3
  if p.suffix=='.zip':
   with zipfile.ZipFile(p) as z:assert z.testzip() is None
 (ASSETS/'SHA256SUMS.txt').write_text('\n'.join(a['sha256']+'  '+a['name'] for a in assets)+'\n',encoding='utf-8')
 save('release_manifest/assets.json',assets);save('release_manifest/git_files.json',git_files);save('audit/publication_treatments.json',json.loads(transformed.read_text(encoding='utf-8')))
 # Real history will be scanned again after the first commit, before its push.
 for rel in git_files:
  raw=(STAGE/rel).read_bytes()
  if Path(rel).suffix.lower() in TEXT:
   if SECRET.search(raw):raise ValueError('Credential remains in staged publication: '+rel)
   if sensitive(raw.decode('utf-8-sig')):raise ValueError('Private path/host remains: '+rel)
 save('audit/publication_scan.json',dict(passed=True,selected_git_files=len(git_files),estimated_git_content_bytes=sum((STAGE/p).stat().st_size for p in git_files),data_files=len(data_records),data_bytes=sum(r['bytes'] for r in data_records),metadata_transformations=len(transforms),assets=assets,legacy_zip_policy='Retained locally, unchanged; withheld from upload due to private metadata',history_policy='New repository, no inherited Git history; complete initial commit blob scan required before push'))
 print(json.dumps(dict(stage=str(STAGE),git_files=len(git_files),data_files=len(data_records),assets=assets,metadata_transformations=len(transforms)),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
