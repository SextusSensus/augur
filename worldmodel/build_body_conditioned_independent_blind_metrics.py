#!/usr/bin/env python3
"""Build Round 637 independent blind metric report."""
from pathlib import Path
from src.body_conditioned_independent_blind_metrics import build_independent_blind_metric_report
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_independent_blind_metric_report(ROOT/"examples/round637_independent_metrics/policy.json",ROOT/"packages/round-637-evaluator-blind-challenge",ROOT/"packages/round-637-blind-prediction-commitment",ROOT/"packages/round-637-controlled-target-opening",ROOT/"packages/round-636-external-evidence-submission",ROOT/"packages/round-637-independent-blind-metrics");print(result["report"]["metric_report_id"])
