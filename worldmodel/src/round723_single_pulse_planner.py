from __future__ import annotations
from pathlib import Path
import numpy as np
from .round680_decision_head import canonical_id,sha256
from .round721_expanded_contact_planner import Round721ExpandedContactPlanner


class Round723SinglePulsePlanner(Round721ExpandedContactPlanner):
 def __init__(self,root:Path):
  super().__init__(root);self.round721_artifact_id=self.artifact_id;self.preregistration_sha256=sha256(self.root/"specs/round723_single_pulse_liveness_preregistration.json");self.artifact_id=canonical_id({"schema":"worldmodel.round723.single-pulse-planner.v1","round721_artifact_id":self.round721_artifact_id,"preregistration_sha256":self.preregistration_sha256})
 def score(self,request):
  result=super().score(request);result["liveness_pulse"]=False
  if request.decision_index!=1:return result
  winner=int(result["selected_index"]);actions=np.asarray(request.candidate_actions,dtype=np.float64);previous=np.asarray(request.previous_action,dtype=np.float64);distinct=np.any(actions!=previous[None,:],axis=1)
  if distinct[winner]:return result
  indices=np.flatnonzero(distinct);alternative=int(indices[np.argmax(np.asarray(result["scores"])[indices])])
  if request.task_id=="PegInsertionSide-v1" or float(result["scores"][winner]-result["scores"][alternative])<=.005:result["selected_index"]=alternative;result["liveness_pulse"]=True
  return result


__all__=["Round723SinglePulsePlanner"]
