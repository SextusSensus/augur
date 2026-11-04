from __future__ import annotations
import argparse,json
from pathlib import Path
from src.protected_hil_decision_evaluation import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--preregistration",type=Path,default=ROOT/"data/round-670-protected-hil-decision-evaluation-preregistration-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round670_gate9_protected_hil_decision_evaluation_preregistration.json");p.add_argument("--roles",type=Path,required=True);p.add_argument("--choice-manifest",type=Path,required=True);p.add_argument("--choices",type=Path,required=True);p.add_argument("--outcome-verification",type=Path,required=True);p.add_argument("--outcomes",type=Path,required=True);p.add_argument("--output",type=Path,default=ROOT/"data/round-670-protected-hil-decision-evaluation.json");a=p.parse_args();result=execute(a.preregistration,a.policy,a.roles,a.choice_manifest,a.choices,a.outcome_verification,a.outcomes,a.output);print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
