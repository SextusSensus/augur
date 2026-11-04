from __future__ import annotations
import json
from pathlib import Path
import torch
from .round688_residual_dynamics import ResidualSuccessorModel
from .round689_corrected_feature_builder import CorrectedFeatureBuilder
class Round691CorrectedFeatureBuilder(CorrectedFeatureBuilder):
 def __init__(self,root:Path):
  self.root=Path(root);tr=json.loads((self.root/"build-round691-aggregated-residual-training/training-result.json").read_text());tv=json.loads((self.root/"build-round691-aggregated-residual-training/training-verification.json").read_text())
  if tv.get("status")!="passed":raise ValueError("Round 691 residual training differs")
  self.members=[]
  for row in tr["runs"]:
   c=torch.load(self.root/row["checkpoint_path"],map_location="cpu",weights_only=False);m=ResidualSuccessorModel();m.load_state_dict(c["model_state_dict"],strict=True);m.eval();self.members.append((m,c["input_mean"].numpy(),c["input_scale"].numpy(),c["residual_mean"].numpy(),c["residual_scale"].numpy()))
  self.artifact_id=tr["result_id"]
__all__=["Round691CorrectedFeatureBuilder"]
