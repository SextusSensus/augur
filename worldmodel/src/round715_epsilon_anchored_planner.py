from __future__ import annotations
from pathlib import Path
import numpy as np
from .round680_decision_head import canonical_id,sha256
from .round714_corrected_two_step_planner import Round714CorrectedTwoStepPlanner
class Round715EpsilonAnchoredPlanner(Round714CorrectedTwoStepPlanner):
 def __init__(self,root:Path):
  super().__init__(root);self.round714_artifact_id=self.artifact_id;self.preregistration_sha256=sha256(self.root/"specs/round715_epsilon_anchored_tiebreak_preregistration.json");self.artifact_id=canonical_id({"schema":"worldmodel.round715.epsilon-anchored-planner.v1","round714_artifact_id":self.round714_artifact_id,"preregistration_sha256":self.preregistration_sha256,"epsilon":.005})
 def score(self,request):
  result=super().score(request);one=np.asarray(result["first_step_scores"],np.float64);depth=np.asarray(result["scores"],np.float64);eligible=one>=float(one.max())-.005;indices=np.flatnonzero(eligible);selected=int(indices[np.argmax(depth[indices])]);result["selected_index"]=selected;result["eligible_mask"]=eligible;result["anchor_scores"]=one;return result
__all__=["Round715EpsilonAnchoredPlanner"]
