from __future__ import annotations
import argparse,json
from pathlib import Path
from src.matched_scene_affordance_interventions import compile_matched_scene_affordance_interventions
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate4",type=Path,required=True);p.add_argument("--affordances",type=Path,required=True);p.add_argument("--scene",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_matched_scene_affordance_interventions(a.gate4,a.affordances,a.scene,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["matched_scene_affordance_intervention_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
