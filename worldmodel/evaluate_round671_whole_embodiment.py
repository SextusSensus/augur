from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multitask_whole_embodiment_evaluation import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--predecessor",type=Path,default=ROOT/"data/round-671-whole-task-protected-evaluation-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate8_whole_embodiment_protected_evaluation_policy.json");p.add_argument("--representation",type=Path,default=ROOT/"specs/round671_gate3_native_shared_representation.json");p.add_argument("--models",type=Path,default=ROOT/"data/round671-multitask-models");p.add_argument("--output",type=Path,default=ROOT/"data/round-671-whole-embodiment-protected-evaluation.json");a=p.parse_args();print(json.dumps(execute(ROOT,a.predecessor,a.policy,a.representation,a.models,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
