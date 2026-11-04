#!/usr/bin/env python3
"""Build Round 637 independent evidence verdict."""
from pathlib import Path
from src.body_conditioned_independent_evidence_verdict import build_independent_evidence_verdict
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
 result=build_independent_evidence_verdict(ROOT/"examples/round637_independent_verdict/policy.json",ROOT,ROOT/"packages/round-637-independent-evidence-verdict");print(result["verdict"]["qualification_verdict_id"])
