from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multitask_development_tensorization import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate5",type=Path,default=ROOT/"data/round-671-multitask-architecture-preregistration-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate6_development_tensorization_policy.json");p.add_argument("--representation",type=Path,default=ROOT/"specs/round671_gate3_native_shared_representation.json");p.add_argument("--prior",type=Path,default=ROOT/"data/round-665-panda-push-analytic-prior.json");p.add_argument("--output",type=Path,default=ROOT/"data/round671-development-tensors");a=p.parse_args();print(json.dumps(execute(ROOT,a.gate5,a.policy,a.representation,a.prior,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
