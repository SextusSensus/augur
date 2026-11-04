#!/usr/bin/env python3
"""Build Round 636 Gate-3 external held-out role isolation qualification."""
from pathlib import Path
from build_body_conditioned_external_checkpoint_lineage import CHECKPOINT_ARGS
from src.body_conditioned_external_role_isolation import build_role_isolation_package
ROOT=Path(__file__).resolve().parent
ROLE_ISOLATION_ARGS=(ROOT/"examples/round636_role_isolation/manifest.json",ROOT/"packages/round-636-external-checkpoint-qualification",ROOT/"packages/round-636-external-evidence-submission",ROOT/"examples/round636_external_submission/trust.json",CHECKPOINT_ARGS,ROOT/"packages/round-632-arm-sequential-graph-dataset")
if __name__=="__main__":
 result=build_role_isolation_package(*ROLE_ISOLATION_ARGS,ROOT/"packages/round-636-external-role-isolation");print(result["role_isolation"]["role_isolation_qualification_id"])
