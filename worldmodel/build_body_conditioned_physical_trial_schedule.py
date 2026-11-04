#!/usr/bin/env python3
"""Build Round 637 evaluator-owned physical trial schedule."""
from pathlib import Path
from src.body_conditioned_physical_trial_schedule import build_physical_trial_schedule
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_physical_trial_schedule(ROOT/"examples/round637_physical_trial_schedule/policy.json",ROOT/"packages/round-637-calibration-test-lifecycle",ROOT/"examples/round637_calibration_test_lifecycle/policy.json",ROOT/"packages/round-637-independent-blind-metrics",ROOT/"examples/round637_independent_metrics/policy.json",ROOT/"packages/round-637-evaluator-blind-challenge",ROOT/"packages/round-637-blind-prediction-commitment",ROOT/"packages/round-637-controlled-target-opening",ROOT/"packages/round-636-external-evidence-submission",ROOT/"packages/round-637-physical-trial-schedule");print(result["schedule"]["schedule_id"])
