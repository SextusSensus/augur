from __future__ import annotations
import argparse,json
from pathlib import Path
from src.robust_scene_action_selection import compile_robust_scene_action_selection
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate7",type=Path,required=True);p.add_argument("--constraints",type=Path,required=True);p.add_argument("--reachable-scenes",type=Path,required=True);p.add_argument("--affordances",type=Path,required=True);p.add_argument("--interventions",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_robust_scene_action_selection(a.gate7,a.constraints,a.reachable_scenes,a.affordances,a.interventions,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["robust_scene_action_selection_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
