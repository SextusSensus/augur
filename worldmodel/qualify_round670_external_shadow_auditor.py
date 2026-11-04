from __future__ import annotations
import argparse,json
from pathlib import Path
from src.external_shadow_auditor_qualification import qualify
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--intake",type=Path,default=ROOT/"data/round-670-external-shadow-trace-intake.json");p.add_argument("--manifest",type=Path,default=ROOT/"examples/round670_hardware_shadow/external_submission/submission.json");p.add_argument("--approval",type=Path,default=ROOT/"examples/round670_hardware_shadow/external_submission/external-auditor-approval.json");p.add_argument("--registry",type=Path,default=ROOT/"specs/round670_gate7_external_auditor_trust_registry.json");p.add_argument("--contract",type=Path,default=ROOT/"specs/round670_gate7_external_auditor_qualification_contract.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-external-shadow-auditor-qualification.json");a=p.parse_args();result=qualify(json.loads(a.intake.read_text()),json.loads(a.manifest.read_text()),json.loads(a.approval.read_text()),json.loads(a.registry.read_text()),json.loads(a.contract.read_text()));a.output.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
