"""Bounded Web input models; frozen research modules are not modified."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.vendor'))
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)

class Rectangle(Strict):
    x: float; y: float
    width: float=Field(gt=0,le=640); height: float=Field(gt=0,le=640)
class Zone(Strict):
    x: float; y: float
    radius: float=Field(gt=0,le=640)
    strength: float=Field(default=1,ge=0,le=10)
class CustomEnvironment(Strict):
    width: int=Field(default=32,ge=12,le=64)
    height: int=Field(default=32,ge=12,le=64)
    cell: float=Field(default=10,ge=5,le=20)
    base: tuple[float,float]=(20,20)
    targets: list[tuple[float,float]]=Field(min_length=1,max_length=50)
    obstacles: list[Rectangle]=Field(default_factory=list,max_length=100)
    no_fly: list[Zone]=Field(default_factory=list,max_length=30)
    risk_zones: list[Zone]=Field(default_factory=list,max_length=30)
    safety_distance: float=Field(default=10,ge=0,le=40)
    battery_capacity: float=Field(default=160,gt=0,le=1000)
    wind_speed: float=Field(default=2,ge=0,le=20)
    wind_direction: float=Field(default=0,ge=-180,le=180)
    risk_strength: float=Field(default=1,ge=0,le=10)
    # Imported exact fields are optional; safety mask is always recomputed.
    hard_occupancy: list[list[bool]]|None=None
    wind_field: list[list[tuple[float,float]]]|None=None
    risk_field: list[list[float]]|None=None
    @model_validator(mode='after')
    def dimensions(self):
        for key in ['hard_occupancy','wind_field','risk_field']:
            a=getattr(self,key)
            if a is not None and (len(a)!=self.height or any(len(row)!=self.width for row in a)): raise ValueError(key+' dimensions mismatch')
        if self.risk_field and any(v<0 or v>20 for row in self.risk_field for v in row): raise ValueError('risk outside [0,20]')
        if self.wind_field and any(abs(v)>20 for row in self.wind_field for pair in row for v in pair): raise ValueError('wind component exceeds 20m/s')
        return self

class GenerateRequest(Strict):
    environment: Literal['Simple','Urban','Dense','Complex Wind']='Simple'
    seed: int=Field(default=41,ge=0,le=2147483647)
    tasks: int=Field(default=5,ge=1,le=50)

class PlanningRequest(Strict):
    environment_id: str=Field(min_length=1,max_length=100,pattern=r'^[A-Za-z0-9_-]+$')
    algorithm: Literal['M1','M2','M3','M4','M5']='M5'
    mode: Literal['quick','formal','custom']='quick'
    random_seed: int=Field(default=42,ge=0,le=2147483647)
    evaluation_budget: int=Field(default=400,ge=7,le=4000)
    population_size: int=Field(default=32,ge=4,le=128)
    crossover_probability: float=Field(default=.9,ge=0,le=1)
    mutation_probability: float=Field(default=.4,ge=0,le=1)
    objective_preferences: tuple[float,float,float]=(1,1,1)
    @model_validator(mode='after')
    def preferences(self):
        if min(self.objective_preferences)<0 or sum(self.objective_preferences)<=0: raise ValueError('preferences must be nonnegative with positive sum')
        return self
