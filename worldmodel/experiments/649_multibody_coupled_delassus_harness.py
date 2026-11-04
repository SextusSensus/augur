from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multibody_coupled_delassus import MultibodyCoupledDelassusError,compile_multibody_coupled_delassus
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 p={"gate4":ROOT/"data/round-649-multibody-contact-frame-jacobian-evidence.json","gate3":ROOT/"data/round-649-multibody-continuous-event-order-evidence.json","gate2":ROOT/"data/round-649-multibody-contact-candidate-witness-evidence.json","gate1":ROOT/"data/round-649-multibody-contact-graph-scene-contract-evidence.json","predecessor":ROOT/"data/round-648-packaging-regression-seal-evidence.json","mesh":ROOT/"examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json","scene":ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json","candidate_query":ROOT/"examples/round649_multibody_contact_graph/contact-candidate-query.json","event_query":ROOT/"examples/round649_multibody_contact_graph/continuous-event-order-query.json","jacobian_query":ROOT/"examples/round649_multibody_contact_graph/contact-jacobian-query.json","delassus_query":ROOT/"examples/round649_multibody_contact_graph/coupled-delassus-query.json"};q=json.loads(p["delassus_query"].read_text(encoding="utf-8"));names=tuple(p)
 def compile_value(value=q,g4=p["gate4"]):
  with tempfile.TemporaryDirectory(prefix="wm649-g5-value-") as t:
   x=Path(t)/"query.json";x.write_bytes(canonical(value));args=[g4]+[p[n] for n in names[1:-1]]+[x];return compile_multibody_coupled_delassus(*args)
 def rejected(value=q,g4=p["gate4"]):
  try:compile_value(value,g4)
  except (MultibodyCoupledDelassusError,OSError,ValueError):return True
  return False
 r=compile_multibody_coupled_delassus(*[p[n] for n in names]);W=r["delassus_operator"]
 check("gate4_identity_and_receipt_bound",r["gate_4_evidence_identity"]=="9a501bb5f1a8dbb4215574fb5002293ed8eb35c542f57c31f3bc0090258cf61a" and r["multibody_contact_jacobian_receipt_id"]=="9d3cdf191792f0b89b2e2ee8daff1eead90866da32cbd7fc441826fc6394fd4f")
 check("coupled_operator_contract_verified",r["schema"]=="worldmodel.multibody-coupled-delassus.v1" and r["status"]=="coupled_deformable_rigid_environment_operator_verified")
 check("dimensioned_27_by_27_effective_metric",r["generalized_dimension"]==27 and len(r["effective_metric"])==27 and all(len(x)==27 for x in r["effective_metric"]))
 check("deformable_graph_mass_and_tangent_present",r["deformable_edge_count"]==15 and abs(r["deformable_mass_kg"]-1166.6666666666667)<1e-12)
 check("rigid_mass_and_rotational_inertia_present",r["rigid_mass_kg"]==2 and r["rigid_principal_inertia_kg_m2"]==[.008,.008,.008])
 check("effective_metric_symmetric_positive",r["minimum_effective_metric_eigenvalue"]>=.001 and r["maximum_effective_metric_symmetry_error"]<=1e-12)
 check("dimensioned_6_by_6_delassus",r["contact_dimension"]==6 and len(W)==6 and all(len(x)==6 for x in W))
 check("delassus_symmetric_positive",r["minimum_delassus_eigenvalue_kg_inverse"]>=1e-6 and r["maximum_delassus_symmetry_error"]<=1e-12)
 check("cross_contact_interaction_nonzero",r["cross_contact_block_frobenius_kg_inverse"]>=.01)
 check("rigid_angular_inertia_materially_contributes",r["angular_inertia_contribution_frobenius_kg_inverse"]>=1.)
 check("off_diagonal_terms_change_response",r["off_diagonal_response_delta_norm_m_s"]>=.001)
 check("mass_contact_quadratic_duality",r["mass_contact_duality_error_j"]<=1e-12 and abs(r["contact_quadratic_j"]-r["mass_metric_quadratic_j"])<=1e-12)
 check("operator_only_nonexecuting_boundary",not any(r[n] for n in ("contact_response_solved","simulation_step_computed","physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_multibody_coupled_delassus(*[p[n] for n in names])["multibody_delassus_receipt_id"]==r["multibody_delassus_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm649-g5-") as t:
  root=Path(t);out=root/"deep/output.json";cmd=[sys.executable,str(ROOT/"build_multibody_coupled_delassus.py")]
  for n,x in p.items():cmd.extend(["--"+n.replace("_","-"),str(x)])
  cmd.extend(["--output",str(out)]);run=subprocess.run(cmd,cwd=root,capture_output=True,text=True);check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text(encoding="utf-8"))["multibody_delassus_receipt_id"]==r["multibody_delassus_receipt_id"])
  step=copy.deepcopy(q);step["effective_step_s"]=-.001;threshold=copy.deepcopy(q);threshold["minimum_cross_contact_block_frobenius_kg_inverse"]=10.;authority=copy.deepcopy(q);authority["authority"]["physical_execution_authorized"]=True;g=json.loads(p["gate4"].read_text(encoding="utf-8"));g["evidence_identity"]="0"*64;bad=root/"gate4.json";bad.write_bytes(canonical(g));check("step_threshold_authority_and_lineage_attacks_rejected",rejected(step) and rejected(threshold) and rejected(authority) and rejected(g4=bad))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round649.multibody-coupled-delassus-evidence.v1","round":649,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"multibody_delassus_receipt_id":r["multibody_delassus_receipt_id"],"gate_4_evidence_identity":r["gate_4_evidence_identity"],"minimum_effective_metric_eigenvalue":r["minimum_effective_metric_eigenvalue"],"minimum_delassus_eigenvalue_kg_inverse":r["minimum_delassus_eigenvalue_kg_inverse"],"cross_contact_block_frobenius_kg_inverse":r["cross_contact_block_frobenius_kg_inverse"],"angular_inertia_contribution_frobenius_kg_inverse":r["angular_inertia_contribution_frobenius_kg_inverse"],"off_diagonal_response_delta_norm_m_s":r["off_diagonal_response_delta_norm_m_s"],"mass_contact_duality_error_j":r["mass_contact_duality_error_j"],"repository_fixture_only":True,"contact_response_solved":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-649-multibody-coupled-delassus-evidence.json").write_bytes(canonical(e))
 if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
