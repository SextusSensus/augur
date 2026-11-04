"""Conservative uncertainty and bounded motion hypotheses through occlusion."""
from __future__ import annotations
import copy,hashlib,json,math
from typing import Any,Mapping
import numpy as np
from .body_conditioned_observation_ingress import create_structured_observation_envelope,validate_structured_observation_envelope
from .contracts import ContractValidationError
SCHEMA="worldmodel.body-conditioned-occlusion-state.v1"
def fail(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def propagate_occlusion_state(prior_raw:Mapping[str,Any],current_raw:Mapping[str,Any],policy:Mapping[str,Any])->dict[str,Any]:
 prior=validate_structured_observation_envelope(prior_raw).payload;current=validate_structured_observation_envelope(current_raw).payload
 for k in ("robot_id","embodiment_id","environment_id","session_id","epoch","frame_id","capability_manifest_sha256"):fail(prior["identity"][k]!=current["identity"][k],"occlusion identity differs")
 dt_ns=current["identity"]["timestamp_ns"]-prior["identity"]["timestamp_ns"];fail(dt_ns<=0,"occlusion time does not advance");fields={"maximum_horizon_ns","maximum_acceleration_m_s2","position_process_variance_m2_s","velocity_process_variance_m2_s3","confidence_decay_per_s"};fail(not isinstance(policy,Mapping) or set(policy)!=fields,"occlusion policy differs")
 for k,v in policy.items():fail(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0,"occlusion policy value differs")
 fail(dt_ns>policy["maximum_horizon_ns"] or policy["maximum_horizon_ns"]<=0,"occlusion horizon exceeded");dt=dt_ns/1e9;pmap={e["entity_id"]:e for e in prior["observations"]["entities"]};result={k:copy.deepcopy(v) for k,v in current.items() if k!="envelope_id"};hypotheses=[]
 for e in result["observations"]["entities"]:
  if e["lifecycle"]!="occluded":continue
  old=pmap.get(e["entity_id"]);fail(old is None or old["lifecycle"] not in {"observed","estimated"} or old["pose"] is None,"occluded entity lacks prior physical state");p=np.asarray(old["pose"]["position_m"],dtype=float);v=np.asarray(old["twist"]["linear_m_s"],dtype=float);a=float(policy["maximum_acceleration_m_s2"]);center=p+v*dt;radius=0.5*a*dt*dt;lower=(center-radius).tolist();upper=(center+radius).tolist();hypotheses.append({"entity_id":e["entity_id"],"horizon_ns":dt_ns,"models":[{"id":"static","position_m":p.tolist()},{"id":"constant-velocity","position_m":center.tolist()},{"id":"bounded-acceleration-set","lower_position_m":lower,"upper_position_m":upper}],"source_lifecycle":"occluded","presented_as_observation":False})
  e["lifecycle"]="estimated";e["pose"]=copy.deepcopy(old["pose"]);e["pose"]["position_m"]=center.tolist();e["twist"]=copy.deepcopy(old["twist"]);e["physical"]=copy.deepcopy(old["physical"]);u=copy.deepcopy(old["uncertainty"]);u["position_variance_m2"]=(np.asarray(u["position_variance_m2"])+policy["position_process_variance_m2_s"]*dt).tolist();u["linear_velocity_variance_m2_s2"]=(np.asarray(u["linear_velocity_variance_m2_s2"])+policy["velocity_process_variance_m2_s3"]*dt).tolist();u["confidence"]=float(u["confidence"]*math.exp(-policy["confidence_decay_per_s"]*dt));u["kind"]="estimated";e["uncertainty"]=u
 result["snapshot"]={"complete":True,"contains_estimates":any(e["lifecycle"]=="estimated" for e in result["observations"]["entities"]),"contains_occlusions":False,"raw_modalities_included":False};envelope=create_structured_observation_envelope(result)
 out={"schema":SCHEMA,"prior_envelope_id":prior["envelope_id"],"current_envelope_id":current["envelope_id"],"policy":dict(policy),"elapsed_ns":dt_ns,"hypotheses":hypotheses,"state_envelope":envelope,"status":{"estimates_present":bool(hypotheses),"observations_fabricated":False,"raw_modalities_processed":[],"model_inference_executed":False,"training_executed":False,"physical_execution_authorized":False}};out["state_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
def validate_occlusion_state(value:Mapping[str,Any],prior:Mapping[str,Any],current:Mapping[str,Any],policy:Mapping[str,Any])->dict[str,Any]:
 expected=propagate_occlusion_state(prior,current,policy);fail(value!=expected,"occlusion state replay differs");fail(any(h["presented_as_observation"] for h in value["hypotheses"]),"hypothesis presented as observation");return expected
