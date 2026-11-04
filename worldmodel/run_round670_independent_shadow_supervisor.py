from __future__ import annotations
import argparse,json
from pathlib import Path
from src.independent_shadow_supervisor import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate3",type=Path,default=ROOT/"data/round-670-nondispatching-shadow-proposal-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round670_gate4_independent_shadow_supervisor_policy.json");p.add_argument("--input",type=Path,default=ROOT/"data/round-670-canonical-hardware-shadow-input.json");p.add_argument("--proposal",type=Path,default=ROOT/"data/round-670-hardware-shadow-proposal.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-independent-shadow-supervisor-verdict.json");a=p.parse_args();print(json.dumps(execute(a.gate3,a.policy,a.input,a.proposal,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
