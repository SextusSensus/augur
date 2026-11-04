from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multitask_role_commitment import execute
ROOT=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser(); p.add_argument("--gate3",type=Path,default=ROOT/"data/round-671-native-shared-representation-evidence.json"); p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate4_multiaxis_role_commitment_policy.json"); p.add_argument("--output",type=Path,default=ROOT/"data/round-671-multiaxis-role-commitment.json"); a=p.parse_args(); print(json.dumps(execute(ROOT,a.gate3,a.policy,a.output),indent=2)); return 0
if __name__=="__main__": raise SystemExit(main())
