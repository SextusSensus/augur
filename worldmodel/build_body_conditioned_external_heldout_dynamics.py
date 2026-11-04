#!/usr/bin/env python3
"""Build Round 636 Gate-4 target-hidden held-out dynamics qualification."""
from pathlib import Path
from build_body_conditioned_external_role_isolation import ROLE_ISOLATION_ARGS
from src.body_conditioned_external_heldout_dynamics import build_heldout_dynamics_package
ROOT=Path(__file__).resolve().parent
ROLE_PACKAGE_ARGS=(ROOT/"packages/round-636-external-role-isolation",*ROLE_ISOLATION_ARGS)
HELDOUT_ARGS=(ROOT/"examples/round636_heldout_dynamics/manifest.json",ROLE_PACKAGE_ARGS,ROOT/"packages/round-632-heldout-evaluation/test/request",ROOT/"packages/round-632-heldout-evaluation/test/submission",ROOT/"packages/round-632-arm-graph-batches",ROOT/"packages/round-632-heldout-evaluation/test/metric-report.json")
if __name__=="__main__":
 result=build_heldout_dynamics_package(*HELDOUT_ARGS,ROOT/"packages/round-636-external-heldout-dynamics");print(result["heldout_dynamics"]["heldout_dynamics_qualification_id"])
