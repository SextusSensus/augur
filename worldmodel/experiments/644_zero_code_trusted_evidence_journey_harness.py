from __future__ import annotations
import copy,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.zero_code_trusted_evidence_journey import ZeroCodeJourneyError,canonical,compile_zero_code_journey
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 workflow=json.loads((ROOT/"examples/round644_external_trust/zero-code-trusted-evidence-journey.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm644-g9-") as temporary:
  root=Path(temporary);evidence_root=root/"evidence";evidence_root.mkdir();workflow_path=root/"workflow.json"
  for item in workflow["evidence"]:shutil.copyfile(ROOT/"data"/item["file"],evidence_root/item["file"])
  def write(value):workflow_path.write_bytes(canonical(value))
  def rejected(value):
   write(value)
   try:compile_zero_code_journey(workflow_path,evidence_root)
   except (ZeroCodeJourneyError,OSError,ValueError):return True
   return False
  write(workflow);receipt=compile_zero_code_journey(workflow_path,evidence_root)
  check("eight_operations_verified",receipt["operations_verified"]==8)
  check("eight_evidence_files_verified",receipt["evidence_files_verified"]==8 and len(receipt["evidence_identities"])==8)
  check("zero_user_code_callbacks_network",receipt["user_code_files_executed"]==0 and receipt["callbacks_executed"]==0 and receipt["network_requests_performed"]==0)
  check("fixture_chain_not_trusted",receipt["repository_fixture_only"] and not receipt["production_trust_activated"] and not receipt["trusted_external_evidence_accepted"])
  check("zero_authentic_counts",receipt["authentic_training_runs_accepted"]==0 and receipt["authentic_evaluation_cases_accepted"]==0 and receipt["authentic_simulation_trials_accepted"]==0 and receipt["authentic_hardware_trials_accepted"]==0)
  check("zero_deployment_authority",not receipt["deployment_approved"] and not receipt["physical_execution_authorized"])
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_zero_code_trusted_evidence_journey.py"),"--workflow",str(workflow_path),"--evidence-root",str(evidence_root),"--output",str(out)],cwd=root,capture_output=True,text=True);check("single_cli_relocation",done.returncode==0 and json.loads(out.read_text())["zero_code_journey_receipt_id"]==receipt["zero_code_journey_receipt_id"])
  check("deterministic_receipt",compile_zero_code_journey(workflow_path,evidence_root)["zero_code_journey_receipt_id"]==receipt["zero_code_journey_receipt_id"])
  changed=copy.deepcopy(workflow);changed["operations"][0],changed["operations"][1]=changed["operations"][1],changed["operations"][0];check("operation_reorder_rejected",rejected(changed))
  changed=copy.deepcopy(workflow);changed["evidence"][0]["evidence_identity"]="0"*64;check("identity_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(workflow);changed["evidence"][0]["file"]="../escape.json";check("path_escape_rejected",rejected(changed))
  changed=copy.deepcopy(workflow);changed["user_code_files"]=["custom.py"];check("user_code_injection_rejected",rejected(changed))
  changed=copy.deepcopy(workflow);changed["callbacks"]=["after_verify"];check("callback_injection_rejected",rejected(changed))
  changed=copy.deepcopy(workflow);changed["network_access"]="enabled";check("network_enablement_rejected",rejected(changed))
  changed=copy.deepcopy(workflow);changed["expected_result"]="trusted_external_evidence_accepted";check("trust_promotion_rejected",rejected(changed))
  changed=copy.deepcopy(workflow);changed["authority"]["deployment_approved"]=True;check("deployment_authority_rejected",rejected(changed))
  write(workflow);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round644.zero-code-trusted-evidence-journey-evidence.v1","round":644,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"zero_code_journey_receipt_id":receipt["zero_code_journey_receipt_id"],"operations_verified":8,"evidence_files_verified":8,"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"production_trust_activated":False,"repository_fixture_only":True,"trusted_external_evidence_accepted":False,"authentic_training_runs_accepted":0,"authentic_evaluation_cases_accepted":0,"authentic_simulation_trials_accepted":0,"authentic_hardware_trials_accepted":0,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=__import__("hashlib").sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-644-zero-code-trusted-evidence-journey-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
