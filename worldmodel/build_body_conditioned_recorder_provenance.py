#!/usr/bin/env python3
"""Build Round 637 recorder provenance contracts."""
from pathlib import Path
from src.body_conditioned_recorder_provenance import build_recorder_provenance_contracts
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 args=(ROOT/"packages/round-637-calibration-test-lifecycle",ROOT/"examples/round637_calibration_test_lifecycle/policy.json",ROOT/"packages/round-637-independent-blind-metrics",ROOT/"examples/round637_independent_metrics/policy.json",ROOT/"packages/round-637-evaluator-blind-challenge",ROOT/"packages/round-637-blind-prediction-commitment",ROOT/"packages/round-637-controlled-target-opening",ROOT/"packages/round-636-external-evidence-submission")
 result=build_recorder_provenance_contracts(ROOT/"examples/round637_recorder_provenance/policy.json",ROOT/"packages/round-637-physical-trial-schedule",ROOT/"examples/round637_physical_trial_schedule/policy.json",*args,output=ROOT/"packages/round-637-recorder-provenance");print(result["contracts"]["contract_set_id"])
