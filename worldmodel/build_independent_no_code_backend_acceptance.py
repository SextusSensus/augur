#!/usr/bin/env python3
"""Build the independent no-code implementation acceptance report."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from src.independent_no_code_backend_acceptance import build_acceptance
ROOT=Path(__file__).resolve().parent
DEFAULT=[ROOT/f"data/round-640-{name}-evidence.json" for name in ["builtin-architecture-contract","canonical-trajectory-tensorizer","builtin-physical-recurrent-model","platform-owned-training-engine","platform-owned-initial-checkpoint","platform-owned-evaluation-lifecycle","platform-owned-compute-portability","platform-owned-single-command-job"]]
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,default=ROOT/"examples/round640_no_code_acceptance/policy.json");p.add_argument("--evidence",type=Path,nargs=8,default=DEFAULT);p.add_argument("--output",type=Path,default=ROOT/"packages/round-640-independent-no-code-backend-acceptance");a=p.parse_args();paths={f"gate_{i+1}":path for i,path in enumerate(a.evidence)};r=build_acceptance(a.source,paths,a.output)["report"];print(json.dumps({"status":"pass","acceptance_report_id":r["acceptance_report_id"],"implementation_verdict":r["implementation_verdict"],"full_journey_verdict":r["full_journey_verdict"],"user_callbacks_required":r["user_callbacks_required"],"actual_training_executed":r["actual_training_executed"]},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
