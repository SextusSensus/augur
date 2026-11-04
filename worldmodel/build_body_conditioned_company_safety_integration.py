#!/usr/bin/env python3
"""Build configuration-only Round 635 company safety integration."""
from build_body_conditioned_embodiment_fault_matrix import ROOT,SAFE_ARGS
from src.body_conditioned_company_safety_integration import build_company_safety_package
FAULT_ARGS=(ROOT/"packages/round-635-safe-stop-hold-analysis",SAFE_ARGS,ROOT/"examples/round635_fault_matrix/matrix.json")
if __name__=="__main__":
 result=build_company_safety_package(ROOT/"examples/round635_company_safety/integration.json",ROOT,ROOT/"packages/round-635-embodiment-fault-matrix",FAULT_ARGS,ROOT/"packages/round-635-company-safety-integration");print(result["integration"]["integration_id"])
