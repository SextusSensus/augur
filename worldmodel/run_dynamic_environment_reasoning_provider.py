from __future__ import annotations
import argparse,json
from pathlib import Path
from src.dynamic_environment_reasoning_provider import compile_dynamic_environment_reasoning
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate8",type=Path,required=True);p.add_argument("--selection",type=Path,required=True);p.add_argument("--base-scene",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_dynamic_environment_reasoning(a.gate8,a.selection,a.base_scene,a.policy,a.request);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["dynamic_environment_reasoning_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
