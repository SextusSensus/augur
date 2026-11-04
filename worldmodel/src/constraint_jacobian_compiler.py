from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.energy_derivative_compiler import _differentiate,_evaluate,_expressions,_identity,_load,_point,_constant,_binary
from src.physical_law_interval_evaluator import I,_parse_value
from src.variable_scene_reasoning_contract import canonical

GATE4_EVIDENCE="12541cfc59cd630ac8f31409b726add8ad322f37f9f8d87d6c63799e437dc05b"
GATE4_RECEIPT="8b7cf688b96ac9a75a2bd24299f4d4dca203e568da53fe0d5cd56f29df0db567"
POLICY_SHA256="de65eecb3ff7d204fc38c0836187584532d97b69b3f24d9586e332727269100a"
REQUEST_SHA256="926880b2d840dd95ee55f9bdf2b7858874c48b67af66398121b9d765b4b0546c"
LAW_SET_SHA256="5d3701e68fa85df90bcf81e244304c2a90c6cbdf004f9f9b8276f6c633ed8da7"
BINDINGS_SHA256="8cc993eea268ea62e8588e8e08321836aac320b0de5d0656d12b8eb7fbde9517"

class ConstraintJacobianError(ValueError):pass

def _verified(path:Path)->dict[str,Any]:
 v=_load(path);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round657.energy-derivative-evidence.v1" or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=GATE4_EVIDENCE or stored!=_identity(u) or v.get("energy_derivative_receipt_id")!=GATE4_RECEIPT or v.get("physical_execution_authorized") is not False:raise ConstraintJacobianError("Gate 4 evidence differs")
 return v

def _symbols(descriptors,bindings):
 intervals={}
 for registry,prefix in (("quantity_intervals","quantity_reference"),("parameter_intervals","parameter_reference")):
  for symbol,raw in bindings[registry].items():
   if symbol not in descriptors:raise ConstraintJacobianError("unknown binding")
   values=_parse_value(raw,len(descriptors[symbol]["component_order"]));names=descriptors[symbol]["component_order"] or [""]
   for name,value in zip(names,values):intervals[f"{prefix}:{symbol}:{name}"]=value
 return intervals

def compile_constraint_jacobians(gate4_path:Path,policy_path:Path,laws_path:Path,bindings_path:Path,request_path:Path,*,enforce_frozen_inputs:bool=True)->dict[str,Any]:
 gate4=_verified(gate4_path);hashes=tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in (policy_path,request_path,laws_path,bindings_path))
 if enforce_frozen_inputs and hashes!=(POLICY_SHA256,REQUEST_SHA256,LAW_SET_SHA256,BINDINGS_SHA256):raise ConstraintJacobianError("frozen Gate 5 input differs")
 policy,laws,bindings,request=map(_load,(policy_path,laws_path,bindings_path,request_path))
 if policy.get("round_657_gate4_evidence_identity")!=gate4["evidence_identity"] or policy.get("round_657_gate4_receipt_id")!=gate4["energy_derivative_receipt_id"]:raise ConstraintJacobianError("Gate 5 lineage differs")
 expected_request_fields={"schema","request_id","law_id","output_symbol","differentiate_with_respect_to","residual_dimension_vector","jacobian_dimension_vector","frame","component_order","constraints"}
 if set(request)!=expected_request_fields:raise ConstraintJacobianError("request fields differ")
 matches=[law for law in laws["laws"] if law["law_id"]==request["law_id"]]
 if len(matches)!=1 or matches[0]["law_family"]!="constraint":raise ConstraintJacobianError("constraint law selection differs")
 law=matches[0];outs=[x for x in law["outputs"] if x["symbol"]==request["output_symbol"]]
 if len(outs)!=1 or outs[0]["component_order"]:raise ConstraintJacobianError("constraint output is not scalar")
 descriptors={x["symbol"]:x for x in laws["quantity_registry"]+laws["parameter_registry"]};variable=request["differentiate_with_respect_to"]
 if variable not in law["inputs"] or variable not in descriptors or descriptors[variable]["frame"]!=request["frame"] or descriptors[variable]["component_order"]!=request["component_order"]:raise ConstraintJacobianError("constraint variable differs")
 residual_dimension=outs[0]["dimension_vector"];jacobian_dimension=[a-b for a,b in zip(residual_dimension,descriptors[variable]["dimension_vector"])]
 if residual_dimension!=request["residual_dimension_vector"] or jacobian_dimension!=request["jacobian_dimension_vector"]:raise ConstraintJacobianError("constraint derivative dimensions differ")
 components={s:x["component_order"] for s,x in descriptors.items()};base,origins=_expressions(law,components);variables=[f"quantity_reference:{variable}:{c}" for c in request["component_order"]]
 symbols=_symbols(descriptors,bindings);points={n:(v.lo+v.hi)/2 for n,v in symbols.items()};constraints=request["constraints"]
 if not isinstance(constraints,list) or len(constraints)!=3 or len({x.get("constraint_id") for x in constraints})!=len(constraints):raise ConstraintJacobianError("constraint registry differs")
 rows=[];step=1e-6
 for c in sorted(constraints,key=lambda x:x.get("constraint_id","")):
  if set(c)!={"constraint_id","relation","reference_value","tolerance","expected_disposition"} or c["relation"] not in ("less_equal","equal") or not all(isinstance(c[k],(int,float)) and not isinstance(c[k],bool) and math.isfinite(c[k]) for k in ("reference_value","tolerance")) or c["tolerance"]<0:raise ConstraintJacobianError("constraint declaration differs")
  residual=_binary("subtract",base,_constant(c["reference_value"]));jacobian=[_differentiate(residual,v) for v in variables];ri=_evaluate(residual,symbols)
  ji=[_evaluate(expr,symbols).as_list() for expr in jacobian]
  if c["relation"]=="less_equal": disposition="certified_admissible" if ri.hi<=0 else "certified_inadmissible" if ri.lo>0 else "unresolved"
  else:
   t=c["tolerance"];disposition="certified_admissible" if ri.lo>=-t and ri.hi<=t else "certified_inadmissible" if ri.hi < -t or ri.lo > t else "unresolved"
  fd=[]
  for name in variables:
   plus=dict(points);minus=dict(points);plus[name]+=step;minus[name]-=step;fd.append((_point(residual,plus)-_point(residual,minus))/(2*step))
  exact=[_point(expr,points) for expr in jacobian];error=max(abs(a-b) for a,b in zip(exact,fd))
  if error>policy["jacobian_policy"]["maximum_absolute_error"]:raise ConstraintJacobianError("constraint finite difference differs")
  row={"constraint_id":c["constraint_id"],"relation":c["relation"],"canonical_residual_expression":residual,"residual_interval":ri.as_list(),"tolerance":c["tolerance"],"jacobian_expressions":jacobian,"jacobian_intervals":ji,"jacobian_point":exact,"jacobian_finite_difference":fd,"maximum_jacobian_absolute_error":error,"disposition":disposition,"expected_disposition":c["expected_disposition"],"expected_disposition_matches":disposition==c["expected_disposition"],"conditional_on_declared_intervals":True}
  if not row["expected_disposition_matches"]:raise ConstraintJacobianError("constraint disposition differs")
  row["constraint_certificate_id"]=_identity(row);rows.append(row)
 semantic={**law,"nodes":sorted(law["nodes"],key=lambda x:x["node_id"])}
 result={"schema":"worldmodel.round657.constraint-jacobian-certificate.v1","status":"equality_inequality_admissible_sets_certified","round_657_gate4_evidence_identity":gate4["evidence_identity"],"round_657_gate4_receipt_id":gate4["energy_derivative_receipt_id"],"request_id":request["request_id"],"law_id":law["law_id"],"source_law_semantic_identity":_identity(semantic),"source_expression_node_ids":origins,"residual_dimension_vector":residual_dimension,"jacobian_dimension_vector":jacobian_dimension,"frame":request["frame"],"component_order":request["component_order"],"constraint_certificates":rows,"disposition_counts":{name:sum(x["disposition"]==name for x in rows) for name in policy["required_dispositions"]},"same_expression_dag_lineage_verified":True,"constraint_residuals_compiled":True,"symbolic_jacobians_compiled":True,"admissible_set_semantics_executed":True,"certified_constraint_operator_emitted":True,"repository_fixture_only":True,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["constraint_jacobian_receipt_id"]=_identity(result);return result

__all__=["ConstraintJacobianError","compile_constraint_jacobians"]
