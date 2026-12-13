"""Seal audited checkpoints and record their file hashes after initial Phase 2 run."""
import json,hashlib
from scripts.audit_phase2 import OUT,dump
from backend.optimization.provenance import core_fingerprint

def main():
    signature=core_fingerprint(); files={}
    for stage in ['sensitivity','ablation','benchmarks','scalability']:
        for p in (OUT/stage).glob('*.json'):
            value=json.loads(p.read_text(encoding='utf-8'))
            if 'job' not in value: continue
            if value.get('source_fingerprint') not in [None,signature]: raise ValueError('Stale checkpoint signature')
            value['source_fingerprint']=signature; dump(p,value); files[str(p.relative_to(OUT))]=hashlib.sha256(p.read_bytes()).hexdigest()
    dump(OUT/'logs/checkpoint_manifest.json',dict(core_fingerprint=signature,files=files,note='Initial checkpoints sealed after independent audit; optional seeded M3 path added without changing earlier unseeded/M4/M5 objective semantics. Future source mutations reject reuse.'))
if __name__=='__main__': main()
