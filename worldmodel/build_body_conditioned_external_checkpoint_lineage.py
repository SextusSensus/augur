#!/usr/bin/env python3
"""Build Round 636 external checkpoint lineage qualification."""
from pathlib import Path
from src.body_conditioned_external_checkpoint_lineage import build_checkpoint_qualification_package
ROOT=Path(__file__).resolve().parent
CHECKPOINT_ARGS=(ROOT/"packages/round-633-body-conditioned-initial-checkpoint",ROOT/"packages/round-633-body-conditioned-execution-bundle",ROOT/"packages/round-633-body-conditioned-training-recipe",ROOT/"packages/round-633-body-conditioned-train-normalization",ROOT/"packages/round-633-body-conditioned-sampler-plan",ROOT/"packages/round-633-body-conditioned-optimizer-state")
if __name__=="__main__":
 result=build_checkpoint_qualification_package(ROOT/"packages/round-636-external-evidence-submission",ROOT/"examples/round636_external_submission/trust.json",CHECKPOINT_ARGS,ROOT/"packages/round-636-external-checkpoint-qualification");print(result["checkpoint_qualification"]["checkpoint_qualification_id"])
