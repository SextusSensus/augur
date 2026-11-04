from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from .round678_round676_adapter import FrozenRound676EnsembleAdapter
from .round685_integrated_set_scorer import IntegratedSetScorer
from .round685_set_ranker import SharedCandidateSetRanker
class Round686IntegratedSetScorer(IntegratedSetScorer):
 def __init__(self,root:Path):
  self.root=Path(root);fd=self.root/"data/round686-regret-sensitive-features";td=self.root/"build-round686-regret-set-ranker-training";ed=self.root/"build-round686-regret-set-ranker-evaluation";v=json.loads((fd/"verification.json").read_text());tr=json.loads((td/"training-result.json").read_text());tv=json.loads((td/"training-verification.json").read_text());cal=json.loads((ed/"calibration.json").read_text())
  if v.get("status")!="passed" or tv.get("status")!="passed" or cal.get("status")!="calibration_frozen_round687_and_684_unopened":raise ValueError("Round 686 scorer prerequisite differs")
  with np.load(fd/"features.npz",allow_pickle=False) as s:self.mean=s["feature_mean"].astype(np.float64);self.scale=s["feature_scale"].astype(np.float64)
  self.dynamics=FrozenRound676EnsembleAdapter(self.root);self.models=[];self.means=[];self.scales=[]
  for row in tr["runs"]:
   c=torch.load(self.root/row["checkpoint_path"],map_location="cpu",weights_only=False);m=SharedCandidateSetRanker();m.load_state_dict(c["model_state_dict"],strict=True);m.eval();self.models.append(m);self.means.append(c["utility_mean"].numpy());self.scales.append(c["utility_scale"].numpy())
  self.temperature=float(cal["temperature"]);self.penalty=float(cal["robust_penalty"]);self.artifact_id=cal["calibration_id"]
__all__=["Round686IntegratedSetScorer"]
