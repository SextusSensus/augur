from __future__ import annotations
import argparse,json
from pathlib import Path
from src.round671_negative_completion_seal import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate10_replay_and_seal_policy.json");p.add_argument("--replay",type=Path,default=ROOT/"data/round-671-complete-replay-evidence.json");p.add_argument("--package",type=Path,default=ROOT/"data/round-671-rejected-provider-package-evidence.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-671-negative-completion-seal.json");a=p.parse_args();print(json.dumps(execute(ROOT,a.policy,a.replay,a.package,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
