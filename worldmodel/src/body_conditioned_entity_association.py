"""Evidence-bound entity association with explicit physical missingness semantics."""
from __future__ import annotations
import copy,hashlib,json,re
from typing import Any,Mapping
from .body_conditioned_observation_ingress import create_structured_observation_envelope,validate_structured_observation_envelope
from .contracts import ContractValidationError
SCHEMA="worldmodel.body-conditioned-entity-association.v1";HEX=re.compile(r"[0-9a-f]{64}");EVIDENCE={"exact-tag","provider-track","geometry-and-type","manual-declaration"};MISSING={"occluded","unknown","deleted"}
def fail(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def association_receipt(v:Mapping[str,Any])->str:return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def associate_entities(request:Mapping[str,Any])->dict[str,Any]:
 fail(not isinstance(request,Mapping) or set(request)!={"schema","prior","current","associations","missingness","capacity"} or request["schema"]!=SCHEMA,"association request differs");prior=validate_structured_observation_envelope(request["prior"]).payload;current=validate_structured_observation_envelope(request["current"]).payload
 pi=prior["identity"];ci=current["identity"]
 for k in ("robot_id","embodiment_id","environment_id","session_id","epoch","frame_id","capability_manifest_sha256"):fail(pi[k]!=ci[k],"association identity "+k+" differs")
 fail(ci["sequence"]<=pi["sequence"] or ci["timestamp_ns"]<=pi["timestamp_ns"],"association time does not advance")
 pents={e["entity_id"]:e for e in prior["observations"]["entities"]};cents={e["entity_id"]:e for e in current["observations"]["entities"]};associations=request["associations"];fail(not isinstance(associations,list),"associations differ");afields={"prior_entity_id","current_entity_id","evidence_type","evidence_receipt","type_match","distance_m","maximum_distance_m"};pused=set();cused=set();mapping={}
 for a in associations:
  fail(not isinstance(a,Mapping) or set(a)!=afields,"association evidence fields differ");fail(a["prior_entity_id"] not in pents or a["current_entity_id"] not in cents,"association entity absent");fail(a["prior_entity_id"] in pused or a["current_entity_id"] in cused,"association is ambiguous");fail(a["evidence_type"] not in EVIDENCE or not isinstance(a["evidence_receipt"],str) or HEX.fullmatch(a["evidence_receipt"]) is None,"association evidence differs");fail(a["type_match"] is not True or pents[a["prior_entity_id"]]["entity_type"]!=cents[a["current_entity_id"]]["entity_type"],"association type differs")
  for k in ("distance_m","maximum_distance_m"):fail(isinstance(a[k],bool) or not isinstance(a[k],(int,float)) or a[k]<0,"association distance differs")
  fail(a["distance_m"]>a["maximum_distance_m"],"association distance exceeds gate");pused.add(a["prior_entity_id"]);cused.add(a["current_entity_id"]);mapping[a["current_entity_id"]]=a["prior_entity_id"]
 missing=request["missingness"];fail(not isinstance(missing,list),"missingness differs");mfields={"prior_entity_id","state","reason","evidence_receipt"};declared={}
 for m in missing:
  fail(not isinstance(m,Mapping) or set(m)!=mfields or m["prior_entity_id"] not in pents or m["prior_entity_id"] in pused or m["prior_entity_id"] in declared,"missingness identity differs");fail(m["state"] not in MISSING or not isinstance(m["reason"],str) or not m["reason"] or not isinstance(m["evidence_receipt"],str) or HEX.fullmatch(m["evidence_receipt"]) is None,"missingness evidence differs");declared[m["prior_entity_id"]]=m
 fail((set(pents)-pused)!=set(declared),"every unmatched prior entity requires one missingness declaration")
 result={k:copy.deepcopy(v) for k,v in current.items() if k!="envelope_id"};obs=result["observations"]
 for e in obs["entities"]:e["entity_id"]=mapping.get(e["entity_id"],e["entity_id"])
 def mapped(x:str)->str:return mapping.get(x,x)
 for j in obs["joints"]:j["parent_entity_id"]=mapped(j["parent_entity_id"]);j["child_entity_id"]=mapped(j["child_entity_id"])
 for c in obs["contacts"]:c["entity_a"]=mapped(c["entity_a"]);c["entity_b"]=mapped(c["entity_b"])
 for g in obs["goals"]:g["entity_id"]=mapped(g["entity_id"])
 source_receipt=result["sources"][0]["receipt"]
 for pid,m in declared.items():
  old=copy.deepcopy(pents[pid]);old["lifecycle"]=m["state"];old["pose"]=old["twist"]=old["physical"]=None;old["uncertainty"]={"position_variance_m2":[0,0,0],"orientation_variance_rad2":[0,0,0],"linear_velocity_variance_m2_s2":[0,0,0],"angular_velocity_variance_rad2_s2":[0,0,0],"confidence":0.0,"kind":"missing"};old["source_receipts"]=[source_receipt];obs["entities"].append(old)
 capacity=request["capacity"];fail(not isinstance(capacity,Mapping) or set(capacity)!={"entities","joints","contacts","goals"} or any(not isinstance(v,int) or isinstance(v,bool) or v<=0 for v in capacity.values()),"association capacity differs")
 for k in capacity:fail(len(obs[k])>capacity[k],k+" capacity exceeded")
 fail(len({e["entity_id"] for e in obs["entities"]})!=len(obs["entities"]),"association creates duplicate stable identity")
 result["snapshot"]={"complete":True,"contains_estimates":any(e["lifecycle"]=="estimated" for e in obs["entities"]),"contains_occlusions":any(e["lifecycle"]=="occluded" for e in obs["entities"]),"raw_modalities_included":False}
 return create_structured_observation_envelope(result)
