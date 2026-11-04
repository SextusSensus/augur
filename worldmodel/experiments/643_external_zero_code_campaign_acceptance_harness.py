from __future__ import annotations
import copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_zero_code_campaign_acceptance import ZeroCodeJourneyError,canonical,compile_zero_code_journey

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 workflow_path=ROOT/"examples/round643_external_campaign/zero-code-acceptance-journey.json";evidence_root=ROOT/"data";workflow=json.loads(workflow_path.read_text(encoding="utf-8"))
 def rejected(value,root=evidence_root):
  with tempfile.TemporaryDirectory(prefix="wm643-g9-reject-") as temporary:
   path=Path(temporary)/"workflow.json";path.write_bytes(canonical(value))
   try:compile_zero_code_journey(path,root)
   except (ZeroCodeJourneyError,OSError,ValueError):return True
   return False
 receipt=compile_zero_code_journey(workflow_path,evidence_root)
 check("fixture_only_journey_verified",receipt["status"]=="zero_code_external_campaign_journey_verified_fixture_only")
 check("all_eight_gates_bound",receipt["stage_count"]==8 and [stage["gate"] for stage in receipt["stages_verified"]]==list(range(1,9)))
 check("nine_operations_bound",receipt["operation_count"]==9)
 check("zero_user_code",receipt["user_code_files_required"]==0 and receipt["user_callbacks_required"]==0)
 check("deterministic_receipt",compile_zero_code_journey(workflow_path,evidence_root)["zero_code_journey_receipt_id"]==receipt["zero_code_journey_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm643-g9-cli-") as temporary:
  root=Path(temporary);output=root/"deep/receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_external_zero_code_campaign_acceptance.py"),"--workflow",str(workflow_path),"--evidence-root",str(evidence_root),"--output",str(output)],cwd=root,capture_output=True,text=True);check("cli_deep_relocation",done.returncode==0 and json.loads(output.read_text())["zero_code_journey_receipt_id"]==receipt["zero_code_journey_receipt_id"])
 check("zero_execution_honest",not receipt["repository_training_executed"] and receipt["simulator_runs_performed"]==0 and receipt["hardware_trials_performed"]==0)
 check("no_evidence_or_authority_promotion",not receipt["authentic_training_accepted"] and not receipt["external_evaluation_accepted"] and not receipt["hardware_evidence_accepted"] and not receipt["deployment_approved"] and not receipt["physical_execution_authorized"] and receipt["remaining_external_evidence_required"])
 changed=copy.deepcopy(workflow);changed["stages"][0],changed["stages"][1]=changed["stages"][1],changed["stages"][0];check("stage_reorder_rejected",rejected(changed))
 changed=copy.deepcopy(workflow);changed["stages"][7]["evidence_identity"]="0"*64;check("evidence_identity_substitution_rejected",rejected(changed))
 changed=copy.deepcopy(workflow);changed["stages"][5]["identity"]="0"*64;check("receipt_identity_substitution_rejected",rejected(changed))
 changed=copy.deepcopy(workflow);changed["stages"][0]["evidence_file"]="../escape.json";check("path_traversal_rejected",rejected(changed))
 changed=copy.deepcopy(workflow);changed["operations"].reverse();check("operation_reorder_rejected",rejected(changed))
 changed=copy.deepcopy(workflow);changed["execution"]["user_callbacks_required"]=1;check("callback_requirement_rejected",rejected(changed))
 changed=copy.deepcopy(workflow);changed["execution"]["training"]=True;check("training_escalation_rejected",rejected(changed))
 with tempfile.TemporaryDirectory(prefix="wm643-g9-evidence-") as temporary:
  root=Path(temporary);[shutil.copy2(evidence_root/stage["evidence_file"],root/stage["evidence_file"]) for stage in workflow["stages"]];target=root/workflow["stages"][3]["evidence_file"];value=json.loads(target.read_text());value["target_openings"]=1;target.write_bytes(canonical(value));check("upstream_evidence_tamper_rejected",rejected(workflow,root))
 passed=sum(item["passed"] for item in checks);evidence={"schema":"worldmodel.round643.external-zero-code-campaign-acceptance-evidence.v1","round":643,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"zero_code_journey_receipt_id":receipt["zero_code_journey_receipt_id"],"stage_count":8,"operation_count":9,"user_code_files_required":0,"user_callbacks_required":0,"repository_training_executed":False,"simulator_runs_performed":0,"hardware_trials_performed":0,"authentic_training_accepted":False,"external_evaluation_accepted":False,"hardware_evidence_accepted":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-643-external-zero-code-campaign-acceptance-evidence.json").write_bytes(canonical(evidence))
 if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
