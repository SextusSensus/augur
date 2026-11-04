from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.deformable_physical_state_contract import canonical
from src.hyperelastic_energy_stress import HyperelasticMaterialError,compile_hyperelastic_energy_stress
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-645-deformable-physical-state-contract-evidence.json";gate2=ROOT/"data/round-645-objective-tetrahedral-deformation-evidence.json";base=json.loads((ROOT/"examples/round645_deformable_reasoning/tetrahedral-state.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm645-g3-") as temporary:
  root=Path(temporary);state_path=root/"state.json"
  def write(v):state_path.write_bytes(canonical(v))
  def run(v):write(v);return compile_hyperelastic_energy_stress(gate1,gate2,state_path)
  def transformed(a,t=(.2,-.1,.3)):
   v=copy.deepcopy(base)
   for n in v["nodes"]:n["position_m"]=(a@np.asarray(n["reference_position_m"])+np.asarray(t)).tolist()
   return v
  def rejected(v,g2=gate2):
   write(v)
   try:compile_hyperelastic_energy_stress(gate1,g2,state_path)
   except (HyperelasticMaterialError,OSError,ValueError):return True
   return False
  rest=run(base);p0=np.asarray(rest["first_piola_kirchhoff_stress_pa"]);s0=np.asarray(rest["second_piola_kirchhoff_stress_pa"]);sigma0=np.asarray(rest["cauchy_stress_pa"])
  check("gate2_objective_lineage_bound",rest["gate2_evidence_identity"]=="3f5f6bcaf208ff9aac8ef4c1826ed696457a23496ace950be816b32f2abb5969")
  check("rest_energy_exactly_zero",abs(rest["strain_energy_density_j_m3"])<1e-12 and abs(rest["element_strain_energy_j"])<1e-12)
  check("rest_first_piola_zero",np.max(np.abs(p0))<1e-12)
  check("rest_second_piola_zero",np.max(np.abs(s0))<1e-12)
  check("rest_cauchy_zero",np.max(np.abs(sigma0))<1e-12)
  a=np.diag([1.2,.8,1.1]);stretch=run(transformed(a));mu=stretch["lame_mu_pa"];lam=stretch["lame_lambda_pa"];j=np.linalg.det(a);lj=math.log(j);expected_w=.5*mu*(np.sum(a*a)-3)-mu*lj+.5*lam*lj*lj;expected_p=mu*(a-np.linalg.inv(a).T)+lam*lj*np.linalg.inv(a).T
  check("analytical_diagonal_energy",abs(stretch["strain_energy_density_j_m3"]-expected_w)<1e-10*max(1.,abs(expected_w)))
  check("analytical_diagonal_first_piola",np.max(np.abs(np.asarray(stretch["first_piola_kirchhoff_stress_pa"])-expected_p))<1e-9*max(1.,np.max(np.abs(expected_p))))
  check("positive_deformation_energy",stretch["strain_energy_density_j_m3"]>0 and stretch["element_strain_energy_j"]>0)
  eps=1e-6;finite_difference=np.zeros((3,3))
  for i in range(3):
   for k in range(3):
    plus=a.copy();minus=a.copy();plus[i,k]+=eps;minus[i,k]-=eps
    finite_difference[i,k]=(run(transformed(plus))["strain_energy_density_j_m3"]-run(transformed(minus))["strain_energy_density_j_m3"])/(2*eps)
  check("first_piola_is_energy_gradient",np.max(np.abs(finite_difference-expected_p))<2e-4*max(1.,np.max(np.abs(expected_p))))
  angle=.47;q=np.array([[math.cos(angle),-math.sin(angle),0.],[math.sin(angle),math.cos(angle),0.],[0.,0.,1.]])
  rotated=run(transformed(q@a,(-.7,.8,1.2)));pr=np.asarray(rotated["first_piola_kirchhoff_stress_pa"]);sr=np.asarray(rotated["second_piola_kirchhoff_stress_pa"]);sigmar=np.asarray(rotated["cauchy_stress_pa"]);p=np.asarray(stretch["first_piola_kirchhoff_stress_pa"]);s=np.asarray(stretch["second_piola_kirchhoff_stress_pa"]);sigma=np.asarray(stretch["cauchy_stress_pa"])
  check("energy_objective_under_superposed_rotation",abs(rotated["strain_energy_density_j_m3"]-stretch["strain_energy_density_j_m3"])<1e-9)
  check("stress_objectivity_transformations",np.max(np.abs(pr-q@p))<1e-8 and np.max(np.abs(sr-s))<1e-8 and np.max(np.abs(sigmar-q@sigma@q.T))<1e-8)
  check("stress_measure_identities_and_symmetry",max(stretch["piola_cauchy_identity_residual_pa"],stretch["first_second_piola_identity_residual_pa"],stretch["second_piola_symmetry_residual_pa"],stretch["cauchy_symmetry_residual_pa"])<1e-8)
  write(base);out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_hyperelastic_energy_stress.py"),"--gate1-evidence",str(gate1),"--gate2-evidence",str(gate2),"--state",str(state_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["hyperelastic_receipt_id"]==rest["hyperelastic_receipt_id"])
  fake=root/"gate2.json";fv=json.loads(gate2.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));check("gate2_substitution_rejected",rejected(base,fake))
  inverted=copy.deepcopy(base);inverted["nodes"][1]["position_m"],inverted["nodes"][2]["position_m"]=inverted["nodes"][2]["position_m"],inverted["nodes"][1]["position_m"];check("inverted_state_rejected",rejected(inverted))
  escalated=copy.deepcopy(base);escalated["authority"]["physical_execution_authorized"]=True;check("authority_escalation_rejected",rejected(escalated))
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round645.hyperelastic-energy-stress-evidence.v1","round":645,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"hyperelastic_receipt_id":rest["hyperelastic_receipt_id"],"gate2_evidence_identity":rest["gate2_evidence_identity"],"rest_energy_density_j_m3":rest["strain_energy_density_j_m3"],"analytical_stretch_energy_density_j_m3":stretch["strain_energy_density_j_m3"],"maximum_stress_objectivity_residual_pa":float(max(np.max(np.abs(pr-q@p)),np.max(np.abs(sr-s)),np.max(np.abs(sigmar-q@sigma@q.T)))),"energy_gradient_verified":True,"stress_measure_identities_verified":True,"repository_fixture_only":True,"internal_force_computed":False,"dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-645-hyperelastic-energy-stress-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
