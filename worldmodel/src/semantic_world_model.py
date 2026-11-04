from __future__ import annotations
from pathlib import Path
import numpy as np
from .physical_world_model import PhysicalWorldModel
from .qwen_semantic_interface import QwenSemanticInterface,JsonLanguageBackend
from .semantic_schemas import TaskContext

class SemanticWorldModel:
 def __init__(self,backend:JsonLanguageBackend,root:Path|str|None=None):self.language=QwenSemanticInterface(backend);self.physical=PhysicalWorldModel(root)
 def decide(self,instruction:str,state:np.ndarray,history:np.ndarray,candidate_actions:np.ndarray,context:TaskContext):
  intent=self.language.parse_goal(instruction,context.task_id);goal={"task_id":context.task_id,"task_geometry":np.asarray(context.task_geometry,np.float32),"task_geometry_mask":np.asarray(context.task_geometry_mask,np.bool_),"previous_action":np.asarray(context.previous_action,np.float32),"decision_index":context.decision_index};decision=self.physical.decide(state,history,candidate_actions,goal);explanation=self.language.explain(intent,decision);return {"intent":intent,"decision":decision,"explanation":explanation}

__all__=["SemanticWorldModel"]
