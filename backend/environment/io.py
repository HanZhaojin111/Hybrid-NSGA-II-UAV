"""Load an exported environment without regenerating random geometry."""
import json
import numpy as np
from .city import City

def load_environment(path):
    with open(path,encoding='utf-8-sig') as f: data=json.load(f)
    cfg=data['config']; vehicle=cfg.get('vehicle',{})
    return City(np.asarray(data['blocked'],bool),np.asarray(data['risk'],float),np.asarray(data['wind'],float),np.asarray(data['points'],int),np.asarray(data['raw'],bool),cfg,cell=cfg.get('cell_m',10.),speed=vehicle.get('speed_m_s',8.),max_air=vehicle.get('max_air_m_s',16.),battery=vehicle.get('battery_Wh',160.),p0=vehicle.get('p0_W',120.),k=vehicle.get('k',.08),turn=vehicle.get('turn_J_rad',4.))
