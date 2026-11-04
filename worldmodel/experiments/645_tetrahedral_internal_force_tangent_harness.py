from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.deformable_physical_state_contract import canonical
from src.hyperelastic_energy_stress import compile_hyperelastic_energy_stress
from src.tetrahedral_internal_force_tangent import TetrahedralForceTangentError,compile_tetrahedral_internal_force_tangent
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-645-deformable-physical-state-contract-evidence.json";gate2=ROOT/"data/round-645-objective-tetrahedral-deformation-evidence.json";gate3=ROOT/"data/round-645-hyperelastic-energy-stress-evidence.json";base=json.loads((ROOT/"examples/round645_deformable_reasoning/tetrahedral-state.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm645-g4-") as temporary:
  root=Path(temporary);state_path=root/"state.json"
  def write(v):state_path.write_bytes(canonical(v))
  def run(v):write(v);return compile_tetrahedral_internal_force_tangent(gate1,gate2,gate3,state_path)
  def energy(v):write(v);return compile_hyperelastic_energy_stress(gate1,gate2,state_path)["element_strain_energy_j"]
  def deform(a,t=(.2,-.1,.3)):
   v=copy.deepcopy(base)
   for n in v["nodes"]:n["position_m"]=(a@np.asarray(n["reference_position_m"])+np.asarray(t)).tolist()
   return v
  def shifted(v,index,axis,delta):
   w=copy.deepcopy(v);w["nodes"][index]["position_m"][axis]+=delta;return w
  def rejected(v,g3=gate3):
   write(v)
   try:compile_tetrahedral_internal_force_tangent(gate1,gate2,g3,state_path)
   except (TetrahedralForceTangentError,OSError,ValueError):return True
   return False
  rest=run(base);g0=np.asarray(rest["potential_energy_gradient_n"]);k0=np.asarray(rest["consistent_energy_hessian_n_m"])
  check("gate3_constitutive_lineage_bound",rest["gate3_evidence_identity"]=="fb196bdd8d6e34285a68c37093252e2ddbcb73c131f2d4a8a520438980656566")
  check("rest_internal_force_zero",np.max(np.abs(g0))<1e-9)
  check("tangent_shape_and_finiteness",k0.shape==(12,12) and np.all(np.isfinite(k0)))
  check("rest_tangent_symmetric",np.max(np.abs(k0-k0.T))<1e-9)
  translations=[np.tile(np.eye(3)[i],4) for i in range(3)];check("three_translation_null_modes",max(np.linalg.norm(k0@v) for v in translations)<1e-8)
  x=np.asarray([n["position_m"] for n in base["nodes"]]);rotation_modes=[]
  for axis in np.eye(3):rotation_modes.append(np.concatenate([np.cross(axis,p-x.mean(axis=0)) for p in x]))
  check("three_infinitesimal_rotation_null_modes",max(np.linalg.norm(k0@v) for v in rotation_modes)<1e-7)
  state=deform(np.array([[1.15,.08,0.],[-.03,.86,.04],[.02,0.,1.09]]));receipt=run(state);g=np.asarray(receipt["potential_energy_gradient_n"]);force=np.asarray(receipt["restoring_internal_force_n"]);k=np.asarray(receipt["consistent_energy_hessian_n_m"])
  check("deformation_produces_nonzero_balanced_force",np.linalg.norm(force)>1. and receipt["net_internal_force_norm_n"]<1e-8)
  check("deformed_internal_moment_balance",receipt["net_internal_moment_norm_n_m"]<1e-8)
  check("deformed_tangent_symmetric",np.max(np.abs(k-k.T))<1e-7)
  eps=1e-6;fd_gradient=np.zeros(12);fd_tangent=np.zeros((12,12))
  for dof in range(12):
   a=dof//3;i=dof%3;plus=shifted(state,a,i,eps);minus=shifted(state,a,i,-eps);fd_gradient[dof]=(energy(plus)-energy(minus))/(2*eps);fd_tangent[:,dof]=(np.asarray(run(plus)["potential_energy_gradient_n"]).reshape(-1)-np.asarray(run(minus)["potential_energy_gradient_n"]).reshape(-1))/(2*eps)
  gradient_error=float(np.max(np.abs(fd_gradient-g.reshape(-1))));tangent_error=float(np.max(np.abs(fd_tangent-k)))
  check("nodal_force_is_energy_gradient",gradient_error<2e-4*max(1.,np.max(np.abs(g))))
  check("consistent_tangent_is_force_jacobian",tangent_error<3e-4*max(1.,np.max(np.abs(k))))
  direction=np.linspace(-.3,.4,12);directional_fd=(energy(shifted_vector(state,direction,eps))-energy(shifted_vector(state,direction,-eps)))/(2*eps);check("virtual_work_identity",abs(directional_fd-float(g.reshape(-1)@direction))<2e-4*max(1.,abs(directional_fd)))
  write(base);out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_tetrahedral_internal_force_tangent.py"),"--gate1-evidence",str(gate1),"--gate2-evidence",str(gate2),"--gate3-evidence",str(gate3),"--state",str(state_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["force_tangent_receipt_id"]==rest["force_tangent_receipt_id"])
  fake=root/"gate3.json";fv=json.loads(gate3.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));check("gate3_substitution_rejected",rejected(base,fake))
  inverted=copy.deepcopy(base);inverted["nodes"][1]["position_m"],inverted["nodes"][2]["position_m"]=inverted["nodes"][2]["position_m"],inverted["nodes"][1]["position_m"];check("inverted_state_rejected",rejected(inverted))
  escalated=copy.deepcopy(base);escalated["authority"]["dynamics_execution_permitted"]=True;check("authority_escalation_rejected",rejected(escalated))
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round645.tetrahedral-internal-force-tangent-evidence.v1","round":645,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"force_tangent_receipt_id":rest["force_tangent_receipt_id"],"gate3_evidence_identity":rest["gate3_evidence_identity"],"rest_force_norm_n":float(np.linalg.norm(g0)),"deformed_force_norm_n":float(np.linalg.norm(force)),"energy_gradient_max_error_n":gradient_error,"consistent_tangent_max_error_n_m":tangent_error,"force_balance_verified":True,"moment_balance_verified":True,"rigid_modes_verified":True,"repository_fixture_only":True,"time_integration_executed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-645-tetrahedral-internal-force-tangent-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
def shifted_vector(v,direction,scale):
 w=copy.deepcopy(v)
 for a in range(4):
  for i in range(3):w["nodes"][a]["position_m"][i]+=float(scale*direction[3*a+i])
 return w
if __name__=="__main__":raise SystemExit(main())
