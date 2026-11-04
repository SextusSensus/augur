from __future__ import annotations
import hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
from src.virtual_xarm_push_semantic_lineage import VirtualXarmPushSemanticLineageError,audit_virtual_xarm_push_semantic_lineage
GATE1=ROOT/"data/round-664-virtual-xarm-push-source-evidence.json";POLICY=ROOT/"specs/round664_gate2_virtual_xarm_push_semantic_lineage_policy.json";CACHE=ROOT/"data/external-cache/lerobot-xarm-push-medium-50352b1";GATE1_ID="486d6dadd0dc38feb1eab3d8300d36474f5ef222aaa903d7f3f037f098745d26";POLICY_SHA="cdbfbe2fe895fef05e7741969293a8b0c567ed688d41658f5f7005659e9577a7"
def build(gate1=GATE1,policy=POLICY,cache=CACHE):return audit_virtual_xarm_push_semantic_lineage(gate1,policy,cache)
def refused(fn):
 try:fn();return False
 except (VirtualXarmPushSemanticLineageError,ValueError,OSError,KeyError):return True
def main()->int:
 inputs=(GATE1,POLICY,CACHE/"meta/info.json",CACHE/"data/chunk-000/file-000.parquet");before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate1_evidence_is_exact_and_self_verified",r["gate1_evidence_identity"]==GATE1_ID)
 check("frozen_semantic_lineage_policy_is_exact",hashlib.sha256(POLICY.read_bytes()).hexdigest()==POLICY_SHA)
 check("original_archive_and_push_buffer_are_content_addressed",r["raw_archive"]["sha256"]=="085ebf9713b53e3c76b87259b7f967408d8d7db801a5627033c14b31ad0dad32" and r["raw_archive"]["push_buffer_sha256"]=="a008308006bc6a4d10b9a0ea6834376c492e457f56c224fb2de111ea2cbc0acc")
 check("exact_lerobot_converter_commit_and_source_are_bound",r["converter"]["commit"]=="8d980940a2d5e859c9898f5f3058e0e95daf7c67" and r["converter"]["sha256"]=="993eab5281c156c5761b718918d68c51614b3b2a95c2148b26ce11f612fb7e5e")
 check("converter_preserves_unlabelled_raw_state_and_action",r["converter_preserves_raw_state_action_values"] and r["converter"]["behavior"].startswith("copies observations.state"))
 check("all_structured_rows_are_finite_and_dimensions_match",r["frame_count"]==20000 and r["episode_count"]==800 and r["state_dimension"]==4 and r["action_dimension"]==3 and r["all_values_finite"])
 check("publisher_exposes_only_generic_coordinate_names",r["publisher_state_names"]==["motor_0","motor_1","motor_2","motor_3"] and r["publisher_action_names"]==["motor_0","motor_1","motor_2"])
 check("candidate_push_environment_is_later_than_raw_archive",not r["candidate_environment_predates_raw_archive"])
 check("candidate_environment_interface_contradicts_published_dimensions",not r["candidate_interface_matches_published_interface"] and r["candidate_environment"]["push_returned_state_dimension"]==3 and r["candidate_environment"]["base_action_dimension"]==4)
 check("no_authoritative_dataset_generation_wrapper_was_identified",not r["authoritative_generation_wrapper_identified"])
 check("all_eight_required_semantics_remain_unresolved",len(r["unresolved_required_semantics"])==8)
 check("dimensional_resemblance_is_not_promoted_to_semantics",not r["dimensional_resemblance_accepted_as_semantics"] and not r["semantic_training_eligible"] and not r["round_continuation_authorized"])
 unsigned=dict(r);receipt=unsigned.pop("virtual_xarm_push_semantic_lineage_receipt_id");check("complete_audit_receipt_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm664-g2-") as temporary:
  root=Path(temporary);out=root/"result.json";run=subprocess.run([sys.executable,str(ROOT/"audit_virtual_xarm_push_semantic_lineage.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mutated=root/"policy.json";value=json.loads(POLICY.read_text());value["status"]="mutable";mutated.write_bytes(canonical(value));check("cli_is_deterministic_inputs_immutable_and_mutations_fail_closed",run.returncode==0 and json.loads(out.read_text())==r==build() and before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs} and refused(lambda:build(policy=mutated)))
 check("audit_opens_no_roles_targets_test_training_or_authority",not r["episode_roles_assigned"] and not r["prediction_targets_materialized"] and not r["test_targets_opened"] and not r["inference_executed"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 passed=sum(row["passed"] for row in checks);evidence={"schema":"worldmodel.round664.virtual-xarm-push-semantic-lineage-evidence.v1","round":664,"gate":2,"status":"pass" if passed==15 else "fail","checks":checks,"checks_passed":passed,"checks_total":15,"gate1_evidence_identity":GATE1_ID,"virtual_xarm_push_semantic_lineage_receipt_id":receipt,"audit_verdict":r["status"],"semantic_qualification_completed":False,"semantic_training_eligible":False,"round_continuation_authorized":False,"blocking_reason":r["blocking_reason"],"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-664-virtual-xarm-push-semantic-lineage-evidence.json").write_bytes(canonical(evidence));assert len(checks)==passed==15,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
