from __future__ import annotations
from pathlib import Path
import numpy as np
from .round680_decision_head import canonical_id,sha256
from .round715_epsilon_anchored_planner import Round715EpsilonAnchoredPlanner
class Round716ConsensusAnchoredPlanner(Round715EpsilonAnchoredPlanner):
 def __init__(self,root:Path):
  super().__init__(root);self.round715_artifact_id=self.artifact_id;self.preregistration_sha256=sha256(self.root/"specs/round716_consensus_anchored_tiebreak_preregistration.json");self.artifact_id=canonical_id({"schema":"worldmodel.round716.consensus-anchored-planner.v1","round715_artifact_id":self.round715_artifact_id,"preregistration_sha256":self.preregistration_sha256})
 def score(self,request):
  result=super().score(request);eligible=np.flatnonzero(result["eligible_mask"]);members=np.asarray(result["member_scores"],np.float64);winners=eligible[np.argmax(members[:,eligible],axis=1)]
  if np.all(winners==winners[0]):selected=int(winners[0]);consensus=True
  else:selected=int(np.argmax(result["anchor_scores"]));consensus=False
  result["selected_index"]=selected;result["member_winners"]=winners;result["depth_consensus"]=consensus;return result
__all__=["Round716ConsensusAnchoredPlanner"]
