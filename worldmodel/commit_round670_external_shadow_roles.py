from __future__ import annotations
import argparse,json
from pathlib import Path
from src.external_shadow_auditor_qualification import deterministic_role_assignment,qualify
from src.hardware_telemetry_contract import canonicalize
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--intake",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--approval",type=Path,required=True);p.add_argument("--registry",type=Path,default=ROOT/"specs/round670_gate7_external_auditor_trust_registry.json");p.add_argument("--contract",type=Path,default=ROOT/"specs/round670_gate7_external_auditor_qualification_contract.json");p.add_argument("--telemetry-policy",type=Path,default=ROOT/"specs/round670_gate2_hardware_telemetry_contract.json");p.add_argument("--output",type=Path,default=ROOT/"data/round-670-external-shadow-protected-role-commitment.json");a=p.parse_args();intake=json.loads(a.intake.read_text());manifest=json.loads(a.manifest.read_text());approval=json.loads(a.approval.read_text());registry=json.loads(a.registry.read_text());contract=json.loads(a.contract.read_text());qualification=qualify(intake,manifest,approval,registry,contract)
 if qualification["status"]!="externally_qualified":raise ValueError("cryptographically trusted external qualification is required before roles")
 input_path=(a.manifest.parent/manifest["artifacts"]["input_batches"]["path"]).resolve();input_path.relative_to(a.manifest.parent.resolve());telemetry_policy=json.loads(a.telemetry_policy.read_text());receipts=[]
 for line in input_path.read_text().splitlines():receipts.append(canonicalize(json.loads(line),telemetry_policy)["shadow_input_receipt_id"])
 result=deterministic_role_assignment(qualification,receipts,contract);a.output.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
