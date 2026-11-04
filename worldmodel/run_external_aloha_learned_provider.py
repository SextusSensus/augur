from __future__ import annotations
import argparse,json
from pathlib import Path
from src.external_aloha_learned_provider import run_external_aloha_learned_provider
from src.variable_scene_reasoning_contract import canonical
def main()->int:
 p=argparse.ArgumentParser(description="Run the packaged Round 659 learned provider on structured state/action input.");p.add_argument("--package-root",type=Path,default=Path("examples/round659_external_aloha_training/package"));p.add_argument("--request",type=Path,default=Path("examples/round659_external_aloha_training/provider-request.json"));p.add_argument("--output",type=Path);a=p.parse_args();result=run_external_aloha_learned_provider(a.package_root,a.request);payload=canonical(result);a.output.parent.mkdir(parents=True,exist_ok=True) if a.output else None;a.output.write_bytes(payload) if a.output else None;print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
