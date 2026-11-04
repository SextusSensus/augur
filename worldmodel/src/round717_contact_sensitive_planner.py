from __future__ import annotations
from pathlib import Path
import numpy as np
from .round680_decision_head import canonical_id,sha256
from .round696_arbitrated_planner import Round696ArbitratedPlanner
from .round716_consensus_anchored_planner import Round716ConsensusAnchoredPlanner
class Round717ContactSensitivePlanner(Round716ConsensusAnchoredPlanner):
 def __init__(self,root:Path):
  super().__init__(root);self.round716_artifact_id=self.artifact_id;self.preregistration_sha256=sha256(self.root/"specs/round717_contact_sensitive_horizon_preregistration.json");self.artifact_id=canonical_id({"schema":"worldmodel.round717.contact-sensitive-planner.v1","round716_artifact_id":self.round716_artifact_id,"preregistration_sha256":self.preregistration_sha256})
 def score(self,request):
  if request.task_id=="PegInsertionSide-v1":
   result=Round696ArbitratedPlanner.score(self,request);result["anchor_scores"]=result["scores"].copy();result["horizon_mode"]="one_step_contact_sensitive"
  else:result=super().score(request);result["horizon_mode"]="consensus_depth_two"
  return result
__all__=["Round717ContactSensitivePlanner"]
