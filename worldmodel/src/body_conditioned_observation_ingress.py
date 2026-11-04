"""Canonical structured observation envelope for environment-reasoning ingress."""
from __future__ import annotations
import hashlib, json, math, re
from dataclasses import dataclass
from typing import Any, Mapping
from .contracts import ContractValidationError

SCHEMA="worldmodel.body-conditioned-structured-observation.v1"
HEX=re.compile(r"[0-9a-f]{64}")
PROVIDERS={"robot-structured-sensors","external-perception-stack","simulator-state-provider","virtual-experience-state-provider"}
LIFECYCLES={"observed","estimated","occluded","unknown","deleted"}
ENTITY_TYPES={"robot-link","robot-base","object","surface","person","agent","environment-anchor"}
JOINT_TYPES={"fixed","revolute","prismatic","continuous","spherical"}
CONTACT_MODES={"separated","sticking","sliding","impacting","unknown"}
UNITS={"length":"m","angle":"rad","time":"ns","linear_velocity":"m/s","angular_velocity":"rad/s","mass":"kg","inertia":"kg*m^2","force":"N","torque":"N*m","covariance":"squared-canonical-unit"}

@dataclass(frozen=True)
class StructuredObservationEnvelope:
    payload:Mapping[str,Any]
    envelope_id:str

def _fail(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def _canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def _finite(v:Any,n:int,name:str)->list[float]:
    _fail(not isinstance(v,list) or len(v)!=n,name+" shape differs");out=[]
    for x in v:_fail(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x),name+" is nonfinite");out.append(float(x))
    return out
def _text(v:Any,name:str)->str:_fail(not isinstance(v,str) or not v,name+" is empty");return v
def _hex(v:Any,name:str)->str:_fail(not isinstance(v,str) or HEX.fullmatch(v) is None,name+" is not sha256");return v
def _nonnegative(v:Any,name:str)->float:_fail(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0,name+" is invalid");return float(v)
def _prob(v:Any,name:str)->float:x=_nonnegative(v,name);_fail(x>1,name+" exceeds one");return x
def _unique(rows:list[Mapping[str,Any]],key:str,name:str)->None:_fail(len({x[key] for x in rows})!=len(rows),name+" identities repeat")

def observation_envelope_sha256(payload_without_id:Mapping[str,Any])->str:return hashlib.sha256(_canonical(payload_without_id)).hexdigest()
def create_structured_observation_envelope(payload_without_id:Mapping[str,Any])->dict[str,Any]:
    expected={"schema","identity","units","sources","observations","snapshot","authority"};_fail(not isinstance(payload_without_id,Mapping) or set(payload_without_id)!=expected,"observation envelope fields differ")
    candidate={**dict(payload_without_id),"envelope_id":observation_envelope_sha256(payload_without_id)};validate_structured_observation_envelope(candidate);return candidate

def _uncertainty(v:Any,name:str)->None:
    expected={"position_variance_m2","orientation_variance_rad2","linear_velocity_variance_m2_s2","angular_velocity_variance_rad2_s2","confidence","kind"};_fail(not isinstance(v,Mapping) or set(v)!=expected,name+" uncertainty fields differ")
    for key in expected-{"confidence","kind"}:_fail(any(x<0 for x in _finite(v[key],3,name+"."+key)),name+" variance is negative")
    _prob(v["confidence"],name+".confidence");_fail(v["kind"] not in {"measured","estimated","missing","conflicting"},name+" uncertainty kind differs")

def validate_structured_observation_envelope(payload:Mapping[str,Any])->StructuredObservationEnvelope:
    expected={"schema","identity","units","sources","observations","snapshot","authority","envelope_id"};_fail(not isinstance(payload,Mapping) or set(payload)!=expected,"observation envelope fields differ");_fail(payload["schema"]!=SCHEMA,"observation schema differs");_fail(payload["units"]!=UNITS,"canonical units differ")
    identity=payload["identity"];identity_fields={"provider_id","provider_class","robot_id","embodiment_id","environment_id","session_id","epoch","frame_id","sequence","timestamp_ns","capability_manifest_sha256"};_fail(not isinstance(identity,Mapping) or set(identity)!=identity_fields,"observation identity fields differ")
    for k in ("provider_id","robot_id","embodiment_id","environment_id","session_id","frame_id"):_text(identity[k],"identity."+k)
    _fail(identity["provider_class"] not in PROVIDERS,"provider class differs");_hex(identity["capability_manifest_sha256"],"capability manifest")
    for k in ("epoch","sequence","timestamp_ns"):_fail(not isinstance(identity[k],int) or isinstance(identity[k],bool) or identity[k]<0,"identity."+k+" is invalid")
    sources=payload["sources"];_fail(not isinstance(sources,list) or not sources,"sources are empty");source_fields={"source_id","provider_class","frame_id","sequence","timestamp_ns","receipt"}
    for s in sources:
        _fail(not isinstance(s,Mapping) or set(s)!=source_fields,"source fields differ");_text(s["source_id"],"source_id");_text(s["frame_id"],"source frame");_fail(s["provider_class"] not in PROVIDERS,"source provider differs");_hex(s["receipt"],"source receipt")
        for k in ("sequence","timestamp_ns"):_fail(not isinstance(s[k],int) or isinstance(s[k],bool) or s[k]<0,"source counter differs")
        _fail(s["timestamp_ns"]>identity["timestamp_ns"],"source is from the future")
    _unique(sources,"source_id","source");source_receipts={s["receipt"] for s in sources}
    observations=payload["observations"];_fail(not isinstance(observations,Mapping) or set(observations)!={"entities","joints","contacts","goals"},"observation channels differ")
    entities=observations["entities"];_fail(not isinstance(entities,list) or not entities,"entities are empty");entity_fields={"entity_id","entity_type","lifecycle","pose","twist","physical","uncertainty","source_receipts"}
    for e in entities:
        _fail(not isinstance(e,Mapping) or set(e)!=entity_fields,"entity fields differ");_text(e["entity_id"],"entity_id");_fail(e["entity_type"] not in ENTITY_TYPES or e["lifecycle"] not in LIFECYCLES,"entity type or lifecycle differs")
        present=e["lifecycle"] in {"observed","estimated"};_fail(present!=(e["pose"] is not None and e["twist"] is not None and e["physical"] is not None),"entity presence semantics differ")
        if present:
            _fail(set(e["pose"])!={"position_m","orientation_xyzw"} or set(e["twist"])!={"linear_m_s","angular_rad_s"} or set(e["physical"])!={"mass_kg","inertia_diagonal_kg_m2"},"entity state fields differ");_finite(e["pose"]["position_m"],3,"position");q=_finite(e["pose"]["orientation_xyzw"],4,"orientation");_fail(abs(math.sqrt(sum(x*x for x in q))-1)>1e-6,"orientation is not unit quaternion");_finite(e["twist"]["linear_m_s"],3,"linear velocity");_finite(e["twist"]["angular_rad_s"],3,"angular velocity");_fail(_nonnegative(e["physical"]["mass_kg"],"mass")<=0,"mass is not positive");_fail(any(x<=0 for x in _finite(e["physical"]["inertia_diagonal_kg_m2"],3,"inertia")),"inertia is not positive")
        _uncertainty(e["uncertainty"],"entity");_fail(not isinstance(e["source_receipts"],list) or not e["source_receipts"] or not set(e["source_receipts"])<=source_receipts,"entity source lineage differs")
    _unique(entities,"entity_id","entity");entity_ids={e["entity_id"] for e in entities}
    joints=observations["joints"];_fail(not isinstance(joints,list),"joints differ");joint_fields={"joint_id","joint_type","parent_entity_id","child_entity_id","position","velocity","effort","axis","confidence","source_receipts"}
    for j in joints:
        _fail(not isinstance(j,Mapping) or set(j)!=joint_fields or j["joint_type"] not in JOINT_TYPES,"joint fields differ");_text(j["joint_id"],"joint_id");_fail(j["parent_entity_id"] not in entity_ids or j["child_entity_id"] not in entity_ids or j["parent_entity_id"]==j["child_entity_id"],"joint entity reference differs");_finite([j[k] for k in ("position","velocity","effort")],3,"joint state");axis=_finite(j["axis"],3,"joint axis");_fail(j["joint_type"]!="fixed" and abs(math.sqrt(sum(x*x for x in axis))-1)>1e-6,"joint axis is not unit");_prob(j["confidence"],"joint confidence");_fail(not set(j["source_receipts"])<=source_receipts or not j["source_receipts"],"joint lineage differs")
    _unique(joints,"joint_id","joint")
    contacts=observations["contacts"];_fail(not isinstance(contacts,list),"contacts differ");contact_fields={"contact_id","entity_a","entity_b","point_m","normal_unit","normal_force_n","tangent_force_n","mode","confidence","source_receipts"}
    for c in contacts:
        _fail(not isinstance(c,Mapping) or set(c)!=contact_fields or c["entity_a"] not in entity_ids or c["entity_b"] not in entity_ids or c["entity_a"]==c["entity_b"] or c["mode"] not in CONTACT_MODES,"contact fields differ");_text(c["contact_id"],"contact_id");_finite(c["point_m"],3,"contact point");n=_finite(c["normal_unit"],3,"contact normal");_fail(abs(math.sqrt(sum(x*x for x in n))-1)>1e-6,"contact normal is not unit");_nonnegative(c["normal_force_n"],"normal force");_nonnegative(c["tangent_force_n"],"tangent force");_prob(c["confidence"],"contact confidence");_fail(not set(c["source_receipts"])<=source_receipts or not c["source_receipts"],"contact lineage differs")
    _unique(contacts,"contact_id","contact")
    goals=observations["goals"];_fail(not isinstance(goals,list),"goals differ");goal_fields={"goal_id","goal_type","entity_id","target_frame_id","target","target_units","source_receipts"}
    for g in goals:
        _fail(not isinstance(g,Mapping) or set(g)!=goal_fields,"goal fields differ");_text(g["goal_id"],"goal_id");_text(g["goal_type"],"goal_type");_fail(g["entity_id"] not in entity_ids,"goal entity differs");_text(g["target_frame_id"],"goal frame");_fail(not isinstance(g["target"],list) or not g["target"] or len(g["target"])>16,"goal target shape differs");_finite(g["target"],len(g["target"]),"goal target");_text(g["target_units"],"goal units");_fail(not set(g["source_receipts"])<=source_receipts or not g["source_receipts"],"goal lineage differs")
    _unique(goals,"goal_id","goal")
    snapshot=payload["snapshot"];_fail(snapshot!={"complete":True,"contains_estimates":any(e["lifecycle"]=="estimated" for e in entities),"contains_occlusions":any(e["lifecycle"]=="occluded" for e in entities),"raw_modalities_included":False},"snapshot status differs")
    authority=payload["authority"];_fail(authority!={"training_executed":False,"model_inference_executed":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False},"observation authority differs")
    without={k:payload[k] for k in payload if k!="envelope_id"};expected_id=observation_envelope_sha256(without);_fail(not isinstance(payload["envelope_id"],str) or payload["envelope_id"]!=expected_id,"observation envelope identity differs")
    return StructuredObservationEnvelope(payload=dict(payload),envelope_id=expected_id)
