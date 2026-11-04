"""Cross-session/device/environment audit for empirical physical scales."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Mapping
from .contracts import ContractValidationError
from .empirical_causal_scales import estimate
from .sealed_evaluation import canonical
SCHEMA="worldmodel-sensor-session-collection/1.0";REPORT="worldmodel-sensor-scale-stability/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def audit(payload):
 if not isinstance(payload,Mapping) or set(payload)!={"schema_version","source_kind","sessions","stability_policy"} or payload["schema_version"]!=SCHEMA or payload["source_kind"] not in ("analytical-production-shaped","independent-physical-sensor"):raise ContractValidationError("session collection contract differs")
 pol=payload["stability_policy"]
 if not isinstance(pol,Mapping) or set(pol)!={"maximum_scale_ratio","minimum_devices","minimum_environments","minimum_sessions_per_device"} or pol!={"maximum_scale_ratio":2.0,"minimum_devices":2,"minimum_environments":2,"minimum_sessions_per_device":2}:raise ContractValidationError("stability policy differs")
 if not isinstance(payload["sessions"],list) or not payload["sessions"]:raise ContractValidationError("sensor sessions empty")
 ids=set();rows=[];devices={};envs=set()
 for s in payload["sessions"]:
  if not isinstance(s,Mapping) or set(s)!={"session_id","device_id","environment_id","started_at","repeat_observations"} or any(not isinstance(s[k],str) or not s[k] for k in ("session_id","device_id","environment_id","started_at")) or s["session_id"] in ids:raise ContractValidationError("sensor session invalid")
  ids.add(s["session_id"]);devices[s["device_id"]]=devices.get(s["device_id"],0)+1;envs.add(s["environment_id"]);e=estimate(s["repeat_observations"]);raw=canonical(s["repeat_observations"]);rows.append({"session_id":s["session_id"],"device_id":s["device_id"],"environment_id":s["environment_id"],"started_at":s["started_at"],"raw_sha256":hashlib.sha256(raw).hexdigest(),"position_scale_m":e["position_scale_m"],"velocity_scale_m_s":e["velocity_scale_m_s"],"estimator_id":e["estimator_id"]})
 ps=[x["position_scale_m"] for x in rows];vs=[x["velocity_scale_m_s"] for x in rows];pr=max(ps)/min(ps);vr=max(vs)/min(vs);coverage=len(devices)>=2 and len(envs)>=2 and min(devices.values())>=2;stable=coverage and pr<=2 and vr<=2
 report={"schema_version":REPORT,"source_kind":payload["source_kind"],"session_estimates":rows,"coverage":{"devices":len(devices),"environments":len(envs),"sessions":len(rows),"minimum_sessions_per_device":min(devices.values()),"sufficient":coverage},"stability":{"position_scale_ratio":pr,"velocity_scale_ratio":vr,"maximum_allowed_ratio":2.0,"stable":stable},"authority":{"mechanism_verified":True,"independent_physical_evidence":payload["source_kind"]=="independent-physical-sensor","physical_scale_authority":stable and payload["source_kind"]=="independent-physical-sensor","simulation_eligible":False,"hardware_approved":False}};report["report_id"]=_id(report,"report_id");return report
def run(input_path:Path,output_path:Path):
 if output_path.exists():raise ContractValidationError("stability report exists; overwrite disabled")
 r=audit(json.loads(input_path.read_text()));output_path.write_bytes(canonical(r));return r
__all__=["SCHEMA","audit","run"]
