from __future__ import annotations
import hashlib,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.hardware_shadow_readiness_audit import execute
from src.variable_scene_reasoning_contract import canonical
def main():
 sealed=json.loads((ROOT/"data/round-670-hardware-shadow-readiness-audit.json").read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 with tempfile.TemporaryDirectory(prefix="round670-readiness-") as directory:
  replay=execute(ROOT,ROOT/"specs/round670_gate1_hardware_shadow_readiness_audit_policy.json",Path(directory)/"audit.json")
  check("audit_replays_exactly",canonical(replay)==canonical(sealed))
 check("round669_seal_is_bound",sealed["predecessor_seal_identity"]=="213fbfc50a82468f38c72411560cbf2076b7bc9542279494a806447bfb8e424a")
 check("six_artifacts_are_content_addressed",len(sealed["artifacts"])==6 and all(len(v["sha256"])==64 for v in sealed["artifacts"].values()))
 check("accepted_decision_is_available",sealed["inventory"]["accepted_learned_decision"]["available"])
 check("decision_scope_is_simulated",sealed["inventory"]["accepted_learned_decision"]["scope"]=="pinned simulated Panda push")
 check("real_offline_traces_are_distinguished",sealed["inventory"]["real_robot_offline_traces"]["available"] and not sealed["inventory"]["real_robot_offline_traces"]["live_telemetry"])
 check("xarm_and_franka_are_inventoried",len(sealed["inventory"]["real_robot_offline_traces"]["sources"])==2)
 check("independent_gateway_exists",sealed["inventory"]["independent_runtime_safety_gateway"]["available"])
 check("gateway_is_not_safety_certified",not sealed["inventory"]["independent_runtime_safety_gateway"]["safety_certified"])
 check("qualification_boundary_exists",sealed["inventory"]["external_hardware_evidence_qualification_boundary"]["available"])
 check("external_submission_is_absent",not sealed["inventory"]["external_hardware_evidence_qualification_boundary"]["qualified_submission_present"])
 check("live_or_hil_stream_is_absent",not sealed["inventory"]["live_or_hardware_in_the_loop_telemetry"]["available"])
 check("shadow_implementation_can_start",sealed["shadow_interface_implementation_ready"])
 check("protected_evaluation_stays_closed",not sealed["protected_real_or_hil_evaluation_ready"] and len(sealed["protected_evaluation_blockers"])==4)
 check("audit_fails_closed",sealed["status"]=="audited_fail_closed_at_external_evidence_boundary")
 check("no_training_dispatch_or_authority",not sealed["training_performed"] and not sealed["hardware_dispatch_performed"] and not sealed["deployment_approved"] and not sealed["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round670.hardware-shadow-readiness-audit-evidence.v1","round":670,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"hardware_shadow_readiness_audit_receipt_id":sealed["hardware_shadow_readiness_audit_receipt_id"],"shadow_interface_implementation_ready":True,"protected_real_or_hil_evaluation_ready":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-hardware-shadow-readiness-audit-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
