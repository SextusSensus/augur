from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multitask_stress_evaluation import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--predecessor",type=Path,default=ROOT/"data/round-671-whole-embodiment-protected-evaluation-evidence.json");p.add_argument("--calibration-evidence",type=Path,default=ROOT/"data/round-671-development-calibration-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate8_stress_protected_evaluation_policy.json");p.add_argument("--bundle",type=Path,default=ROOT/"data/round671-development-tensors");p.add_argument("--models",type=Path,default=ROOT/"data/round671-multitask-models");p.add_argument("--prior",type=Path,default=ROOT/"data/round-665-panda-push-analytic-prior.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-671-stress-protected-evaluation.json");a=p.parse_args();print(json.dumps(execute(ROOT,a.predecessor,a.calibration_evidence,a.policy,a.bundle,a.models,a.prior,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
