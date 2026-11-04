from __future__ import annotations
import argparse,json
from pathlib import Path
from src.protected_decision_oracle import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--authorization",type=Path,default=ROOT/"data/round-669-protected-decision-oracle-authorization-evidence.json");p.add_argument("--gate9",type=Path,default=ROOT/"data/round-669-calibrated-planning-gate-evidence.json");p.add_argument("--inputs",type=Path,default=ROOT/"data/round-669-protected-decision-inputs.npz");p.add_argument("--constraints",type=Path,default=ROOT/"specs/round669_gate3_train_only_decision_dataset_policy.json");p.add_argument("--outcomes",type=Path,default=ROOT/"data/round-669-protected-decision-outcomes.npz");p.add_argument("--output",type=Path,default=ROOT/"data/round-669-protected-decision-oracle.json");a=p.parse_args();print(json.dumps(execute(a.authorization,a.gate9,a.inputs,a.constraints,a.outcomes,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
