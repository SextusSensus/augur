#!/usr/bin/env python3
"""Build Round 635 arm/mobile embodiment fault matrix."""
from build_body_conditioned_safe_stop_hold import ROOT,SUPERVISOR_ARGS
from src.body_conditioned_embodiment_fault_matrix import build_fault_matrix_package
SAFE_ARGS=(ROOT/"packages/round-635-independent-supervisor-verdict",SUPERVISOR_ARGS,ROOT/"examples/round635_safe_response/policy.json")
if __name__=="__main__":
 result=build_fault_matrix_package(ROOT/"packages/round-635-safe-stop-hold-analysis",SAFE_ARGS,ROOT/"examples/round635_fault_matrix/matrix.json",ROOT/"packages/round-635-embodiment-fault-matrix");print(result["fault_matrix"]["fault_matrix_id"])
