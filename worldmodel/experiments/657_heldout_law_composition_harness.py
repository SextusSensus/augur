from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.heldout_law_composition import HeldoutLawCompositionError,compile_heldout_law_composition
from src.variable_scene_reasoning_contract import canonical
G6=ROOT/"data/round-657-multifamily-hybrid-evidence.json";G1=ROOT/"data/round-657-physical-law-compiler-contract-evidence.json";G2=ROOT/"data/round-657-dimension-dag-validation-evidence.json";G3P=ROOT/"specs/round657_gate3_interval_evaluation_policy.json";POLICY=ROOT/"specs/round657_gate7_heldout_law_composition_policy.json";BASE=ROOT/"examples/round657_physical_law_compiler/seven-family-typed-laws.json";LAWS=ROOT/"examples/round657_physical_law_compiler/heldout-seven-family-laws.json";BINDINGS=ROOT/"examples/round657_physical_law_compiler/heldout-interval-bindings.json";DS=ROOT/"src/dimension_dag_validator.py";IS=ROOT/"src/physical_law_interval_evaluator.py"
def build(g6=G6,policy=POLICY,laws=LAWS,bindings=BINDINGS,ds=DS,isource=IS,frozen=True):return compile_heldout_law_composition(g6,G1,G2,G3P,policy,BASE,laws,bindings,ds,isource,enforce_frozen_inputs=frozen)
def main():
 inputs=(G6,G1,G2,G3P,POLICY,BASE,LAWS,BINDINGS,DS,IS);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();rows={x["law_id"]:x for x in r["composition_certificates"]};checks=[]
 def check(n,p):checks.append({"name":n,"passed":bool(p)})
 check("gate6_multifamily_evidence_is_exact_and_self_verified",r["round_657_gate6_evidence_identity"]=="4517c378b24edfa42b7257eb2648b9e99edb56254708e5a44617e1e11b3685ee" and r["round_657_gate6_receipt_id"]=="95c4ab4e000e20a029a5952bff4ea32d717e4c6db3052c9c79c3e8caaf23e58c")
 check("all_seven_heldout_ids_are_disjoint_from_development_ids",r["law_ids_disjoint"] and len(r["heldout_law_ids"])==len(r["development_law_ids"])==7 and not set(r["heldout_law_ids"])&set(r["development_law_ids"]))
 check("every_required_law_family_has_one_heldout_composition_certificate",len(rows)==7 and {x["law_family"] for x in rows.values()}=={"kinematic","energy","constitutive","constraint","contact","actuation","observation"})
 check("heldout_dimension_compilation_covers_thirty_nodes_eight_operators_and_all_node_kinds",r["dimension_counts"]=={"quantity_count":8,"parameter_count":5,"law_count":7,"expression_node_count":30,"output_count":7,"unique_operator_count":8,"unique_node_kind_count":8})
 check("heldout_interval_compilation_covers_all_nodes_outputs_and_scalar_components",r["interval_counts"]=={"law_count":7,"node_interval_count":30,"output_interval_count":7,"scalar_interval_count":62} and all(x["all_domains_certified"] for x in rows.values()))
 check("new_dot_product_constraint_compiles_without_engine_changes",r["new_dot_product_constraint_compiled"] and rows["heldout-relative-distance-dot"]["node_count"]==4)
 accel=rows["heldout-acceleration-from-velocity"]["output_intervals"][0]["interval"];check("heldout_time_derivative_uses_new_declared_acceleration_enclosure",accel==[[-.5,-.2],[0.,.1],[.3,.6]])
 drag=rows["heldout-viscous-opposition"]["output_intervals"][0]["interval"];check("heldout_constitutive_output_retains_opposing_signed_force",drag[0][1]>0 and drag[1][1]<0 and drag[2][1]<0)
 score=rows["heldout-radial-score"]["output_intervals"][0]["interval"];check("heldout_observation_score_is_finite_positive_and_at_most_outward_one",score[0]>0 and score[1]<=1.000000000000001)
 check("compiler_sources_are_bit_identical_before_and_after_composition",not r["source_changes_made"] and r["compiler_source_hashes_before"]==r["compiler_source_hashes_after"]=={"dimension_validator_sha256":"44441092a3e9bb79d8e8893b75ef5cecf7cbad528f74c38aacb81b20ede8d019","interval_evaluator_sha256":"3a5e0b115aa0bc9c03a40dd474f65851ec0a27b242d4636b915847f1dc9514b0"})
 check("composition_and_complete_receipt_identities_are_canonical",all(x["composition_certificate_id"]==hashlib.sha256(canonical({k:v for k,v in x.items() if k!="composition_certificate_id"})).hexdigest() for x in rows.values()) and r["heldout_law_composition_receipt_id"]==hashlib.sha256(canonical({k:v for k,v in r.items() if k!="heldout_law_composition_receipt_id"})).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm657-g7-") as temporary:
  d=Path(temporary);out=d/"nested/result.json";cmd=[sys.executable,str(ROOT/"build_heldout_law_composition.py"),"--gate6-evidence",str(G6),"--gate1-evidence",str(G1),"--base-gate2-evidence",str(G2),"--gate3-policy",str(G3P),"--policy",str(POLICY),"--base-laws",str(BASE),"--heldout-laws",str(LAWS),"--bindings",str(BINDINGS),"--dimension-source",str(DS),"--interval-source",str(IS),"--output",str(out)];run=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(out.read_text()) if out.is_file() else {};laws=json.loads(LAWS.read_text());laws["laws"].reverse();laws["quantity_registry"].reverse();laws["parameter_registry"].reverse();[x["nodes"].reverse() for x in laws["laws"]];path=d/"reordered.json";path.write_bytes(canonical(laws));rr=build(laws=path,frozen=False)
  check("zero_code_cli_repetition_and_all_registry_storage_orders_are_deterministic",run.returncode==0 and cli.get("heldout_law_composition_receipt_id")==r["heldout_law_composition_receipt_id"]==build()["heldout_law_composition_receipt_id"]==rr["heldout_law_composition_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
  refused=[];base=json.loads(LAWS.read_text())
  mutations=(lambda x:x["laws"][3]["nodes"][3].__setitem__("operator","cross"),lambda x:x["laws"][3]["outputs"][0].__setitem__("dimension_vector",[0]*7),lambda x:x["laws"][0].__setitem__("law_id","velocity-from-position"))
  for i,mutation in enumerate(mutations):
   value=copy.deepcopy(base);mutation(value);path=d/f"laws-{i}.json";path.write_bytes(canonical(value))
   try:build(laws=path,frozen=False);refused.append(False)
   except (ValueError,KeyError,TypeError):refused.append(True)
  check("unknown_operator_dimension_and_development_identity_attacks_fail_closed",all(refused))
  b=json.loads(BINDINGS.read_text());b["parameter_intervals"]["variance"]=[-.1,.1];path=d/"singular.json";path.write_bytes(canonical(b))
  try:build(bindings=path,frozen=False);bad=False
  except (ValueError,KeyError,TypeError):bad=True
  check("heldout_singular_numeric_domain_fails_closed",bad)
  altered=d/"dimension.py";altered.write_bytes(DS.read_bytes()+b"\n# alteration\n")
  try:build(ds=altered,frozen=False);bad=False
  except (ValueError,KeyError,TypeError):bad=True
  g=json.loads(G6.read_text());g["evidence_identity"]="0"*64;path=d/"bad-g6.json";path.write_bytes(canonical(g))
  try:build(g6=path,frozen=False);bad2=False
  except (ValueError,KeyError,TypeError):bad2=True
  check("altered_compiler_source_and_stale_predecessor_fail_closed",bad and bad2)
 check("heldout_composition_claims_no_discovery_training_dispatch_or_physical_authority",r["all_families_dimension_certified"] and r["all_families_interval_evaluated"] and not r["open_world_law_discovery_claimed"] and not any(r[x] for x in ("proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round657.heldout-law-composition-evidence.v1","round":657,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_657_gate6_evidence_identity":r["round_657_gate6_evidence_identity"],"round_657_gate6_receipt_id":r["round_657_gate6_receipt_id"],"heldout_law_composition_receipt_id":r["heldout_law_composition_receipt_id"],"heldout_law_count":7,"heldout_expression_node_count":30,"heldout_unique_operator_count":8,"source_changes_made":False,"all_families_dimension_certified":True,"all_families_interval_evaluated":True,"repository_fixture_only":True,"open_world_law_discovery_claimed":False,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-657-heldout-law-composition-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
