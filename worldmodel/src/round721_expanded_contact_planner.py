from __future__ import annotations
import json
from pathlib import Path
import torch
from .round680_decision_head import canonical_id,sha256
from .round719_contact_hybrid_planner import Round719ContactHybridPlanner
from .round719_contact_residual_ranker import ContactResidualSetRanker


class Round721ExpandedContactPlanner(Round719ContactHybridPlanner):
 def __init__(self,root:Path):
  super().__init__(root);self.round719_artifact_id=self.artifact_id;build=self.root/"build-round721-expanded-contact-training";result=json.loads((build/"training-result.json").read_text());verification=json.loads((build/"training-verification.json").read_text())
  if verification.get("status")!="passed" or not verification.get("round721_development_authorized"):raise ValueError("Round721 expanded contact expert is not authorized")
  self.contact_models=[];self.contact_stats=[]
  for row in result["runs"]:
   checkpoint=torch.load(self.root/row["checkpoint_path"],map_location="cpu",weights_only=False);model=ContactResidualSetRanker();model.load_state_dict(checkpoint["model_state_dict"],strict=True);model.eval();self.contact_models.append(model);self.contact_stats.append(checkpoint)
  self.training_result_id=result["result_id"];self.preregistration_sha256=sha256(self.root/"specs/round721_expanded_contact_expert_preregistration.json");self.artifact_id=canonical_id({"schema":"worldmodel.round721.expanded-contact-planner.v1","round719_artifact_id":self.round719_artifact_id,"training_result_id":self.training_result_id,"preregistration_sha256":self.preregistration_sha256})


__all__=["Round721ExpandedContactPlanner"]

