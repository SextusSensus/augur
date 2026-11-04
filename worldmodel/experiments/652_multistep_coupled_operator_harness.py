from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multistep_coupled_operator_reconstruction import MultistepCoupledOperatorError,compile_multistep_coupled_operators
from src.nonlocal_tetrahedral_chain_contract import canonical
SEAL=ROOT/"data/round-651-packaging-regression-seal-evidence.json";G1=ROOT/"data/round-652-multistep-physical-belief-rollout-contract-evidence.json";G2=ROOT/"data/round-652-multistep-belief-reconciliation-evidence.json";G3=ROOT/"data/round-652-multistep-geometry-jacobian-evidence.json";D=ROOT/"examples/round652_multistep_physical_belief_rollout";ROLLOUT=D/"rollout-contract.json";BELIEF=D/"belief-reconciliation-input.json";GEOMETRY=D/"geometry-jacobian-policy.json";POLICY=D/"coupled-operator-policy.json";MESH=ROOT/"examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json";SCENE=ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json"
def compile_operator(policy=POLICY,gate3=G3):return compile_multistep_coupled_operators(SEAL,G1,G2,gate3,ROLLOUT,BELIEF,GEOMETRY,policy,MESH,SCENE)
def main()->int:
 r=compile_operator();rows=r["node_records"];checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate3_identity_and_receipt_replayed",r["gate_3_evidence_identity"]=="6456b8f8dff9bb721305ebe761bb53c300ac1e44e6f274c71fafcc12a584b7c4" and r["multistep_geometry_jacobian_receipt_id"]=="bb7ebe8400fb608c8febef03742cd0031bff3f3668dda8f335994d2e0e980cdf")
 ck("forty_node_operators_reconstructed",r["node_count"]==40 and r["operators_reconstructed_at_every_node"])
 ck("twenty_seven_dimensional_mass_metric_compliance",all(len(x["mass_matrix_kg"])==len(x["effective_metric"])==len(x["compliance_operator"])==27 for x in rows))
 ck("six_dimensional_delassus",all(len(x["delassus_operator_kg_inverse"])==6 and all(len(y)==6 for y in x["delassus_operator_kg_inverse"]) for x in rows))
 ck("effective_metrics_positive_definite",r["minimum_effective_metric_eigenvalue"]>=.001)
 ck("delassus_operators_positive_definite",r["minimum_delassus_eigenvalue_kg_inverse"]>=.001)
 ck("cross_contact_coupling_present",r["minimum_cross_contact_block_frobenius_kg_inverse"]>=1.)
 ck("inverse_closure_at_numerical_precision",r["maximum_inverse_closure_error"]<=1e-10)
 ck("all_operators_symmetric",r["maximum_symmetry_error"]<=1e-12)
 ck("contact_generalized_energy_duality",r["maximum_duality_error_j"]<=1e-10)
 ck("nonzero_coupled_probe_response",all(x["coupling_response_delta_norm_m_s"]>1e-3 for x in rows))
 ck("valid_fresh_edge_ranges",all(x["deformable_edge_count"]>0 and x["edge_length_range_m"][0]>0 and x["edge_length_range_m"][1]>=x["edge_length_range_m"][0] for x in rows))
 ck("fresh_observation_changes_delassus",r["fresh_observation_delassus_effect_frobenius_kg_inverse"]>=1e-10)
 ck("unique_coupled_operator_receipts",len({x["coupled_operator_receipt_id"] for x in rows})==40)
 ck("deterministic_multistep_operator_receipt",compile_operator()["multistep_coupled_operator_receipt_id"]==r["multistep_coupled_operator_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm652-g4-") as t:
  td=Path(t);out=td/"nested/operators.json";args=[sys.executable,str(ROOT/"build_multistep_coupled_operators.py"),"--seal",str(SEAL),"--gate1",str(G1),"--gate2",str(G2),"--gate3",str(G3),"--rollout-contract",str(ROLLOUT),"--belief-input",str(BELIEF),"--geometry-policy",str(GEOMETRY),"--operator-policy",str(POLICY),"--mesh",str(MESH),"--scene",str(SCENE),"--output",str(out)];run=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,timeout=180);source=json.loads(POLICY.read_text());att=[]
  muts=(lambda x:x.__setitem__("effective_step_s",.01),lambda x:x.__setitem__("deformable_edge_stiffness_n_m",0.),lambda x:x.__setitem__("minimum_delassus_eigenvalue_kg_inverse",1.),lambda x:x.__setitem__("minimum_cross_contact_block_frobenius_kg_inverse",10.),lambda x:x.__setitem__("compliance_model","identity"),lambda x:x["modalities"].__setitem__("image_output",True),lambda x:x["authority"].__setitem__("physical_execution_authorized",True))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(source);mut(z);p=td/f"a{i}.json";p.write_bytes(canonical(z))
   try:compile_operator(p);att.append(False)
   except (MultistepCoupledOperatorError,ValueError,OSError):att.append(True)
  bad=json.loads(G3.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad.json";bp.write_bytes(canonical(bad))
  try:compile_operator(POLICY,bp);att.append(False)
  except (MultistepCoupledOperatorError,ValueError,OSError):att.append(True)
  installed=json.loads(out.read_text()) if out.is_file() else {};ck("cli_and_step_stiffness_spd_coupling_model_modality_authority_gate3_controls",run.returncode==0 and installed.get("multistep_coupled_operator_receipt_id")==r["multistep_coupled_operator_receipt_id"] and all(att) and not any(r[k] for k in ("contact_response_solved","rollout_dynamics_executed","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round652.multistep-coupled-operator-evidence.v1","round":652,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate_3_evidence_identity":r["gate_3_evidence_identity"],"multistep_geometry_jacobian_receipt_id":r["multistep_geometry_jacobian_receipt_id"],"multistep_coupled_operator_receipt_id":r["multistep_coupled_operator_receipt_id"],"node_count":r["node_count"],"minimum_effective_metric_eigenvalue":r["minimum_effective_metric_eigenvalue"],"minimum_delassus_eigenvalue_kg_inverse":r["minimum_delassus_eigenvalue_kg_inverse"],"minimum_cross_contact_block_frobenius_kg_inverse":r["minimum_cross_contact_block_frobenius_kg_inverse"],"maximum_inverse_closure_error":r["maximum_inverse_closure_error"],"maximum_duality_error_j":r["maximum_duality_error_j"],"fresh_observation_delassus_effect_frobenius_kg_inverse":r["fresh_observation_delassus_effect_frobenius_kg_inverse"],"contact_response_solved":False,"rollout_dynamics_executed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-652-multistep-coupled-operator-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
