from __future__ import annotations
import hashlib
from pathlib import Path
from typing import Any
from src.dimension_dag_validator import compile_dimension_dag_validation
from src.energy_derivative_compiler import _identity,_load
from src.physical_law_interval_evaluator import compile_interval_evaluation

G6_EVIDENCE="4517c378b24edfa42b7257eb2648b9e99edb56254708e5a44617e1e11b3685ee";G6_RECEIPT="95c4ab4e000e20a029a5952bff4ea32d717e4c6db3052c9c79c3e8caaf23e58c";POLICY_SHA256="d861a05c0e6a9048b3ea757444658586e58874479b29d739fc71da7f49e31243";LAWS_SHA256="ed9078b5f012a68e892b3b49cd2ebbbeeedd21d6291a2e9aab0b96ad47562111";BINDINGS_SHA256="6621adab3475451497b19948ae84252d1b35fef1fe8606a2c3ea97632459c839"
class HeldoutLawCompositionError(ValueError):pass
def _verified(path):
 v=_load(path);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round657.multifamily-hybrid-evidence.v1" or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=G6_EVIDENCE or stored!=_identity(u) or v.get("multifamily_hybrid_receipt_id")!=G6_RECEIPT or v.get("physical_execution_authorized") is not False:raise HeldoutLawCompositionError("Gate 6 evidence differs")
 return v
def _semantic_laws(value):
 return {**value,"quantity_registry":sorted(value["quantity_registry"],key=lambda x:x["symbol"]),"parameter_registry":sorted(value["parameter_registry"],key=lambda x:x["symbol"]),"laws":sorted(({**law,"nodes":sorted(law["nodes"],key=lambda x:x["node_id"]),"outputs":sorted(law["outputs"],key=lambda x:x["symbol"])} for law in value["laws"]),key=lambda x:x["law_id"])}
def compile_heldout_law_composition(g6_path:Path,gate1_path:Path,base_gate2_path:Path,gate3_policy_path:Path,policy_path:Path,base_laws_path:Path,heldout_laws_path:Path,bindings_path:Path,dimension_source_path:Path,interval_source_path:Path,*,enforce_frozen_inputs=True)->dict[str,Any]:
 g6=_verified(g6_path);policy=_load(policy_path);heldout=_load(heldout_laws_path);base=_load(base_laws_path)
 if enforce_frozen_inputs and tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in (policy_path,heldout_laws_path,bindings_path))!=(POLICY_SHA256,LAWS_SHA256,BINDINGS_SHA256):raise HeldoutLawCompositionError("frozen Gate 7 input differs")
 if policy.get("round_657_gate6_evidence_identity")!=g6["evidence_identity"] or policy.get("round_657_gate6_receipt_id")!=g6["multifamily_hybrid_receipt_id"]:raise HeldoutLawCompositionError("Gate 7 lineage differs")
 before={"dimension_validator_sha256":hashlib.sha256(dimension_source_path.read_bytes()).hexdigest(),"interval_evaluator_sha256":hashlib.sha256(interval_source_path.read_bytes()).hexdigest()}
 if before!={k:v for k,v in policy["source_immutability"].items() if k.endswith("sha256")}:raise HeldoutLawCompositionError("compiler source differs")
 development_ids={x["law_id"] for x in base["laws"]};heldout_ids={x["law_id"] for x in heldout["laws"]}
 if development_ids & heldout_ids or len(heldout_ids)!=7:raise HeldoutLawCompositionError("heldout law identities differ")
 dimensions=compile_dimension_dag_validation(gate1_path,policy_path,heldout_laws_path,enforce_frozen_inputs=False)
 intervals=compile_interval_evaluation(base_gate2_path,gate3_policy_path,heldout_laws_path,bindings_path,enforce_frozen_inputs=False)
 dcert={x["law_id"]:x for x in dimensions["law_certificates"]};icert={x["law_id"]:x for x in intervals["law_certificates"]}
 if set(dcert)!=heldout_ids or set(icert)!=heldout_ids:raise HeldoutLawCompositionError("heldout compilation coverage differs")
 for law_id in heldout_ids:
  douts={x["symbol"]:x for x in dcert[law_id]["outputs"]};iouts={x["symbol"]:x for x in icert[law_id]["outputs"]}
  if set(douts)!=set(iouts) or not all(x["domain_certified"] for x in iouts.values()):raise HeldoutLawCompositionError("dimension interval output binding differs")
 if "dot" not in {node.get("operator") for law in heldout["laws"] for node in law["nodes"]}:raise HeldoutLawCompositionError("heldout dot law missing")
 after={"dimension_validator_sha256":hashlib.sha256(dimension_source_path.read_bytes()).hexdigest(),"interval_evaluator_sha256":hashlib.sha256(interval_source_path.read_bytes()).hexdigest()}
 if after!=before:raise HeldoutLawCompositionError("compiler source changed during composition")
 rows=[]
 for law_id in sorted(heldout_ids):
  row={"law_id":law_id,"law_family":next(x["law_family"] for x in heldout["laws"] if x["law_id"]==law_id),"dimension_law_certificate_id":dcert[law_id]["law_certificate_id"],"interval_law_certificate_id":icert[law_id]["law_interval_certificate_id"],"node_count":len(dcert[law_id]["node_certificates"]),"output_count":len(dcert[law_id]["outputs"]),"output_intervals":[{"symbol":x["symbol"],"interval":x["interval"]} for x in icert[law_id]["outputs"]],"all_domains_certified":icert[law_id]["all_domains_certified"]};row["composition_certificate_id"]=_identity(row);rows.append(row)
 result={"schema":"worldmodel.round657.heldout-law-composition-certificate.v1","status":"heldout_seven_family_composition_without_source_changes","round_657_gate6_evidence_identity":g6["evidence_identity"],"round_657_gate6_receipt_id":g6["multifamily_hybrid_receipt_id"],"heldout_law_set_semantic_identity":_identity(_semantic_laws(heldout)),"development_law_ids":sorted(development_ids),"heldout_law_ids":sorted(heldout_ids),"dimension_dag_validation_receipt_id":dimensions["dimension_dag_validation_receipt_id"],"interval_evaluation_receipt_id":intervals["interval_evaluation_receipt_id"],"dimension_counts":dimensions["counts"],"interval_counts":intervals["counts"],"composition_certificates":rows,"compiler_source_hashes_before":before,"compiler_source_hashes_after":after,"law_ids_disjoint":True,"new_dot_product_constraint_compiled":True,"all_families_dimension_certified":True,"all_families_interval_evaluated":True,"source_changes_made":False,"repository_fixture_only":True,"open_world_law_discovery_claimed":False,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["heldout_law_composition_receipt_id"]=_identity(result);return result
__all__=["HeldoutLawCompositionError","compile_heldout_law_composition"]
