#!/usr/bin/env python3
"""Build Round 636 signed external evidence submission intake."""
from pathlib import Path
from src.body_conditioned_external_evidence_intake import build_external_submission_package
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_external_submission_package(ROOT/"examples/round636_external_submission/submission-source.json",ROOT/"examples/round636_external_submission/trust.json",ROOT,ROOT/"packages/round-636-external-evidence-submission");print(result["submission"]["submission_id"])
