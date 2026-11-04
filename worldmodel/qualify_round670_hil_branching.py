from __future__ import annotations
import argparse,json
from pathlib import Path
from src.hil_branch_qualification import qualify
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--external-qualification",type=Path,required=True);p.add_argument("--trace-manifest",type=Path,required=True);p.add_argument("--hil-manifest",type=Path,required=True);p.add_argument("--contract",type=Path,default=ROOT/"specs/round670_gate8_hil_branch_qualification_contract.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-hil-branch-qualification.json");a=p.parse_args();result=qualify(json.loads(a.external_qualification.read_text()),json.loads(a.trace_manifest.read_text()),json.loads(a.hil_manifest.read_text()),a.hil_manifest,json.loads(a.contract.read_text()));a.output.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
