#!/usr/bin/env python3
"""Gate-9 signed untrained export and authority-boundary audit."""
from __future__ import annotations
import argparse, json, shutil, sys, tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_export_preparation import EVIDENCE_NAMES,build_export_package,inspect_export_package,sha
from src.contracts import ContractValidationError
L=ROOT/"packages/round-633-body-conditioned-evaluation-lifecycle";S=ROOT/"packages/round-633-body-conditioned-validation-selection";C=ROOT/"packages/round-633-body-conditioned-initial-checkpoint";R=ROOT/"packages/round-633-body-conditioned-training-recipe";D=ROOT/"data";P=ROOT/"packages/round-633-body-conditioned-export-fixture"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except ContractValidationError:return True
 return False
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path);args=ap.parse_args();current=inspect_export_package(P);controls={}
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round633-export-") as td:
  t=Path(td);a=build_export_package(L,S,C,R,D,t/"a");b=build_export_package(L,S,C,R,D,t/"b");deterministic=all((t/"a"/x.name).read_bytes()==(t/"b"/x.name).read_bytes()==(P/x.name).read_bytes() for x in (t/"a").iterdir())
  for name,file,mut in (("weights_tamper_refused","model.safetensors",b"bad"),("manifest_tamper_refused","export-manifest.json",b"{}\n"),("signature_tamper_refused","signature.json",b"{}\n"),("card_tamper_refused","MODEL_CARD.md",b"bad")):
   q=t/name;shutil.copytree(P,q);(q/file).write_bytes(mut);controls[name]=refused(lambda p=q:inspect_export_package(p))
  q=t/"authority";shutil.copytree(P,q);runtime=json.loads((q/"runtime-manifest.json").read_text());runtime["deployable"]=True;(q/"runtime-manifest.json").write_text(json.dumps(runtime));controls["authority_escalation_refused"]=refused(lambda:inspect_export_package(q))
  bad=t/"bad-evidence";shutil.copytree(D,bad);e=json.loads((bad/EVIDENCE_NAMES[-1]).read_text());e["seal_gate_closed"]=False;(bad/EVIDENCE_NAMES[-1]).write_text(json.dumps(e));controls["open_upstream_gate_refused"]=refused(lambda:build_export_package(L,S,C,R,bad,t/"bad-output"))
 checks={"exact_initialized_safetensors":current["export"]["files"]["model.safetensors"]==sha((C/"model.safetensors").read_bytes()),"all_eight_gate_identities_bound":set(current["export"]["lineage_evidence_identities"])==set(map(str,range(1,9))),"ed25519_signature_verified":current["signature"]["algorithm"]=="Ed25519","development_signature_not_production_trusted":current["signature"]["key_class"]=="development-fixture" and not current["signature"]["production_trusted"],"runtime_contract_declared":bool(current["runtime"]["input_contract"] and current["runtime"]["output_contract"]),"model_card_present":bool((P/"MODEL_CARD.md").read_text()),"visibly_initialized_untrained":current["status"]["fixture_only"] and current["status"]["initialized_only"] and not current["status"]["trained"],"not_deployable_or_activatable":not current["status"]["deployable"] and not current["status"]["weights_activatable"],"no_simulation_hardware_execution_authority":not any(current["runtime"][k] for k in ("simulation_eligible","hardware_approved","execution_authorized")),"zero_training_rows_steps":current["status"]["dataset_rows_consumed_for_training"]==current["status"]["optimizer_steps"]==0,"actual_evaluation_not_claimed":not current["status"]["evaluated"] and not current["status"]["calibrated"] and not current["status"]["final_test_executed"],"all_lineage_signature_authority_attacks_refused":all(controls.values()),"byte_deterministic_export":deterministic,"optimizer_state_excluded":not (P/"optimizer_state.safetensors").exists(),"physical_authority_false":not current["status"]["physical_execution_authorized"]}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 import hashlib
 result={"schema":"worldmodel.round633.export-preparation-evidence.v1","status":"pass","seal_gate":9,"seal_gate_closed":True,"export_id":current["export"]["export_id"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"deployable":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();out=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(out)
 else:print(out,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
