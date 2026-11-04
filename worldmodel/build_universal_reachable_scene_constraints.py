from __future__ import annotations
import argparse,json
from pathlib import Path
from src.universal_reachable_scene_constraints import compile_universal_reachable_scene_constraints
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate6",type=Path,required=True);p.add_argument("--reachable-scenes",type=Path,required=True);p.add_argument("--affordances",type=Path,required=True);p.add_argument("--scene",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_universal_reachable_scene_constraints(a.gate6,a.reachable_scenes,a.affordances,a.scene,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["universal_reachable_scene_constraint_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
