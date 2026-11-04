#!/usr/bin/env python3
"""Build Round 637 calibration/test lifecycle."""
from pathlib import Path
from src.body_conditioned_calibration_test_lifecycle import build_calibration_test_lifecycle
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_calibration_test_lifecycle(ROOT/"examples/round637_calibration_test_lifecycle/policy.json",ROOT/"packages/round-637-independent-blind-metrics",ROOT/"examples/round637_independent_metrics/policy.json",ROOT/"packages/round-637-evaluator-blind-challenge",ROOT/"packages/round-637-blind-prediction-commitment",ROOT/"packages/round-637-controlled-target-opening",ROOT/"packages/round-636-external-evidence-submission",ROOT/"packages/round-637-calibration-test-lifecycle");print(result["lifecycle"]["lifecycle_id"])
