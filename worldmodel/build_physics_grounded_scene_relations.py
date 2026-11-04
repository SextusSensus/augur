from __future__ import annotations
import argparse,json
from pathlib import Path
from src.physics_grounded_scene_relations import compile_physics_grounded_scene_relations
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate2",type=Path,required=True);p.add_argument("--scene",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_physics_grounded_scene_relations(a.gate2,a.scene,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["physics_grounded_scene_relation_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
