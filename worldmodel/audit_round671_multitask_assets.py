from __future__ import annotations
import argparse,json
from pathlib import Path
from src.multitask_asset_audit import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate1_multitask_asset_audit_policy.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-671-multitask-asset-audit.json");a=p.parse_args();print(json.dumps(execute(ROOT,a.policy,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
