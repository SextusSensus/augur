from __future__ import annotations
import argparse,json
from pathlib import Path
from src.round672_multiaxis_roles_structural_witness import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--policy",type=Path,default=ROOT/"specs/round672_gate4_multiaxis_roles_structural_witness.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-672-multiaxis-roles-structural-witness.json");a=p.parse_args();print(json.dumps(execute(ROOT,a.policy,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
