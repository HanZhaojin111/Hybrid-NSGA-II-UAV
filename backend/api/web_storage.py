"""Windows-friendly atomic Web writes; leaves the frozen research writer intact."""
import json,gzip,os,time,uuid
from pathlib import Path
from backend.optimization.artifacts import read_json

def atomic_bytes(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.tmp-'+uuid.uuid4().hex)
    try:
        with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        for attempt in range(60):
            try:os.replace(tmp,path);return
            except PermissionError:
                if attempt==59:raise
                time.sleep(.02)
    finally:
        if tmp.exists():tmp.unlink(missing_ok=True)

def write_json(path,value):
    data=json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    if str(path).endswith('.gz'):data=gzip.compress(data,mtime=0)
    atomic_bytes(path,data)
