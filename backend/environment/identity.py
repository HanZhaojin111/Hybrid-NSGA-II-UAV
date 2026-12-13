"""Content-addressed model identity; mutable arrays cannot silently reuse old costs."""
import hashlib,json
import numpy as np

def model_key(city):
    h=hashlib.sha256()
    for name in ['blocked','raw','risk','wind','points']:
        a=np.ascontiguousarray(getattr(city,name)); h.update(str((a.shape,a.dtype)).encode()); h.update(a.tobytes())
    h.update(repr(tuple(getattr(city,k) for k in ['cell','speed','max_air','battery','p0','k','turn','integration_step'])).encode())
    h.update(json.dumps(city.config,sort_keys=True).encode())
    return h.hexdigest()
