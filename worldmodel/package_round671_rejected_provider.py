from __future__ import annotations
import argparse,json
from pathlib import Path
from src.round671_rejected_provider_packaging import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate10_rejected_provider_package_policy.json");p.add_argument("--gate9",type=Path,default=ROOT/"data/round-671-panda-protected-decision-evaluation-evidence.json");p.add_argument("--output",type=Path,default=ROOT/"data/round671-rejected-provider-package");a=p.parse_args();print(json.dumps(execute(ROOT,a.policy,a.gate9,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
