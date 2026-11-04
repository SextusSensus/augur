#!/usr/bin/env python3
"""Build Round 636 Gate-8 model-external qualification verdict."""
from pathlib import Path
from build_body_conditioned_external_checkpoint_lineage import CHECKPOINT_ARGS
from build_body_conditioned_external_role_isolation import ROLE_ISOLATION_ARGS
from build_body_conditioned_external_heldout_dynamics import HELDOUT_ARGS
from build_body_conditioned_external_calibration_support import CALIBRATION_ARGS
from build_body_conditioned_external_paired_traces import PAIRED_TRACE_ARGS
from build_body_conditioned_external_stop_braking import STOP_BRAKING_ARGS
from src.body_conditioned_external_qualification_verdict import build_qualification_verdict_package
ROOT=Path(__file__).resolve().parent
VERDICT_EVIDENCE_ARGS={"training_lineage":(ROOT/"packages/round-636-external-checkpoint-qualification",ROOT/"packages/round-636-external-evidence-submission",ROOT/"examples/round636_external_submission/trust.json",CHECKPOINT_ARGS),"external_role_evidence":(ROOT/"packages/round-636-external-role-isolation",*ROLE_ISOLATION_ARGS),"heldout_dynamics":(ROOT/"packages/round-636-external-heldout-dynamics",*HELDOUT_ARGS),"calibration_support":(ROOT/"packages/round-636-external-calibration-support",*CALIBRATION_ARGS),"paired_hardware_traces":(ROOT/"packages/round-636-external-paired-traces",*PAIRED_TRACE_ARGS),"independent_stop_braking":(ROOT/"packages/round-636-external-stop-braking",*STOP_BRAKING_ARGS)}
VERDICT_ARGS=(ROOT/"examples/round636_qualification_verdict/policy.json",VERDICT_EVIDENCE_ARGS)
if __name__=="__main__":
 result=build_qualification_verdict_package(*VERDICT_ARGS,ROOT/"packages/round-636-external-qualification-verdict");print(result["qualification_verdict"]["qualification_verdict_id"])
