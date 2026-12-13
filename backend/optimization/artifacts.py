"""Atomic, hash-checked Phase 3 artifacts; JSON never contains NaN/Infinity."""
import gzip,hashlib,json,os,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'results/phase3'

def digest(value): return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def file_hash(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def atomic_bytes(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); tmp=path.with_name(path.name+'.tmp-'+uuid.uuid4().hex)
    with tmp.open('wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)
def write_json(path,value):
    data=json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    if str(path).endswith('.gz'): data=gzip.compress(data,compresslevel=3,mtime=0)
    atomic_bytes(path,data)
def read_json(path):
    data=Path(path).read_bytes()
    if str(path).endswith('.gz'): data=gzip.decompress(data)
    return json.loads(data)
def write_checked(path,value):
    write_json(path,value); write_json(str(path)+'.sha256.json',dict(sha256=file_hash(path),config_hash=value.get('config_hash'),summary=value.get('summary')))
def checked(path,config_hash=None):
    path=Path(path); side=Path(str(path)+'.sha256.json')
    if not path.exists() or not side.exists(): return False
    try:
        meta=read_json(side)
        return meta['sha256']==file_hash(path) and (config_hash is None or meta['config_hash']==config_hash)
    except (ValueError,KeyError,OSError): return False
