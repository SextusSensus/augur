from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multitask_training_execution import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate5",type=Path,default=ROOT/"data/round-671-multitask-architecture-preregistration-evidence.json");p.add_argument("--tensor-evidence",type=Path,default=ROOT/"data/round-671-development-tensorization-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate6_training_execution_policy.json");p.add_argument("--bundle",type=Path,default=ROOT/"data/round671-development-tensors");p.add_argument("--output",type=Path,default=ROOT/"data/round671-multitask-models");a=p.parse_args();print(json.dumps(execute(ROOT,a.gate5,a.tensor_evidence,a.policy,a.bundle,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
