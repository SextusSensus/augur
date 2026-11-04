"""Canonical transition records for body-conditioned graph learning data."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from typing import Any, Mapping

import numpy as np

from .body_conditioned_physics_core import CanonicalSceneTensors, CoreCapacity, tensorize_scene
from .contracts import ContractValidationError

RECORD_SCHEMA="worldmodel.body-conditioned-transition-record.v1"
ROLES={"train","validation","calibration","test"}
HEX64=re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class CanonicalTransitionRecord:
    role:str
    identity:Mapping[str,Any]
    pre:CanonicalSceneTensors
    post:CanonicalSceneTensors
    analytic_provider:Mapping[str,str]
    analytic_next_body:np.ndarray
    event_targets:Mapping[str,np.ndarray]
    canonical_sha256:str


def _reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)


def _canonical_bytes(value:Any)->bytes:
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")


def transition_record_sha256(payload_without_receipt:Mapping[str,Any])->str:
    return hashlib.sha256(_canonical_bytes(payload_without_receipt)).hexdigest()


def create_transition_record(payload_without_receipt:Mapping[str,Any],capacity:CoreCapacity=CoreCapacity())->dict[str,Any]:
    _validate_payload_fields(payload_without_receipt,with_receipt=False)
    candidate={**dict(payload_without_receipt),"receipt":transition_record_sha256(payload_without_receipt)}
    validate_transition_record(candidate,capacity)
    return candidate


def _validate_payload_fields(payload:Mapping[str,Any],with_receipt:bool)->None:
    expected={"schema","role","identity","pre_scene","analytic_provider","analytic_next_body","post_scene","event_targets"}
    if with_receipt:expected.add("receipt")
    _reject(not isinstance(payload,Mapping) or set(payload)!=expected,"transition record fields differ")


def _record_identity(value:Any)->dict[str,Any]:
    fields={"causal_group_id","episode_id","transition_index","protocol_identity","embodiment_id","capability_manifest_sha256","session_id","epoch","frame_id","units"}
    _reject(not isinstance(value,Mapping) or set(value)!=fields,"transition identity fields differ")
    result=dict(value)
    for key in ("causal_group_id","episode_id","protocol_identity","embodiment_id","session_id","frame_id"):_reject(not isinstance(result[key],str) or not result[key],f"transition identity {key} is invalid")
    _reject(not isinstance(result["capability_manifest_sha256"],str) or HEX64.fullmatch(result["capability_manifest_sha256"]) is None,"transition capability identity is invalid")
    for key in ("transition_index","epoch"):_reject(not isinstance(result[key],int) or isinstance(result[key],bool) or result[key]<0,f"transition identity {key} is invalid")
    return result


def _events(raw:Any,pre:CanonicalSceneTensors,post:CanonicalSceneTensors)->dict[str,np.ndarray]:
    fields={"contact_mode","body_contact","constraint_violation","feasibility"};_reject(not isinstance(raw,Mapping) or set(raw)!=fields,"event target fields differ")
    contact=np.asarray(raw["contact_mode"]);body=np.asarray(raw["body_contact"]);constraint=np.asarray(raw["constraint_violation"]);feasibility=np.asarray(raw["feasibility"])
    _reject(contact.shape!=(32,) or body.shape!=(16,) or constraint.shape!=(16,4) or feasibility.shape!=(1,),"event target shape differs")
    _reject(not np.issubdtype(contact.dtype,np.integer) or not np.issubdtype(body.dtype,np.integer) or not np.issubdtype(constraint.dtype,np.integer) or not np.issubdtype(feasibility.dtype,np.integer),"event target dtype differs")
    contact_mask=pre.contact_mask|post.contact_mask;body_mask=pre.body_mask|post.body_mask
    _reject(bool(np.any(~np.isin(contact[contact_mask],[0,1,2]))) or bool(np.any(contact[~contact_mask]!=-1)),"contact mode targets differ")
    _reject(bool(np.any(~np.isin(body[body_mask],[0,1]))) or bool(np.any(body[~body_mask]!=-1)),"body contact targets differ")
    _reject(bool(np.any(~np.isin(constraint[body_mask],[0,1]))) or bool(np.any(constraint[~body_mask]!=-1)),"constraint targets differ")
    _reject(feasibility[0] not in (0,1),"feasibility target differs")
    return {"contact_mode":contact.astype(np.int64),"body_contact":body.astype(np.int64),"constraint_violation":constraint.astype(np.int64),"feasibility":feasibility.astype(np.int64)}


def validate_transition_record(payload:Mapping[str,Any],capacity:CoreCapacity=CoreCapacity())->CanonicalTransitionRecord:
    _validate_payload_fields(payload,with_receipt=True);_reject(payload["schema"]!=RECORD_SCHEMA,"transition record schema differs");_reject(payload["role"] not in ROLES,"transition role differs")
    identity=_record_identity(payload["identity"]);pre=tensorize_scene(payload["pre_scene"],capacity);post=tensorize_scene(payload["post_scene"],capacity)
    for field in ("protocol_identity","embodiment_id","capability_manifest_sha256","session_id","epoch","frame_id","units"):
        _reject(pre.identity[field]!=identity[field] or post.identity[field]!=identity[field],f"transition {field} binding differs")
    _reject(pre.identity["state_receipt"]==post.identity["state_receipt"],"pre/post state receipt replayed")
    _reject(post.identity["timestamp_ns"]<=pre.identity["timestamp_ns"],"post timestamp is not later")
    pre_bodies=payload["pre_scene"]["bodies"];post_bodies=payload["post_scene"]["bodies"]
    _reject([(x["id"],x["type"]) for x in pre_bodies]!=[(x["id"],x["type"]) for x in post_bodies],"pre/post body identity or order differs")
    provider=payload["analytic_provider"]
    _reject(not isinstance(provider,Mapping) or set(provider)!={"id","version","sha256"} or any(not isinstance(provider[x],str) or not provider[x] for x in ("id","version")) or not isinstance(provider.get("sha256"),str) or HEX64.fullmatch(provider["sha256"]) is None,"analytic provider identity differs")
    analytic=np.asarray(payload["analytic_next_body"],dtype=np.float64)
    _reject(analytic.shape!=(capacity.bodies,13) or not bool(np.isfinite(analytic).all()),"analytic proposal differs")
    mask=pre.body_mask;_reject(bool(np.any(analytic[~mask]!=0.0)),"masked analytic proposal is nonzero")
    norms=np.linalg.norm(analytic[mask,3:7],axis=1);_reject(norms.size==0 or bool(np.any(np.abs(norms-1.0)>1e-4)),"analytic proposal quaternion differs")
    events=_events(payload["event_targets"],pre,post);receipt=payload["receipt"]
    _reject(not isinstance(receipt,str) or HEX64.fullmatch(receipt) is None,"transition receipt is invalid")
    without={k:payload[k] for k in payload if k!="receipt"};expected=transition_record_sha256(without);_reject(receipt!=expected,"transition receipt differs")
    return CanonicalTransitionRecord(role=payload["role"],identity=identity,pre=pre,post=post,analytic_provider=dict(provider),analytic_next_body=analytic.astype(np.float32),event_targets=events,canonical_sha256=expected)


__all__=["CanonicalTransitionRecord","RECORD_SCHEMA","create_transition_record","transition_record_sha256","validate_transition_record"]
