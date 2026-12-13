"""Research/API boundary validation, without changing frozen search operators."""
import numpy as np

def validate_environment(city):
    p=np.asarray(city.points)
    if p.ndim!=2 or p.shape[1]!=2 or len(p)<2: raise ValueError('EMPTY_TASKS: at least one target is required')
    if not np.isfinite(p).all(): raise ValueError('INVALID_COORDINATES: nonfinite coordinates')
    if len(np.unique(p,axis=0))!=len(p): raise ValueError('DUPLICATE_TARGETS: base and target positions must be distinct')
    if city.speed<=0 or city.max_air<=0 or city.battery<=0: raise ValueError('INVALID_PHYSICS: speed, airspeed and battery must be positive')
    for i,(x,y) in enumerate(p):
        if x!=int(x) or y!=int(y) or not (0<=x<city.blocked.shape[1] and 0<=y<city.blocked.shape[0]): raise ValueError('INVALID_COORDINATES: endpoints must be legal grid centers')
        if city.blocked[int(y),int(x)]: raise ValueError(('BASE_UNAVAILABLE' if i==0 else 'TARGET_BLOCKED')+': point lies in a hard constraint region')
    if not np.isfinite(city.wind).all() or not np.isfinite(city.risk).all(): raise ValueError('INVALID_FIELD: nonfinite wind or risk')
    return True
