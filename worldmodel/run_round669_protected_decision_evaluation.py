from __future__ import annotations
import argparse, json
from pathlib import Path
from src.protected_decision_evaluation import execute
ROOT = Path(__file__).resolve().parent
def main() -> int:
    p=argparse.ArgumentParser()
    p.add_argument("--authorization",type=Path,default=ROOT/"data/round-669-protected-decision-evaluation-authorization-evidence.json")
    p.add_argument("--preregistration",type=Path,default=ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json")
    p.add_argument("--gate9",type=Path,default=ROOT/"data/round-669-calibrated-planning-gate.json")
    p.add_argument("--oracle",type=Path,default=ROOT/"data/round-669-protected-decision-oracle.json")
    p.add_argument("--inputs",type=Path,default=ROOT/"data/round-669-protected-decision-inputs.npz")
    p.add_argument("--choices",type=Path,default=ROOT/"data/round-669-protected-preoutcome-predictions-and-choices.npz")
    p.add_argument("--outcomes",type=Path,default=ROOT/"data/round-669-protected-decision-outcomes.npz")
    p.add_argument("--output",type=Path,default=ROOT/"data/round-669-protected-decision-evaluation.json")
    a=p.parse_args(); print(json.dumps(execute(a.authorization,a.preregistration,a.gate9,a.oracle,a.inputs,a.choices,a.outcomes,a.output),indent=2)); return 0
if __name__=="__main__": raise SystemExit(main())
