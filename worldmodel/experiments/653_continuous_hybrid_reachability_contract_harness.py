from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.continuous_hybrid_reachability_contract import ContinuousHybridReachabilityContractError,compile_continuous_hybrid_reachability_contract
from src.nonlocal_tetrahedral_chain_contract import canonical
SEAL=ROOT/"data/round-652-packaging-regression-seal-evidence.json";CONTRACT=ROOT/"specs/round653_gate1_continuous_hybrid_reachability_contract.json"
def compile_contract(path=CONTRACT,seal=SEAL):return compile_continuous_hybrid_reachability_contract(seal,path)
def main()->int:
 r=compile_contract();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("round652_seal_identity_and_authority_bound",r["round_652_seal_evidence_identity"]=="ba89646f39c349592edf378ddd53729ac3f528448928a0471522a66602c56fd1" and not r["physical_execution_authorized"])
 ck("five_dimension_closed_continuous_box",r["uncertainty_dimension"]==5 and r["domain_is_continuous"] and all(a["lower"]<a["upper"] for a in r["uncertainty_axes"]))
 expected_widths={"rigid_center_x_offset_m":4e-7,"rigid_center_y_offset_m":4e-7,"rigid_center_z_offset_m":1e-8,"rigid_normal_velocity_offset_m_s":4e-4,"actuator_gain":.04};ck("dimensioned_axis_widths_exact",set(r["axis_widths"])==set(expected_widths) and all(abs(r["axis_widths"][k]-v)<=1e-15*max(1.,abs(v)) for k,v in expected_widths.items()))
 ck("endpoint_vertices_are_diagnostics_not_proof",r["diagnostic_endpoint_vertex_count"]==32 and len(r["endpoint_vertices"])==32 and not r["endpoint_vertices_are_containment_proof"])
 ck("second_order_taylor_interval_remainder_required",r["validated_numerics"]["enclosure"]=="second_order_taylor_model_with_interval_remainder")
 ck("outward_rounding_required",r["validated_numerics"]["rounding"]=="outward_directed")
 ck("dependency_symbols_preserved_across_depth",r["validated_numerics"]["dependency_tracking"]=="named_noise_symbols_preserved_across_depth")
 ck("finite_subdivision_budget_explicit",r["validated_numerics"]["maximum_subdivision_depth"]==12 and r["validated_numerics"]["minimum_axis_width_fraction"]==2**-12)
 ck("four_hybrid_contact_modes_complete",r["hybrid_modes"]==["separated","environment_contact","interbody_contact","coupled_environment_and_interbody_contact"])
 ck("every_mode_has_guard_and_flow_obligation",all(x["guard_coverage_required"] and x["flow_inclusion_required"] for x in r["mode_obligations"]))
 ck("contact_modes_require_reset_inclusion",not r["mode_obligations"][0]["reset_inclusion_required"] and all(x["reset_inclusion_required"] for x in r["mode_obligations"][1:]))
 ck("five_physical_subdivision_triggers_frozen",len(r["subdivision_triggers"])==5 and "stick_slide_regime_indeterminate" in r["subdivision_triggers"])
 ck("seven_inclusion_certificates_required",len(r["required_certificates"])==7 and "child_union_covers_parent" in r["required_certificates"])
 ck("unresolved_cells_force_abstention_without_claim",r["unresolved_cells_require_abstention"] and not r["continuous_containment_claimed"] and not r["reachability_executed"])
 ck("deterministic_contract_receipt",compile_contract()["continuous_hybrid_reachability_contract_receipt_id"]==r["continuous_hybrid_reachability_contract_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm653-g1-") as t:
  td=Path(t);out=td/"nested/plan.json";run=subprocess.run([sys.executable,str(ROOT/"build_continuous_hybrid_reachability_contract.py"),"--seal",str(SEAL),"--contract",str(CONTRACT),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);base=json.loads(CONTRACT.read_text());refused=[]
  muts=(lambda x:x["uncertainty_domain"].__setitem__("continuum_cardinality","32"),lambda x:x["uncertainty_domain"].__setitem__("endpoint_vertices_are_diagnostics_only",False),lambda x:x["validated_numerics"].__setitem__("rounding","nearest"),lambda x:x["validated_numerics"].__setitem__("maximum_subdivision_depth",0),lambda x:x["hybrid_modes"].remove("coupled_environment_and_interbody_contact"),lambda x:x["claim_policy"].__setitem__("unresolved_or_budget_exhausted","select"),lambda x:x["modalities"].__setitem__("video_input",True),lambda x:x["authority"].__setitem__("physical_execution_authorized",True))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:compile_contract(p);refused.append(False)
   except (ContinuousHybridReachabilityContractError,ValueError,OSError):refused.append(True)
  bad=json.loads(SEAL.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad-seal.json";bp.write_bytes(canonical(bad))
  try:compile_contract(CONTRACT,bp);refused.append(False)
  except (ContinuousHybridReachabilityContractError,ValueError,OSError):refused.append(True)
  cli=json.loads(out.read_text()) if out.is_file() else {};ck("cli_and_domain_numerics_mode_claim_modality_authority_lineage_controls",run.returncode==0 and cli.get("continuous_hybrid_reachability_contract_receipt_id")==r["continuous_hybrid_reachability_contract_receipt_id"] and all(refused) and not any(r[k] for k in ("visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round653.continuous-hybrid-reachability-contract-evidence.v1","round":653,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_652_seal_evidence_identity":r["round_652_seal_evidence_identity"],"continuous_hybrid_reachability_contract_receipt_id":r["continuous_hybrid_reachability_contract_receipt_id"],"uncertainty_dimension":r["uncertainty_dimension"],"diagnostic_endpoint_vertex_count":r["diagnostic_endpoint_vertex_count"],"hybrid_mode_count":len(r["hybrid_modes"]),"continuous_containment_claimed":False,"reachability_executed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-653-continuous-hybrid-reachability-contract-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
