from __future__ import annotations
import argparse,json
from pathlib import Path
from src.round672_fresh_source_support_audit import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--policy",type=Path,default=ROOT/"specs/round672_gate2_fresh_source_support_audit_policy.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-672-fresh-source-support-audit.json");a=p.parse_args();print(json.dumps(execute(ROOT,a.policy,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
