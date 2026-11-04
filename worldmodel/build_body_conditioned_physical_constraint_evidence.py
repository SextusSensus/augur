#!/usr/bin/env python3
"""Build Round 635 physical-constraint evidence package."""
from pathlib import Path
from src.body_conditioned_physical_constraint_evidence import build_physical_evidence_package
ROOT=Path(__file__).resolve().parent;MEMORY=ROOT/"packages/round-634-environment-memory/final-state.json"
INTAKE_ARGS=(ROOT/"packages/round-634-counterfactual-action-proposals",ROOT/"packages/round-634-body-conditioned-environment-graph",MEMORY,ROOT/"examples/round634_graph_adapter/adapter.json",ROOT/"packages/round-634-reasoning-core-inference",ROOT/"packages/round-633-body-conditioned-initial-checkpoint",ROOT/"packages/round-631-body-conditioned-pytorch-binding",ROOT/"examples/round631_body_conditioned_training/job.json",ROOT/"examples/round634_reasoning_inference/inference.json",ROOT/"examples/round634_counterfactual_action/request.json")
RESOLUTION_ARGS=(ROOT/"packages/round-635-independent-safety-intake",INTAKE_ARGS,ROOT/"packages/round-635-trusted-action-registry",ROOT/"examples/round635_safety_action_registry/trust.json")
REVALIDATION_ARGS=(ROOT/"packages/round-635-independent-action-resolution",RESOLUTION_ARGS,MEMORY,MEMORY,ROOT/"examples/round635_safety_revalidation/policy.json")
ELIGIBILITY_ARGS=(ROOT/"packages/round-635-safety-state-revalidation",REVALIDATION_ARGS,ROOT/"packages/round-633-body-conditioned-initial-checkpoint/checkpoint.json",ROOT/"packages/round-634-reasoning-core-inference/status.json",ROOT/"examples/round635_safety_eligibility/policy.json",ROOT/"examples/round635_safety_eligibility/evidence.json")
if __name__=="__main__":
 result=build_physical_evidence_package(ROOT/"packages/round-635-support-uncertainty-eligibility",ELIGIBILITY_ARGS,ROOT/"packages/round-635-safety-state-revalidation",REVALIDATION_ARGS,ROOT/"examples/round635_physical_constraints/policy.json",ROOT/"examples/round635_physical_constraints/evidence.json",ROOT/"packages/round-635-physical-constraint-evidence");print(result["physical_evidence"]["physical_evidence_id"])
