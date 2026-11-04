from __future__ import annotations
import argparse,json
from pathlib import Path
from src.joint_continuous_reachable_scenes import compile_joint_continuous_reachable_scenes
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate5",type=Path,required=True);p.add_argument("--interventions",type=Path,required=True);p.add_argument("--scene",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_joint_continuous_reachable_scenes(a.gate5,a.interventions,a.scene,a.policy);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["joint_continuous_reachable_scene_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
