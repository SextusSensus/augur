from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.deformable_physical_state_contract import canonical
from src.objective_tetrahedral_deformation import ObjectiveDeformationError,compile_objective_deformation
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-645-deformable-physical-state-contract-evidence.json";base=json.loads((ROOT/"examples/round645_deformable_reasoning/tetrahedral-state.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm645-g2-") as temporary:
  root=Path(temporary);state_path=root/"state.json"
  def write(v):state_path.write_bytes(canonical(v))
  def run(v):write(v);return compile_objective_deformation(gate1,state_path)
  def rejected(v,g=gate1):
   write(v)
   try:compile_objective_deformation(g,state_path)
   except (ObjectiveDeformationError,OSError,ValueError):return True
   return False
  receipt=run(base);f=np.asarray(receipt["deformation_gradient"]);r=np.asarray(receipt["proper_rotation"]);stretch=np.asarray(receipt["right_stretch"]);strain=np.asarray(receipt["green_lagrange_strain"])
  check("gate1_contract_lineage_bound",receipt["gate1_evidence_identity"]=="1edc834c86157765d1d8ea8a72b2a62c1404b11213c11b6b121fa2946b9212af")
  check("identity_deformation_gradient",np.max(np.abs(f-np.eye(3)))<1e-14)
  check("positive_unit_jacobian",abs(receipt["jacobian_determinant"]-1.)<1e-14)
  check("proper_orthogonal_rotation",abs(np.linalg.det(r)-1.)<1e-14 and receipt["rotation_orthogonality_residual"]<1e-14)
  check("symmetric_positive_stretch",np.max(np.abs(stretch-stretch.T))<1e-14 and np.min(np.linalg.eigvalsh(stretch))>0)
  check("rigid_translation_zero_strain",np.max(np.abs(strain))<1e-14 and receipt["green_strain_frobenius_norm"]<1e-14)
  translated=copy.deepcopy(base)
  for node in translated["nodes"]:node["position_m"]=[x+d for x,d in zip(node["position_m"],[2.,-3.,4.])]
  t=run(translated);check("translation_objectivity",np.max(np.abs(np.asarray(t["deformation_gradient"])-np.eye(3)))<1e-14 and t["green_strain_frobenius_norm"]<1e-14)
  angle=.61;q=np.array([[math.cos(angle),-math.sin(angle),0.],[math.sin(angle),math.cos(angle),0.],[0.,0.,1.]])
  rotated=copy.deepcopy(base)
  for node in rotated["nodes"]:node["position_m"]=(q@np.asarray(node["position_m"])+np.array([.7,-.4,.2])).tolist()
  rr=run(rotated);check("proper_rotation_objectivity",np.max(np.abs(np.asarray(rr["deformation_gradient"])-q))<2e-15 and np.max(np.abs(np.asarray(rr["proper_rotation"])-q))<2e-15 and rr["green_strain_frobenius_norm"]<2e-15)
  stretch_state=copy.deepcopy(base);a=np.diag([1.2,.8,1.1]);translation=np.array([.2,-.1,.3])
  for node in stretch_state["nodes"]:node["position_m"]=(a@np.asarray(node["reference_position_m"])+translation).tolist()
  sr=run(stretch_state);expected_green=np.diag([.22,-.18,.105]);check("analytical_diagonal_stretch",np.max(np.abs(np.asarray(sr["deformation_gradient"])-a))<1e-14 and np.max(np.abs(np.asarray(sr["green_lagrange_strain"])-expected_green))<1e-14 and np.max(np.abs(np.asarray(sr["principal_stretches"])-np.array([1.2,1.1,.8])))<1e-14)
  superposed=copy.deepcopy(stretch_state)
  for node in superposed["nodes"]:node["position_m"]=(q@np.asarray(node["position_m"])+np.array([-1.,.5,2.])).tolist()
  so=run(superposed);check("superposed_rotation_preserves_strain",np.max(np.abs(np.asarray(so["right_cauchy_green"])-np.asarray(sr["right_cauchy_green"])))<3e-15 and np.max(np.abs(np.asarray(so["green_lagrange_strain"])-expected_green))<3e-15)
  write(base);out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_objective_tetrahedral_deformation.py"),"--gate1-evidence",str(gate1),"--state",str(state_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["objective_deformation_receipt_id"]==receipt["objective_deformation_receipt_id"])
  fake=root/"gate1.json";fake_value=json.loads(gate1.read_text());fake_value["evidence_identity"]="0"*64;fake.write_bytes(canonical(fake_value));check("gate1_substitution_rejected",rejected(base,fake))
  inverted=copy.deepcopy(base);inverted["nodes"][1]["position_m"],inverted["nodes"][2]["position_m"]=inverted["nodes"][2]["position_m"],inverted["nodes"][1]["position_m"];check("current_inversion_rejected",rejected(inverted))
  singular=copy.deepcopy(base);singular["nodes"][3]["position_m"]=[.3,0.,.3];check("current_singularity_rejected",rejected(singular))
  nonfinite=copy.deepcopy(base);nonfinite["nodes"][2]["position_m"][1]=float("nan");check("nonfinite_current_state_rejected",rejected(nonfinite))
  escalated=copy.deepcopy(base);escalated["authority"]["dynamics_execution_permitted"]=True;check("authority_escalation_rejected",rejected(escalated))
  write(base);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round645.objective-tetrahedral-deformation-evidence.v1","round":645,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"objective_deformation_receipt_id":receipt["objective_deformation_receipt_id"],"gate1_evidence_identity":receipt["gate1_evidence_identity"],"identity_jacobian_determinant":receipt["jacobian_determinant"],"identity_green_strain_norm":receipt["green_strain_frobenius_norm"],"maximum_rigid_rotation_strain_norm":rr["green_strain_frobenius_norm"],"analytical_stretch_jacobian_determinant":sr["jacobian_determinant"],"polar_decomposition_verified":True,"translation_objectivity_verified":True,"rotation_objectivity_verified":True,"inversion_refusal_verified":True,"repository_fixture_only":True,"stress_computed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-645-objective-tetrahedral-deformation-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
