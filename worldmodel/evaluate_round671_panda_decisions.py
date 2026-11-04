from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multitask_panda_decision_evaluation import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate9_panda_protected_decision_policy.json");p.add_argument("--choices-json",type=Path,default=ROOT/"data/round-671-panda-preoutcome-choices.json");p.add_argument("--choices-npz",type=Path,default=ROOT/"data/round-671-panda-preoutcome-choices.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-671-panda-protected-decision-evaluation.json");a=p.parse_args();print(json.dumps(execute(ROOT,a.policy,a.choices_json,a.choices_npz,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
