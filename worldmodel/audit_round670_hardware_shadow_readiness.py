from __future__ import annotations
import argparse,json
from pathlib import Path
from src.hardware_shadow_readiness_audit import execute
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--policy",type=Path,default=ROOT/"specs/round670_gate1_hardware_shadow_readiness_audit_policy.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-hardware-shadow-readiness-audit.json");a=p.parse_args();print(json.dumps(execute(ROOT,a.policy,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
