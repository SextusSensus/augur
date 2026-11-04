from __future__ import annotations
import argparse,json
from pathlib import Path
from src.task_goal_ontology import execute
ROOT=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--gate1",type=Path,default=ROOT/"data/round-671-multitask-asset-audit-evidence.json");p.add_argument("--ontology",type=Path,default=ROOT/"specs/round671_gate2_task_goal_ontology.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-671-task-goal-ontology.json");a=p.parse_args();print(json.dumps(execute(a.gate1,a.ontology,a.output),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
