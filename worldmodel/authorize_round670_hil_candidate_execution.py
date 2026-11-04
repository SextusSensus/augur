from __future__ import annotations
import argparse,json
from pathlib import Path
from src.hil_candidate_outcome_custody import authorize
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--hil-qualification",type=Path,required=True);p.add_argument("--roles",type=Path,required=True);p.add_argument("--request",type=Path,required=True);p.add_argument("--contract",type=Path,default=ROOT/"specs/round670_gate8_hil_candidate_outcome_custody_contract.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-hil-candidate-execution-authorization.json");a=p.parse_args();result=authorize(json.loads(a.hil_qualification.read_text()),json.loads(a.roles.read_text()),json.loads(a.request.read_text()),json.loads(a.contract.read_text()));a.output.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
