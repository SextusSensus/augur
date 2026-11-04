from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multibody_actuator_action_injection import MultibodyActuatorActionError,compile_multibody_actuator_action
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 pred=ROOT/"data/round-649-packaging-regression-seal-evidence.json";scene=ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json";ap=ROOT/"examples/round650_embodied_action_planning/actuator-action.json";base=json.loads(ap.read_text());receipt=compile_multibody_actuator_action(pred,scene,ap)
 def compile_value(v=base,pred_path=pred,scene_path=scene):
  with tempfile.TemporaryDirectory(prefix="wm650-g1-") as td:
   p=Path(td)/"action.json";p.write_bytes(canonical(v));return compile_multibody_actuator_action(pred_path,scene_path,p)
 def rejected(v=base,pred_path=pred,scene_path=scene):
  try:compile_value(v,pred_path,scene_path)
  except (MultibodyActuatorActionError,OSError,ValueError):return True
  return False
 check("round649_seal_lineage_bound",receipt["predecessor_evidence_identity"]=="cf7849760ae120331058801b133162cc7789c96737355c8f8f75e9d1646a0068")
 check("dimensioned_action_contract_verified",receipt["schema"]=="worldmodel.multibody-actuator-action-injection.v1" and receipt["status"]=="dimensioned_action_injection_verified")
 check("stable_typed_actuator_identities",receipt["actuator_ids"]==["rigid:sphere:wrench","deformable:chain:nodal-force"])
 check("body_targets_exist",receipt["actuated_body_ids"]==["rigid:sphere","deformable:chain"])
 check("state_and_action_dimensions_explicit",receipt["state_dimension"]==27 and receipt["action_dimension"]==15)
 check("full_column_rank_injection",receipt["injection_shape"]==[27,15] and receipt["injection_rank"]==15)
 check("sparse_local_actuation",receipt["injection_nonzero_count"]==15)
 check("rigid_force_and_torque_injected",any(abs(x)>0 for x in receipt["generalized_force_n_and_n_m"][21:24]) and any(abs(x)>0 for x in receipt["generalized_force_n_and_n_m"][24:27]))
 check("distributed_deformable_force_injected",sum(abs(x)>0 for x in receipt["generalized_force_n_and_n_m"][:21])==7)
 check("commands_within_declared_limits",receipt["commands_within_limits"] and receipt["generalized_force_norm"]>0)
 check("virtual_power_duality",receipt["power_duality_error_w"]<1e-12 and abs(receipt["generalized_power_w"]-receipt["port_power_w"])<1e-12)
 check("proper_frame_covariance",receipt["proper_frame_covariance_error"]<1e-15)
 check("nonexecuting_authority_boundary",not any(receipt[k] for k in ("action_applied_to_dynamics","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_multibody_actuator_action(pred,scene,ap)["multibody_action_receipt_id"]==receipt["multibody_action_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm650-g1-cli-") as td:
  out=Path(td)/"deep/out.json";r=subprocess.run([sys.executable,str(ROOT/"build_multibody_actuator_action.py"),"--predecessor",str(pred),"--scene",str(scene),"--action",str(ap),"--output",str(out)],cwd=td,capture_output=True,text=True);check("relocated_cli_verified",r.returncode==0 and json.loads(out.read_text())["multibody_action_receipt_id"]==receipt["multibody_action_receipt_id"])
  over=copy.deepcopy(base);over["actuators"][0]["command"]["force_n"]=[100.0,0.0,0.0];dup=copy.deepcopy(base);dup["actuators"][1]["actuator_id"]="rigid:sphere:wrench";order=copy.deepcopy(base);order["state_coordinate_order"][0],order["state_coordinate_order"][1]=order["state_coordinate_order"][1],order["state_coordinate_order"][0];auth=copy.deepcopy(base);auth["authority"]["physical_execution_authorized"]=True;nan=copy.deepcopy(base);nan["actuators"][1]["command"]["force_n_by_node"]["n0"][0]=float("nan");pj=json.loads(pred.read_text());pj["evidence_identity"]="0"*64;bad=Path(td)/"bad.json";bad.write_bytes(canonical(pj));check("limit_identity_order_authority_nonfinite_lineage_attacks_rejected",all((rejected(over),rejected(dup),rejected(order),rejected(auth),rejected(nan),rejected(pred_path=bad))))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round650.multibody-actuator-action-injection-evidence.v1","round":650,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"multibody_action_receipt_id":receipt["multibody_action_receipt_id"],"predecessor_evidence_identity":receipt["predecessor_evidence_identity"],"state_dimension":27,"action_dimension":15,"injection_rank":receipt["injection_rank"],"injection_nonzero_count":receipt["injection_nonzero_count"],"generalized_force_norm":receipt["generalized_force_norm"],"power_duality_error_w":receipt["power_duality_error_w"],"repository_fixture_only":True,"action_applied_to_dynamics":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-650-multibody-actuator-action-injection-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);return 0
if __name__=="__main__":raise SystemExit(main())
