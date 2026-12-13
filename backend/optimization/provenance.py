"""Core-source signature for safe reuse of serialized experiment checkpoints."""
import hashlib
from pathlib import Path

def core_fingerprint():
    root=Path(__file__).resolve().parents[2]; h=hashlib.sha256()
    for folder in ['algorithms','environment','objectives','optimization']:
        for p in sorted((root/'backend'/folder).glob('*.py')):
            h.update(str(p.relative_to(root)).encode()); h.update(p.read_bytes())
    return h.hexdigest()
