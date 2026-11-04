from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.deformable_physical_state_contract import canonical
from src.deformable_contact_friction import DeformableContactFrictionError,compile_deformable_contact_step
from src.implicit_deformable_integration import compile_implicit_deformable_step
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-645-deformable-physical-state-contract-evidence.json";gate2=ROOT/"data/round-645-objective-tetrahedral-deformation-evidence.json";gate3=ROOT/"data/round-645-hyperelastic-energy-stress-evidence.json";gate4=ROOT/"data/round-645-tetrahedral-internal-force-tangent-evidence.json";gate5=ROOT/"data/round-645-implicit-deformable-integration-evidence.json";base=json.loads((ROOT/"examples/round645_deformable_reasoning/tetrahedral-state.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm645-g6-") as temporary:
  root=Path(temporary);state_path=root/"state.json";contact_path=root/"contact.json"
  def config(mu=.5,normal=(0.,0.,1.),offset=.3,tol=1e-10):return {"schema":"worldmodel.deformable-contact-plane.v1","plane_id":"test-plane","unit_normal":list(normal),"offset_m":offset,"friction_coefficient":mu,"activation_tolerance_m":tol}
  def run(v,c,dt=.01,g5=gate5):state_path.write_bytes(canonical(v));contact_path.write_bytes(canonical(c));return compile_deformable_contact_step(gate1,gate2,gate3,gate4,g5,state_path,contact_path,dt)
  def rejected(v,c,dt=.01,g5=gate5):
   try:run(v,c,dt,g5)
   except (DeformableContactFrictionError,OSError,ValueError):return True
   return False
  sliding=copy.deepcopy(base);sliding["external_forces"]=[]
  for n in sliding["nodes"]:n["velocity_m_s"]=[0.,0.,0.]
  sliding["nodes"][1]["velocity_m_s"]=[.1,0.,-.1]
  receipt=run(sliding,config());contact=receipt["contacts"][0];predictor=compile_implicit_deformable_step(gate1,gate2,gate3,gate4,state_path,.01);predicted={n["node_id"]:n for n in predictor["next_state"]["nodes"]}[contact["node_id"]];corrected={n["node_id"]:n for n in receipt["corrected_state"]["nodes"]}[contact["node_id"]];mass=25.;impulse=np.asarray(contact["impulse_n_s"]);momentum=mass*(np.asarray(corrected["velocity_m_s"])-np.asarray(predicted["velocity_m_s"]))
  check("gate5_implicit_lineage_bound",receipt["gate5_evidence_identity"]=="2b2625c05641f560963f4774310913b6e7e35eba92b38fec4e1dec034fc0b8c6")
  check("penetrating_prediction_activates_contact",receipt["contact_count"]==1 and contact["predicted_gap_m"]<0)
  check("unilateral_nonpenetration_enforced",contact["final_gap_m"]>=-1e-12 and receipt["maximum_final_penetration_m"]<=1e-12)
  check("normal_complementarity",contact["normal_impulse_n_s"]>0 and abs(contact["normal_complementarity_n_s_m"])<1e-10)
  check("coulomb_friction_cone",contact["tangent_impulse_norm_n_s"]<=contact["friction_limit_n_s"]+1e-10 and contact["friction_cone_slack_n_s"]>=-1e-10)
  vt=np.asarray(predicted["velocity_m_s"]);vt[2]=0.;jt=np.asarray(contact["tangent_impulse_n_s"]);check("sliding_maximum_dissipation",contact["regime"]=="sliding" and abs(np.linalg.norm(jt)-contact["friction_limit_n_s"])<1e-9 and float(jt@vt)<0)
  check("impulse_momentum_balance",np.max(np.abs(momentum-impulse))<1e-10)
  x0=np.asarray({n["node_id"]:n for n in sliding["nodes"]}[contact["node_id"]]["position_m"]);check("corrected_position_velocity_consistency",np.max(np.abs(np.asarray(corrected["position_m"])-x0-.01*np.asarray(corrected["velocity_m_s"])))<1e-12)
  check("contact_dissipates_kinetic_energy",receipt["contact_kinetic_dissipation_j"]>0 and receipt["contacted_corrected_kinetic_energy_j"]<receipt["contacted_predictor_kinetic_energy_j"])
  sticking=copy.deepcopy(sliding);sticking["nodes"][1]["velocity_m_s"]=[.005,0.,-.1];stick=run(sticking,config(1.));check("sticking_regime_cancels_tangent_velocity",stick["contacts"][0]["regime"]=="sticking" and np.linalg.norm(np.asarray(stick["corrected_state"]["nodes"][1]["velocity_m_s"])[:2])<1e-10)
  frictionless=run(sliding,config(0.));check("frictionless_limit_preserves_tangent_impulse",frictionless["contacts"][0]["tangent_impulse_norm_n_s"]==0.)
  inactive=run(base,config(offset=0.));check("separated_state_has_no_contact_impulse",inactive["contact_count"]==0 and inactive["total_contact_impulse_n_s"]==[0.,0.,0.])
  angle=.39;q=np.array([[math.cos(angle),-math.sin(angle),0.],[math.sin(angle),math.cos(angle),0.],[0.,0.,1.]]);rotated=copy.deepcopy(sliding)
  for n in rotated["nodes"]:n["reference_position_m"]=(q@np.asarray(n["reference_position_m"])).tolist();n["position_m"]=(q@np.asarray(n["position_m"])).tolist();n["velocity_m_s"]=(q@np.asarray(n["velocity_m_s"])).tolist()
  rotated_receipt=run(rotated,config(normal=tuple(q@np.array([0.,0.,1.]))));check("proper_rotation_covariance",np.max(np.abs(np.asarray(rotated_receipt["contacts"][0]["impulse_n_s"])-q@impulse))<1e-8)
  state_path.write_bytes(canonical(sliding));contact_path.write_bytes(canonical(config()));out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_deformable_contact_friction.py"),"--gate1-evidence",str(gate1),"--gate2-evidence",str(gate2),"--gate3-evidence",str(gate3),"--gate4-evidence",str(gate4),"--gate5-evidence",str(gate5),"--state",str(state_path),"--contact",str(contact_path),"--time-step-s","0.01","--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["contact_step_receipt_id"]==receipt["contact_step_receipt_id"])
  fake=root/"gate5.json";fv=json.loads(gate5.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));bad=config();bad["unit_normal"]=[0.,0.,2.];check("lineage_and_contact_contract_refusal",rejected(sliding,config(),g5=fake) and rejected(sliding,bad))
  penetrated=copy.deepcopy(sliding);penetrated["nodes"][1]["position_m"][2]=.29;escalated=copy.deepcopy(sliding);escalated["authority"]["physical_execution_authorized"]=True;check("penetrated_initial_and_authority_refusal",rejected(penetrated,config()) and rejected(escalated,config()))
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round645.deformable-contact-friction-evidence.v1","round":645,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"contact_step_receipt_id":receipt["contact_step_receipt_id"],"gate5_evidence_identity":receipt["gate5_evidence_identity"],"normal_impulse_n_s":contact["normal_impulse_n_s"],"tangent_impulse_norm_n_s":contact["tangent_impulse_norm_n_s"],"friction_limit_n_s":contact["friction_limit_n_s"],"contact_kinetic_dissipation_j":receipt["contact_kinetic_dissipation_j"],"maximum_final_penetration_m":receipt["maximum_final_penetration_m"],"rotation_covariance_verified":True,"complementarity_verified":True,"coulomb_maximum_dissipation_verified":True,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-645-deformable-contact-friction-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
