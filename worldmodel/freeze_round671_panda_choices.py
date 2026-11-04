from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multitask_panda_decision_choices import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate8",type=Path,default=ROOT/"data/round-671-stress-protected-evaluation-evidence.json");p.add_argument("--calibration",type=Path,default=ROOT/"data/round-671-development-calibration-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate9_panda_protected_decision_policy.json");p.add_argument("--bundle",type=Path,default=ROOT/"data/round671-development-tensors");p.add_argument("--models",type=Path,default=ROOT/"data/round671-multitask-models");p.add_argument("--prior",type=Path,default=ROOT/"data/round-665-panda-push-analytic-prior.json");p.add_argument("--output-npz",type=Path,default=ROOT/"data/round-671-panda-preoutcome-choices.npz");p.add_argument("--output-json",type=Path,default=ROOT/"data/round-671-panda-preoutcome-choices.json");a=p.parse_args();print(json.dumps(execute(ROOT,a.gate8,a.calibration,a.policy,a.bundle,a.models,a.prior,a.output_npz,a.output_json),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
