from __future__ import annotations
import copy,hashlib,json,math,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.hardware_telemetry_contract import HardwareTelemetryContractError,canonicalize,execute
from src.variable_scene_reasoning_contract import canonical
POLICY=ROOT/"specs/round670_gate2_hardware_telemetry_contract.json";FIXTURE=ROOT/"examples/round670_hardware_shadow/repository-fixture-telemetry.json";SEALED=ROOT/"data/round-670-canonical-hardware-shadow-input.json"
def main():
 policy=json.loads(POLICY.read_text());batch=json.loads(FIXTURE.read_text());sealed=json.loads(SEALED.read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 def rejects(mutator):
  value=copy.deepcopy(batch);mutator(value)
  try:canonicalize(value,policy);return False
  except HardwareTelemetryContractError:return True
 with tempfile.TemporaryDirectory(prefix="round670-telemetry-") as directory:
  replay=execute(ROOT/"data/round-670-hardware-shadow-readiness-audit-evidence.json",POLICY,FIXTURE,Path(directory)/"canonical.json")
  check("canonicalization_replays_exactly",canonical(replay)==canonical(sealed))
 check("shared_tensor_shapes_are_exact",sealed["decision_state_dimension"]==13 and sealed["history_shape"]==[4,28])
 check("state_semantics_are_exact",sealed["decision_state"]==[0.524,0.0,0.035,0.566,0.0004,0.025,0.05,0.002,0.0,0.7,0.01,0.025,1.0])
 check("history_preserves_force_and_action",sealed["history"][-1][24:]==[3.1,0.018,-0.0015,0.0])
 check("identity_and_sequence_are_preserved",sealed["identity"]["robot_id"]=="fixture-panda-001" and sealed["first_sequence"]==100 and sealed["last_sequence"]==103)
 check("fixture_is_not_external_evidence",not sealed["external_evidence_eligible"] and sealed["source_mode"]=="repository_fixture")
 check("extra_or_missing_fields_are_rejected",rejects(lambda x:x.update({"unexpected":1})) and rejects(lambda x:x.pop("goal_position")))
 check("frame_or_units_ambiguity_is_rejected",rejects(lambda x:x.update({"frame":"world"})) and rejects(lambda x:x["units"].update({"position":"millimetre"})))
 check("stale_or_future_telemetry_is_rejected",rejects(lambda x:x["frames"][0].update({"receive_time_ns":1060000000})) and rejects(lambda x:x["frames"][0].update({"receive_time_ns":999999999})))
 check("duplicate_reordered_or_gapped_sequence_is_rejected",rejects(lambda x:x["frames"][2].update({"sequence":101})) and rejects(lambda x:x["frames"][2].update({"sequence":104})))
 check("controller_time_regression_or_gap_is_rejected",rejects(lambda x:x["frames"][2].update({"controller_time_ns":1009000000})) and rejects(lambda x:x["frames"][2].update({"controller_time_ns":1210000000,"receive_time_ns":1211000000})))
 check("nonfinite_or_wrong_dimension_is_rejected",rejects(lambda x:x["frames"][1]["joint"]["position"].__setitem__(0,math.nan)) and rejects(lambda x:x["frames"][1]["joint"].update({"velocity":[0.0]*6})))
 check("invalid_quaternion_is_rejected",rejects(lambda x:x["frames"][1]["end_effector"].update({"orientation_xyzw":[0.0,0.0,0.0,0.0]})))
 check("unobserved_object_is_not_imputed",rejects(lambda x:x["frames"][1]["target_object"].update({"observed":False})))
 check("contact_semantics_fail_closed",rejects(lambda x:x["frames"][0]["contact"].update({"normal_force":1.0})) and rejects(lambda x:x["frames"][2]["contact"].update({"normal_force":-1.0})))
 stopped=copy.deepcopy(batch);stopped["frames"][-1]["protective_stop"]=True;held=canonicalize(stopped,policy);check("stop_signal_requires_hold_without_dispatch",held["authority"]=="hold_required" and not held["command_executed"] and not held["hardware_dispatch_performed"] and not held["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round670.hardware-telemetry-contract-evidence.v1","round":670,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate1_evidence_identity":policy["gate1_evidence_identity"],"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"implementation_sha256":hashlib.sha256((ROOT/"src/hardware_telemetry_contract.py").read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256((ROOT/"canonicalize_hardware_telemetry.py").read_bytes()).hexdigest(),"fixture_sha256":hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),"shadow_input_receipt_id":sealed["shadow_input_receipt_id"],"decision_state_dimension":13,"history_shape":[4,28],"external_evidence_eligible":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-hardware-telemetry-contract-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
