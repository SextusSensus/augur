from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.deformable_physical_state_contract import DeformableStateContractError,canonical,compile_deformable_state_contract
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 state=json.loads((ROOT/"examples/round645_deformable_reasoning/tetrahedral-state.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm645-g1-") as temporary:
  root=Path(temporary);path=root/"state.json"
  def write(value):path.write_bytes(canonical(value))
  def rejected(value):
   write(value)
   try:compile_deformable_state_contract(path)
   except (DeformableStateContractError,OSError,ValueError):return True
   return False
  write(state);receipt=compile_deformable_state_contract(path)
  check("si_dimension_contract_verified",receipt["si_dimensions_verified"])
  check("positive_reference_volume_derived",receipt["positive_orientation_verified"] and abs(receipt["reference_volume_m3"]-1/6)<1e-15)
  check("lumped_mass_consistency_verified",receipt["mass_consistency_verified"] and receipt["total_mass_kg"]==100.0 and receipt["expected_mass_kg"]==100.0)
  check("admissible_lame_parameters_derived",receipt["material_admissibility_verified"] and abs(receipt["lame_mu_pa"]-384615.3846153846)<1e-8 and abs(receipt["lame_lambda_pa"]-576923.0769230769)<1e-8)
  check("kinematic_state_summarized",abs(receipt["maximum_nodal_speed_m_s"]-.3)<1e-15)
  check("boundary_and_force_state_bound",receipt["fixed_node_count"]==1 and receipt["external_force_count"]==1 and receipt["net_external_force_n"]==[0.,0.,-9.81])
  check("zero_dynamics_training_hardware_authority",not receipt["dynamics_executed"] and not receipt["training_executed"] and not receipt["hardware_dispatch_performed"] and not receipt["physical_execution_authorized"])
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_deformable_physical_state_contract.py"),"--state",str(path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["state_contract_receipt_id"]==receipt["state_contract_receipt_id"] and compile_deformable_state_contract(path)["state_contract_receipt_id"]==receipt["state_contract_receipt_id"])
  changed=copy.deepcopy(state);changed["schema"]="wrong";check("schema_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(state);changed["nodes"][1]["node_id"]="n0";check("duplicate_node_rejected",rejected(changed))
  changed=copy.deepcopy(state);changed["nodes"][3]["reference_position_m"]=[.2,.2,0];check("degenerate_reference_rejected",rejected(changed))
  changed=copy.deepcopy(state);changed["nodes"][1]["reference_position_m"],changed["nodes"][2]["reference_position_m"]=changed["nodes"][2]["reference_position_m"],changed["nodes"][1]["reference_position_m"];check("inverted_orientation_rejected",rejected(changed))
  changed=copy.deepcopy(state);changed["nodes"][3]["mass_kg"]=24.;check("mass_inconsistency_rejected",rejected(changed))
  changed=copy.deepcopy(state);changed["material"]["poisson_ratio"]=.5;check("inadmissible_poisson_ratio_rejected",rejected(changed))
  changed=copy.deepcopy(state);changed["nodes"][0]["velocity_m_s"][0]=float("nan");check("nonfinite_state_rejected",rejected(changed))
  changed=copy.deepcopy(state);changed["authority"]["physical_execution_authorized"]=True;check("authority_escalation_rejected",rejected(changed))
  write(state);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round645.deformable-physical-state-contract-evidence.v1","round":645,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"state_contract_receipt_id":receipt["state_contract_receipt_id"],"reference_volume_m3":receipt["reference_volume_m3"],"total_mass_kg":receipt["total_mass_kg"],"lame_lambda_pa":receipt["lame_lambda_pa"],"lame_mu_pa":receipt["lame_mu_pa"],"si_dimensions_verified":True,"positive_orientation_verified":True,"mass_consistency_verified":True,"material_admissibility_verified":True,"repository_fixture_only":True,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-645-deformable-physical-state-contract-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
