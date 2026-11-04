from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.hardware_telemetry_contract import canonicalize  # noqa: E402
from src.protected_shadow_choice_freezer import ProtectedShadowChoiceFreezerError,freeze  # noqa: E402
from src.variable_scene_reasoning_contract import canonical  # noqa: E402

TELEMETRY=json.loads((ROOT/"specs/round670_gate2_hardware_telemetry_contract.json").read_text())
FIXTURE=json.loads((ROOT/"examples/round670_hardware_shadow/repository-fixture-telemetry.json").read_text())


def signed(body,key):result=copy.deepcopy(body);result[key]=hashlib.sha256(canonical(result)).hexdigest();return result
def rejected(callable_):
 try:callable_()
 except (ProtectedShadowChoiceFreezerError,ValueError,KeyError):return True
 return False


def main():
 batches=[];receipts=[]
 for index in range(256):
  batch=copy.deepcopy(FIXTURE);batch["source_mode"]="hardware_in_the_loop";batch["identity"]={"robot_id":"external-panda","embodiment_id":"franka-panda-7dof","controller_id":"hil-controller-v1"};batch["goal_position"]=[.70,index*1e-6,.025]
  offset=index*4
  for frame_index,frame in enumerate(batch["frames"]):frame["sequence"]=offset+frame_index;frame["controller_time_ns"]=1_000_000_000+offset*10_000_000+frame_index*10_000_000;frame["receive_time_ns"]=frame["controller_time_ns"]+1_000_000
  if index==0:batch["goal_position"]=[.99,0.,.025]
  if index==1:batch["frames"][-1]["emergency_stop"]=True
  batches.append(batch);receipts.append(canonicalize(batch,TELEMETRY)["shadow_input_receipt_id"])
 role_lists={"calibration":receipts[:64],"nominal_protected":receipts[64:160],"shift_protected":receipts[160:224],"stress_protected":receipts[224:]};roles=signed({"schema":"worldmodel.round670.external-shadow-protected-role-commitment.v1","round":670,"gate":7,"qualification_receipt_id":"1"*64,"submission_id":"external-hil-freezer-test","role_counts":{"calibration":64,"nominal_protected":96,"shift_protected":64,"stress_protected":32},"roles":role_lists,"input_receipt_count":256,"outcomes_opened":False,"model_inference_performed":False,"protected_roles_assigned":True,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False},"protected_role_commitment_id")
 gate3=json.loads((ROOT/"data/round-670-nondispatching-shadow-proposal-evidence.json").read_text());supervisor=json.loads((ROOT/"specs/round670_gate4_independent_shadow_supervisor_policy.json").read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 with tempfile.TemporaryDirectory(prefix="worldmodel-round670-freezer-") as directory:
  temp=Path(directory);input_path=temp/"input-batches.jsonl";input_path.write_bytes(b"".join(canonical(row)+b"\n" for row in batches));choice_path=temp/"choices.jsonl"
  def run(r=roles,ip=input_path,g3=gate3,time="2026-08-22T12:00:00Z",out=choice_path):return freeze(r,ip,TELEMETRY,ROOT/"data/round-670-hardware-telemetry-contract-evidence.json",ROOT/"specs/round670_gate3_nondispatching_shadow_proposal_policy.json",ROOT/"data/round-669-calibrated-planning-gate.json",ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json",ROOT/"specs/round669_gate3_train_only_decision_dataset_policy.json",ROOT/"data/round669-final-checkpoints",g3,supervisor,out,generated_at_utc=time)
  manifest,rows=run();check("all_256_choices_are_frozen",len(rows)==manifest["row_count"]==256 and all(row["frozen_before_outcome_release"] for row in rows));check("all_four_protected_roles_are_preserved",{role:sum(row["role"]==role for row in rows) for role in role_lists}==roles["role_counts"]);check("manifest_binds_exact_choice_bytes",manifest["artifact_bytes"]==choice_path.stat().st_size and manifest["artifact_sha256"]==hashlib.sha256(choice_path.read_bytes()).hexdigest());check("manifest_receipt_is_valid",(lambda body,stored:stored==hashlib.sha256(canonical(body)).hexdigest())({k:v for k,v in manifest.items() if k!="frozen_choices_receipt_id"},manifest["frozen_choices_receipt_id"]));check("workspace_veto_freezes_hold",rows[0]["planning_mode"]=="hold" and rows[0]["hybrid_candidate_index"]==-1 and rows[0]["supervisor_verdict"]=="veto_hold");check("emergency_stop_freezes_hold",rows[1]["planning_mode"]=="hold" and rows[1]["hybrid_candidate_index"]==-1 and rows[1]["supervisor_verdict"]=="hold_confirmed");check("accepted_choices_match_selected_policy",all(row["hybrid_candidate_index"]==(row["learned_candidate_index"] if row["planning_mode"]=="learned" else row["analytic_candidate_index"]) for row in rows if row["planning_mode"]!="hold"));check("all_receipt_lineage_is_populated",all(len(row[k])==64 for row in rows for k in ("input_receipt_id","proposal_receipt_id","supervisor_receipt_id")));check("freezer_performs_no_dispatch",all(row["supervisor_verdict"] in ("shadow_accept","hold_confirmed","veto_hold") for row in rows));second=temp/"choices-second.jsonl";manifest2,rows2=run(out=second);check("repeated_freeze_is_byte_deterministic",choice_path.read_bytes()==second.read_bytes() and manifest["artifact_sha256"]==manifest2["artifact_sha256"])
  opened=copy.deepcopy(roles);opened["outcomes_opened"]=True;opened=signed({k:v for k,v in opened.items() if k!="protected_role_commitment_id"},"protected_role_commitment_id");check("opened_outcomes_are_rejected",rejected(lambda:run(r=opened)))
  missing=copy.deepcopy(roles);missing["roles"]["stress_protected"]=missing["roles"]["stress_protected"][:-1];missing["role_counts"]["stress_protected"]=31;missing=signed({k:v for k,v in missing.items() if k!="protected_role_commitment_id"},"protected_role_commitment_id");check("wrong_role_population_is_rejected",rejected(lambda:run(r=missing)))
  duplicate_path=temp/"duplicate.jsonl";duplicate_path.write_bytes(input_path.read_bytes()+canonical(batches[0])+b"\n");check("duplicate_input_is_rejected",rejected(lambda:run(ip=duplicate_path)))
  tampered=copy.deepcopy(gate3);tampered["status"]="fail";tampered=signed({k:v for k,v in tampered.items() if k!="evidence_identity"},"evidence_identity");check("tampered_supervisor_evidence_is_rejected",rejected(lambda:run(g3=tampered)))
  check("non_utc_freeze_time_is_rejected",rejected(lambda:run(time="2026-08-22")))
 source=(ROOT/"src/protected_shadow_choice_freezer.py").read_text().lower();check("freezer_has_no_outcome_or_actuator_dependency","outcome_path" not in source and "actuator_transport" not in source and "hardware_dispatch" not in source)
 passed=sum(row["passed"] for row in checks);e={"schema":"worldmodel.round670.protected-shadow-choice-freezer-readiness-evidence.v1","round":670,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"freezer_sha256":hashlib.sha256((ROOT/"src/protected_shadow_choice_freezer.py").read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256((ROOT/"freeze_round670_protected_shadow_choices.py").read_bytes()).hexdigest(),"synthetic_hil_shaped_inputs":256,"protected_external_choices_frozen":False,"outcomes_opened":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-protected-shadow-choice-freezer-readiness-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0


if __name__=="__main__":raise SystemExit(main())
