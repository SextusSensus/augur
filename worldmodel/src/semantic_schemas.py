from __future__ import annotations
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,field_validator

TaskId=Literal["PickCube-v1","PushCube-v1","PegInsertionSide-v1"]
Constraint=Literal["avoid_collision","prefer_low_uncertainty","minimize_motion","preserve_contact","stop_on_success"]

class GoalIntent(BaseModel):
 model_config=ConfigDict(extra="forbid",strict=True)
 task_id:TaskId
 objective:str=Field(min_length=3,max_length=160)
 target_object:str=Field(min_length=1,max_length=80)
 risk_tolerance:float=Field(ge=0,le=1)
 constraints:list[Constraint]=Field(default_factory=list,max_length=5)
 @field_validator("constraints")
 @classmethod
 def unique_constraints(cls,value:list[Constraint])->list[Constraint]:
  if len(value)!=len(set(value)):raise ValueError("constraints must be unique")
  return value

class TaskContext(BaseModel):
 model_config=ConfigDict(extra="forbid",strict=True,arbitrary_types_allowed=True)
 task_id:TaskId
 task_geometry:list[float]=Field(min_length=6,max_length=6)
 task_geometry_mask:list[bool]=Field(min_length=6,max_length=6)
 previous_action:list[float]=Field(default_factory=lambda:[0.0]*8,min_length=8,max_length=8)
 decision_index:int=Field(default=0,ge=0)

class DecisionExplanation(BaseModel):
 model_config=ConfigDict(extra="forbid",strict=True)
 summary:str=Field(min_length=3,max_length=300)
 selected_action_index:int=Field(ge=0,le=7)
 risk_statement:str=Field(min_length=3,max_length=200)
 simulation_only:Literal[True]=True

__all__=["GoalIntent","TaskContext","DecisionExplanation","TaskId","Constraint"]
