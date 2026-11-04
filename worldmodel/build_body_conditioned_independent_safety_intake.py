#!/usr/bin/env python3
from pathlib import Path
from src.body_conditioned_independent_safety_intake import build_independent_safety_intake_package
if __name__=="__main__":
 root=Path(__file__).resolve().parent;result=build_independent_safety_intake_package(root/"packages/round-634-counterfactual-action-proposals",root/"packages/round-634-body-conditioned-environment-graph",root/"packages/round-634-environment-memory/final-state.json",root/"examples/round634_graph_adapter/adapter.json",root/"packages/round-634-reasoning-core-inference",root/"packages/round-633-body-conditioned-initial-checkpoint",root/"packages/round-631-body-conditioned-pytorch-binding",root/"examples/round631_body_conditioned_training/job.json",root/"examples/round634_reasoning_inference/inference.json",root/"examples/round634_counterfactual_action/request.json",root/"packages/round-635-independent-safety-intake");print(result["intake"]["intake_id"])
