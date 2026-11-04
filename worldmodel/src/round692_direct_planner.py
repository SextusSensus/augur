from __future__ import annotations
from pathlib import Path
from .round690_direct_corrected_planner import DirectCorrectedModelPlanner
from .round691_corrected_feature_builder import Round691CorrectedFeatureBuilder
class Round692DirectPlanner(DirectCorrectedModelPlanner):
 def __init__(self,root:Path):
  self.root=Path(root);from .round678_round676_adapter import FrozenRound676EnsembleAdapter
  self.dynamics=FrozenRound676EnsembleAdapter(self.root);self.builder=Round691CorrectedFeatureBuilder(self.root);self.artifact_id=self.builder.artifact_id
__all__=["Round692DirectPlanner"]
