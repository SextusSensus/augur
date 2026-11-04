from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.energy_derivative_compiler import _identity,_load
from src.physical_law_interval_evaluator import I,_parse_value
from src.variable_scene_reasoning_contract import canonical

G5_EVIDENCE="c3c2de7128184e339fe088092bd8cd423ff0030509dbc52776ea75583b045a6c";G5_RECEIPT="4503fd99df20532446bf333b79861f808eea9454118326adde2b8cf30a66a374";G3_RECEIPT="b1dc5b333c09b6018e5751f17e1d806448a43f7f69579a003a86bb61c11d3997";POLICY_SHA256="9b970288d48fd70a3121faecd2caead413e48123d4ee0fb65d89b87ea8dbf6d8";REQUEST_SHA256="c908e548fe7be0b571941577de7da3853779fcaa14e142f04a55fe253933e4ca";LAW_SHA256="5d3701e68fa85df90bcf81e244304c2a90c6cbdf004f9f9b8276f6c633ed8da7";BINDINGS_SHA256="8cc993eea268ea62e8588e8e08321836aac320b0de5d0656d12b8eb7fbde9517";G3_RESULT_SHA256="b0784729b89e5e0dafa77f84e930e4781c8361edc8ee5ee3986ab2de3f067cf0"
class MultifamilyHybridError(ValueError):pass
def _verify_evidence(path):
 v=_load(path);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round657.constraint-jacobian-evidence.v1" or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=G5_EVIDENCE or stored!=_identity(u) or v.get("constraint_jacobian_receipt_id")!=G5_RECEIPT or v.get("physical_execution_authorized") is not False:raise MultifamilyHybridError("Gate 5 evidence differs")
 return v
def _verify_interval_result(path):
 v=_load(path);u=dict(v);stored=u.pop("interval_evaluation_receipt_id",None)
 if v.get("schema")!="worldmodel.round657.interval-evaluation.v1" or stored!=G3_RECEIPT or stored!=_identity(u) or v.get("physical_execution_authorized") is not False:raise MultifamilyHybridError("Gate 3 interval result differs")
 return v
def _output(result,law_id,symbol):
 laws=[x for x in result["law_certificates"] if x["law_id"]==law_id]
 if len(laws)!=1:raise MultifamilyHybridError("interval law differs")
 rows=[x for x in laws[0]["outputs"] if x["symbol"]==symbol]
 if len(rows)!=1:raise MultifamilyHybridError("interval output differs")
 return rows[0]["interval"],laws[0]["law_interval_certificate_id"]
def compile_multifamily_hybrid(g5_path:Path,interval_result_path:Path,policy_path:Path,laws_path:Path,bindings_path:Path,request_path:Path,*,enforce_frozen_inputs=True)->dict[str,Any]:
 g5=_verify_evidence(g5_path);interval_result=_verify_interval_result(interval_result_path);hashes=tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in (policy_path,request_path,laws_path,bindings_path,interval_result_path))
 if enforce_frozen_inputs and hashes!=(POLICY_SHA256,REQUEST_SHA256,LAW_SHA256,BINDINGS_SHA256,G3_RESULT_SHA256):raise MultifamilyHybridError("frozen Gate 6 input differs")
 policy,laws,bindings,request=map(_load,(policy_path,laws_path,bindings_path,request_path))
 if policy.get("round_657_gate5_evidence_identity")!=g5["evidence_identity"] or policy.get("round_657_gate5_receipt_id")!=g5["constraint_jacobian_receipt_id"]:raise MultifamilyHybridError("Gate 6 lineage differs")
 by_id={x["law_id"]:x for x in laws["laws"]};descriptors={x["symbol"]:x for x in laws["quantity_registry"]+laws["parameter_registry"]};certs=[]
 c=request["constitutive"];velocity_symbol=c["velocity_symbol"];law=by_id.get(c["law_id"])
 if not law or law["law_family"]!="constitutive" or c["velocity_symbol"] not in law["inputs"] or c["coefficient_symbol"] not in law["parameters"]:raise MultifamilyHybridError("constitutive law differs")
 nodes={x["node_id"]:x for x in law["nodes"]};out=next((x for x in law["outputs"] if x["symbol"]==c["output_symbol"]),None)
 if not out or nodes[out["node_id"]].get("operator")!="negate":raise MultifamilyHybridError("constitutive sign violation")
 raw=nodes[nodes[out["node_id"]]["inputs"][0]]
 if raw.get("operator")!="multiply":raise MultifamilyHybridError("constitutive structure differs")
 velocity=_parse_value(bindings["quantity_intervals"][c["velocity_symbol"]],len(descriptors[c["velocity_symbol"]]["component_order"]));coefficient=_parse_value(bindings["parameter_intervals"][c["coefficient_symbol"]],0)[0];norm=I(0,0)
 for item in velocity:norm=norm.add(item.square())
 power=coefficient.mul(norm).neg()
 if power.hi>0:raise MultifamilyHybridError("positive dissipation possible")
 force_interval,source_id=_output(interval_result,c["law_id"],c["output_symbol"]);row={"operator_family":"constitutive","law_id":law["law_id"],"output_interval":force_interval,"dissipation_power_interval":power.as_list(),"damping_opposes_velocity":True,"passivity_certified":True,"source_interval_certificate_id":source_id};row["operator_certificate_id"]=_identity(row);certs.append(row)
 c=request["contact"];law=by_id.get(c["law_id"])
 if not law or law["law_family"]!="contact" or c["guard_relation"]!="less_equal_zero":raise MultifamilyHybridError("contact law differs")
 gap,source_id=_output(interval_result,c["law_id"],c["output_symbol"]);gi=I(*gap);guard="contact" if gi.hi<=0 else "separated" if gi.lo>0 else "unresolved";modes=["contact","separated"] if guard=="unresolved" else [guard]
 row={"operator_family":"contact","law_id":law["law_id"],"gap_interval":gap,"guard_disposition":guard,"retained_modes":modes,"source_interval_certificate_id":source_id};row["operator_certificate_id"]=_identity(row);certs.append(row)
 c=request["actuation"];law=by_id.get(c["law_id"])
 if not law or law["law_family"]!="actuation":raise MultifamilyHybridError("actuation law differs")
 bounded,source_id=_output(interval_result,c["law_id"],c["output_symbol"]);limit=_parse_value(bindings["parameter_intervals"][c["limit_symbol"]],len(descriptors[c["limit_symbol"]]["component_order"]));values=[I(*x) for x in bounded]
 if len(values)!=len(limit) or any(v.lo < math.nextafter(-l.hi,-math.inf) or v.hi > math.nextafter(l.hi,math.inf) for v,l in zip(values,limit)):raise MultifamilyHybridError("actuation limit violation")
 row={"operator_family":"actuation","law_id":law["law_id"],"bounded_output_intervals":bounded,"limit_intervals":[x.as_list() for x in limit],"frame":descriptors[c["command_symbol"]]["frame"],"component_order":descriptors[c["command_symbol"]]["component_order"],"componentwise_limits_certified":True,"source_interval_certificate_id":source_id};row["operator_certificate_id"]=_identity(row);certs.append(row)
 h=request["hybrid_reset"]
 if set(h)!={"reset_id","pre_state_symbol","post_state_symbol","state_dimension_vector","frame","pre_state_interval","restitution_interval","formula","expected_post_state_interval"} or h["state_dimension_vector"]!=descriptors[velocity_symbol]["dimension_vector"] or h["formula"]!="post=-restitution*pre":raise MultifamilyHybridError("hybrid reset declaration differs")
 pre=I(*h["pre_state_interval"]);e=I(*h["restitution_interval"])
 if pre.hi>=0:raise MultifamilyHybridError("impact input is not guaranteed closing")
 if e.lo<0 or e.hi>1:raise MultifamilyHybridError("invalid restitution")
 post=e.mul(pre).neg();expected=I(*h["expected_post_state_interval"])
 if post.lo<0 or not (post.lo<=expected.lo<=post.hi and post.lo<=expected.hi<=post.hi):raise MultifamilyHybridError("hybrid reset result differs")
 branches=sorted(["impact_reset","no_event"] if guard=="unresolved" else ["impact_reset"] if guard=="contact" else ["no_event"])
 if request.get("expected_guard_disposition")!=guard or sorted(request.get("expected_retained_branches",[]))!=branches:raise MultifamilyHybridError("dropped hybrid branch")
 branch_rows=[{"branch_id":"impact_reset","guard":"contact","state_interval":post.as_list()},{"branch_id":"no_event","guard":"separated","state_interval":pre.as_list()}] if guard=="unresolved" else [{"branch_id":branches[0],"guard":guard,"state_interval":post.as_list() if guard=="contact" else pre.as_list()}]
 row={"operator_family":"hybrid_guard_reset","reset_id":h["reset_id"],"guard_disposition":guard,"state_dimension_vector":h["state_dimension_vector"],"frame":h["frame"],"pre_state_interval":pre.as_list(),"restitution_interval":e.as_list(),"post_state_interval":post.as_list(),"retained_branches":branch_rows,"all_admissible_modes_retained":True};row["operator_certificate_id"]=_identity(row);certs.append(row)
 result={"schema":"worldmodel.round657.multifamily-hybrid-certificate.v1","status":"constitutive_contact_actuation_hybrid_operators_certified","round_657_gate5_evidence_identity":g5["evidence_identity"],"round_657_gate5_receipt_id":g5["constraint_jacobian_receipt_id"],"round_657_gate3_interval_receipt_id":interval_result["interval_evaluation_receipt_id"],"request_id":request["request_id"],"operator_certificates":certs,"operator_family_count":len(certs),"constitutive_compiled":True,"contact_compiled":True,"actuation_compiled":True,"hybrid_guard_reset_compiled":True,"unresolved_modes_retained":guard=="unresolved","certified_multifamily_operators_emitted":True,"repository_fixture_only":True,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["multifamily_hybrid_receipt_id"]=_identity(result);return result
__all__=["MultifamilyHybridError","compile_multifamily_hybrid"]
