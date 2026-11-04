#!/usr/bin/env python3
"""Build Round 637 evaluator-controlled target opening."""
from pathlib import Path
from src.body_conditioned_controlled_target_opening import build_controlled_target_opening
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_controlled_target_opening(ROOT/"examples/round637_target_opening/request.json",ROOT/"examples/round637_blind_challenge/policy.json",ROOT,ROOT/"packages/round-637-evaluator-blind-challenge",ROOT/"packages/round-637-blind-prediction-commitment",ROOT/"packages/round-636-external-evidence-submission",ROOT/"packages/round-637-controlled-target-opening");print(result["opening"]["target_opening_receipt"])
