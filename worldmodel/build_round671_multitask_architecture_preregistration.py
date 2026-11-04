from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multitask_architecture_preregistration import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate4",type=Path,default=ROOT/"data/round-671-multiaxis-role-commitment-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate5_multitask_architecture_training_preregistration.json");p.add_argument("--architecture",type=Path,default=ROOT/"src/typed_token_dynamics_v2.py");p.add_argument("--output",type=Path,default=ROOT/"data/round-671-multitask-architecture-preregistration.json");a=p.parse_args();print(json.dumps(execute(a.gate4,a.policy,a.architecture,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
