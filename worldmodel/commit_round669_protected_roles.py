from __future__ import annotations
import argparse,json
from pathlib import Path
from src.protected_role_commitment import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--policy",type=Path,default=ROOT/"specs/round669_gate5_protected_role_policy.json");p.add_argument("--gate4",type=Path,default=ROOT/"data/round-669-train-only-value-cross-validation-evidence.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-669-protected-role-commitment.json");a=p.parse_args();print(json.dumps(execute(a.policy,a.gate4,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
