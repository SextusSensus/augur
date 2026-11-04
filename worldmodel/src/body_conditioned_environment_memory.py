"""Atomic, receipt-chained reconciliation of structured environment snapshots."""
from __future__ import annotations
import copy,hashlib,json,re
from typing import Any,Mapping
from .body_conditioned_observation_ingress import validate_structured_observation_envelope
from .contracts import ContractValidationError
SCHEMA="worldmodel.body-conditioned-environment-memory.v1";HEX=re.compile(r"[0-9a-f]{64}")
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(v:Any)->str:return hashlib.sha256(canonical(v)).hexdigest()
def fail(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def validate_environment_memory(state:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","identity","head_envelope_id","head_sequence","head_timestamp_ns","state_envelope","journal","status","state_id"};fail(not isinstance(state,Mapping) or set(state)!=fields or state["schema"]!=SCHEMA,"environment memory fields differ");without={k:state[k] for k in state if k!="state_id"};fail(not isinstance(state["state_id"],str) or HEX.fullmatch(state["state_id"]) is None or state["state_id"]!=digest(without),"environment memory identity differs");env=validate_structured_observation_envelope(state["state_envelope"]).payload;identity=state["identity"]
 for k in ("robot_id","embodiment_id","environment_id","session_id","epoch","frame_id","capability_manifest_sha256"):fail(identity.get(k)!=env["identity"][k],"memory identity differs")
 fail(state["head_envelope_id"]!=env["envelope_id"] or state["head_sequence"]!=env["identity"]["sequence"] or state["head_timestamp_ns"]!=env["identity"]["timestamp_ns"],"memory head differs");journal=state["journal"];fail(not isinstance(journal,list) or not journal,"memory journal empty")
 prev="0"*64;seen=set()
 for index,event in enumerate(journal):
  expected={"index","event","envelope_id","sequence","timestamp_ns","previous_event_id","event_id"};fail(not isinstance(event,Mapping) or set(event)!=expected or event["index"]!=index or event["event"] not in {"initialize","reconcile"} or event["previous_event_id"]!=prev,"memory journal event differs");scientific={k:event[k] for k in event if k!="event_id"};fail(event["event_id"]!=digest(scientific) or event["envelope_id"] in seen,"memory event identity differs");seen.add(event["envelope_id"]);prev=event["event_id"]
 fail(journal[-1]["envelope_id"]!=state["head_envelope_id"] or journal[-1]["sequence"]!=state["head_sequence"] or journal[-1]["timestamp_ns"]!=state["head_timestamp_ns"],"memory journal head differs")
 expected_status={"atomic":True,"complete_snapshot_required":True,"raw_modalities_processed":[],"model_inference_executed":False,"training_executed":False,"physical_execution_authorized":False};fail(state["status"]!=expected_status,"memory status differs");return dict(state)
def initialize_environment_memory(envelope_raw:Mapping[str,Any])->dict[str,Any]:
 env=validate_structured_observation_envelope(envelope_raw).payload;fail(env["snapshot"]["complete"] is not True,"initial snapshot is partial");identity={k:env["identity"][k] for k in ("robot_id","embodiment_id","environment_id","session_id","epoch","frame_id","capability_manifest_sha256")};event={"index":0,"event":"initialize","envelope_id":env["envelope_id"],"sequence":env["identity"]["sequence"],"timestamp_ns":env["identity"]["timestamp_ns"],"previous_event_id":"0"*64};event["event_id"]=digest(event);state={"schema":SCHEMA,"identity":identity,"head_envelope_id":env["envelope_id"],"head_sequence":env["identity"]["sequence"],"head_timestamp_ns":env["identity"]["timestamp_ns"],"state_envelope":copy.deepcopy(env),"journal":[event],"status":{"atomic":True,"complete_snapshot_required":True,"raw_modalities_processed":[],"model_inference_executed":False,"training_executed":False,"physical_execution_authorized":False}};state["state_id"]=digest(state);return validate_environment_memory(state)
def reconcile_environment_memory(state_raw:Mapping[str,Any],envelope_raw:Mapping[str,Any],expected_state_id:str)->dict[str,Any]:
 state=validate_environment_memory(state_raw);env=validate_structured_observation_envelope(envelope_raw).payload;fail(not isinstance(expected_state_id,str) or expected_state_id!=state["state_id"],"compare-and-swap memory head differs");identity=state["identity"]
 for k in identity:fail(env["identity"][k]!=identity[k],"reconciliation identity "+k+" differs")
 fail(env["snapshot"]["complete"] is not True,"partial snapshot refused");fail(env["envelope_id"] in {x["envelope_id"] for x in state["journal"]},"replayed envelope refused");fail(env["identity"]["sequence"]!=state["head_sequence"]+1 or env["identity"]["timestamp_ns"]<=state["head_timestamp_ns"],"reconciliation order differs")
 old={e["entity_id"]:e for e in state["state_envelope"]["observations"]["entities"]};new={e["entity_id"]:e for e in env["observations"]["entities"]}
 for eid in old.keys()&new.keys():fail(old[eid]["entity_type"]!=new[eid]["entity_type"],"stable entity type changed");fail(old[eid]["lifecycle"]=="deleted" and new[eid]["lifecycle"]!="deleted","deleted entity resurrected within epoch")
 out={k:copy.deepcopy(v) for k,v in state.items() if k!="state_id"};event={"index":len(out["journal"]),"event":"reconcile","envelope_id":env["envelope_id"],"sequence":env["identity"]["sequence"],"timestamp_ns":env["identity"]["timestamp_ns"],"previous_event_id":out["journal"][-1]["event_id"]};event["event_id"]=digest(event);out["journal"].append(event);out["head_envelope_id"]=env["envelope_id"];out["head_sequence"]=env["identity"]["sequence"];out["head_timestamp_ns"]=env["identity"]["timestamp_ns"];out["state_envelope"]=copy.deepcopy(env);out["state_id"]=digest(out);return validate_environment_memory(out)
