from __future__ import annotations
import argparse,json
from pathlib import Path
from src.persistent_uncertain_scene_graph import compile_persistent_uncertain_scene_graph
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--gate1",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--observations",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();r=compile_persistent_uncertain_scene_graph(a.gate1,a.policy,a.observations);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r["persistent_uncertain_scene_graph_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
