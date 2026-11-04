#!/usr/bin/env python3
"""Build Round 637 blind prediction commitment."""
from pathlib import Path
from src.body_conditioned_blind_prediction_commitment import build_blind_prediction_commitment
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_blind_prediction_commitment(ROOT/"examples/round637_blind_prediction/predictions.json",ROOT/"packages/round-637-evaluator-blind-challenge",ROOT/"packages/round-636-external-evidence-submission",ROOT/"packages/round-637-blind-prediction-commitment");print(result["commitment"]["prediction_commitment_id"])
