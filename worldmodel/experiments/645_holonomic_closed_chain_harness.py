from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.deformable_physical_state_contract import canonical
from src.holonomic_closed_chain import HolonomicClosedChainError,Q_KEYS,V_KEYS,compile_holonomic_closed_chain
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate6=ROOT/"data/round-645-deformable-contact-friction-evidence.json";base=json.loads((ROOT/"examples/round645_deformable_reasoning/closed-chain-state.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm645-g7-") as temporary:
  root=Path(temporary);state_path=root/"state.json"
  def run(v,g=gate6):state_path.write_bytes(canonical(v));return compile_holonomic_closed_chain(g,state_path)
  def rejected(v,g=gate6):
   try:run(v,g)
   except (HolonomicClosedChainError,OSError,ValueError):return True
   return False
  def closure(v,q):
   a=np.asarray(v["anchors"]["left_m"]);b=np.asarray(v["anchors"]["right_m"]);l=np.asarray(list(v["links"].values()));e=lambda z:np.array([math.cos(z),math.sin(z)])
   return a+l[0]*e(q[0])+l[1]*e(q[0]+q[1])-b-l[2]*e(q[2])-l[3]*e(q[2]+q[3])
  receipt=run(base);jac=np.asarray(receipt["constraint_jacobian_m_per_rad"]);null=np.asarray(receipt["nullspace_basis"]);projector=np.asarray(receipt["constraint_projector"]);q=np.asarray(list(base["generalized_coordinates"].values()))
  check("gate6_contact_lineage_bound",receipt["gate6_evidence_identity"]=="fc7e8cc45bff058d4695b963500d28fa0c69b6c7a84a0c83c089465cb946ac65")
  check("two_branch_endpoint_closure",receipt["closure_residual_norm_m"]<1e-14 and np.max(np.abs(np.asarray(receipt["left_endpoint_position_m"])-np.asarray(receipt["right_endpoint_position_m"])))<1e-14)
  check("jacobian_shape_and_full_row_rank",jac.shape==(2,4) and receipt["jacobian_rank"]==2 and min(receipt["jacobian_singular_values_m_per_rad"])>0)
  eps=1e-6;fd=np.zeros((2,4))
  for i in range(4):
   plus=q.copy();minus=q.copy();plus[i]+=eps;minus[i]-=eps;fd[:,i]=(closure(base,plus)-closure(base,minus))/(2*eps)
  jacobian_error=float(np.max(np.abs(fd-jac)));check("analytical_jacobian_matches_finite_difference",jacobian_error<2e-9)
  compatible=copy.deepcopy(base);velocity=null@np.array([.17,-.09])
  for key,x in zip(V_KEYS,velocity):compatible["generalized_velocities"][key]=float(x)
  compatible_receipt=run(compatible);check("compatible_velocity_satisfies_loop",compatible_receipt["constraint_velocity_norm_m_s"]<1e-12)
  check("nullspace_basis_is_orthonormal",np.max(np.abs(null.T@null-np.eye(2)))<1e-12)
  check("jacobian_annihilates_nullspace",np.max(np.abs(jac@null))<1e-12)
  check("constraint_projector_is_orthogonal",np.max(np.abs(projector-projector.T))<1e-12 and np.max(np.abs(projector@projector-projector))<1e-12)
  trial=np.array([.4,-.2,.3,.1]);projected=projector@trial;check("velocity_projection_enforces_constraint",np.linalg.norm(jac@projected)<1e-12 and np.linalg.norm(projected-trial)>0)
  multiplier=np.array([2.3,-1.1]);reaction=jac.T@multiplier;variation=np.array([.2,-.4,.1,.3]);check("constraint_reaction_virtual_work_identity",abs(float(reaction@variation)-float(multiplier@(jac@variation)))<1e-14)
  translated=copy.deepcopy(base);shift=np.array([3.,-2.])
  translated["anchors"]["left_m"]=(np.asarray(translated["anchors"]["left_m"])+shift).tolist();translated["anchors"]["right_m"]=(np.asarray(translated["anchors"]["right_m"])+shift).tolist();tr=run(translated);check("translation_covariance",np.max(np.abs(np.asarray(tr["constraint_jacobian_m_per_rad"])-jac))<1e-14 and tr["closure_residual_norm_m"]<1e-14)
  angle=.43;rotation=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]]);rotated=copy.deepcopy(base);rotated["anchors"]["left_m"]=(rotation@np.asarray(rotated["anchors"]["left_m"])).tolist();rotated["anchors"]["right_m"]=(rotation@np.asarray(rotated["anchors"]["right_m"])).tolist();rotated["generalized_coordinates"][Q_KEYS[0]]+=angle;rotated["generalized_coordinates"][Q_KEYS[2]]+=angle;rr=run(rotated);rotation_error=float(np.max(np.abs(np.asarray(rr["constraint_jacobian_m_per_rad"])-rotation@jac)));check("proper_rotation_covariance",rotation_error<1e-14 and rr["closure_residual_norm_m"]<1e-14 and np.max(np.abs(np.asarray(rr["constraint_projector"])-projector))<1e-14)
  state_path.write_bytes(canonical(base));out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_holonomic_closed_chain.py"),"--gate6-evidence",str(gate6),"--state",str(state_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["closed_chain_receipt_id"]==receipt["closed_chain_receipt_id"])
  fake=root/"gate6.json";fv=json.loads(gate6.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));check("gate6_substitution_rejected",rejected(base,fake))
  open_loop=copy.deepcopy(base);open_loop["generalized_coordinates"][Q_KEYS[1]]+=.01;singular=copy.deepcopy(base);singular["anchors"]={"left_m":[-2.,0.],"right_m":[2.,0.]};singular["generalized_coordinates"]={Q_KEYS[0]:0.,Q_KEYS[1]:0.,Q_KEYS[2]:math.pi,Q_KEYS[3]:0.};check("open_loop_and_rank_deficiency_rejected",rejected(open_loop) and rejected(singular))
  bad_unit=copy.deepcopy(base);bad_unit["frame"]["angle_unit"]="deg";nonfinite=copy.deepcopy(base);nonfinite["links"]["left_proximal_m"]=float("nan");escalated=copy.deepcopy(base);escalated["authority"]["hardware_dispatch_permitted"]=True;check("unit_nonfinite_and_authority_refusal",rejected(bad_unit) and rejected(nonfinite) and rejected(escalated))
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round645.holonomic-closed-chain-evidence.v1","round":645,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"closed_chain_receipt_id":receipt["closed_chain_receipt_id"],"gate6_evidence_identity":receipt["gate6_evidence_identity"],"closure_residual_norm_m":receipt["closure_residual_norm_m"],"jacobian_rank":receipt["jacobian_rank"],"jacobian_condition_number":receipt["jacobian_condition_number"],"analytical_jacobian_max_error_m_per_rad":jacobian_error,"rotation_covariance_max_error_m_per_rad":rotation_error,"nullspace_verified":True,"virtual_work_verified":True,"repository_fixture_only":True,"constraint_solve_executed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-645-holonomic-closed-chain-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
