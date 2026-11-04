#!/usr/bin/env python3
"""Build Round 637 evaluator-owned blind challenge."""
from pathlib import Path
from src.body_conditioned_evaluator_blind_challenge import build_evaluator_blind_challenge
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_evaluator_blind_challenge(ROOT/"examples/round637_blind_challenge/policy.json",ROOT,ROOT/"packages/round-636-external-evidence-submission",ROOT/"packages/round-637-evaluator-blind-challenge");print(result["challenge"]["challenge_receipt"])
