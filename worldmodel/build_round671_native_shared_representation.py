from __future__ import annotations
import argparse,json
from pathlib import Path
from src.native_shared_representation import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate2",type=Path,default=ROOT/"data/round-671-task-goal-ontology-evidence.json");p.add_argument("--policy",type=Path,default=ROOT/"specs/round671_gate3_native_shared_representation.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-671-native-shared-representation.json");a=p.parse_args();print(json.dumps(execute(a.gate2,a.policy,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
