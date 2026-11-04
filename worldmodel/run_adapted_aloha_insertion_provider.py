from __future__ import annotations
import argparse,json
from pathlib import Path
from src.adapted_aloha_insertion_provider import run_adapted_aloha_insertion_provider
from src.variable_scene_reasoning_contract import canonical
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--package-root",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--output",type=Path);a=p.parse_args();result=run_adapted_aloha_insertion_provider(a.package_root,a.request);payload=canonical(result);a.output.parent.mkdir(parents=True,exist_ok=True) if a.output else None;a.output.write_bytes(payload) if a.output else None;print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
