"""Compose sensor-scale stability with device calibration traceability."""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path
from typing import Mapping
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .sensor_scale_stability import audit as stability_audit
SCHEMA="worldmodel-calibration-traceability-package/1.0";REPORT="worldmodel-calibration-traceability-report/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def _hash(x):return isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) is not None
def verify(payload):
 if not isinstance(payload,Mapping) or set(payload)!={"schema_version","source_kind","reference_standards","certificates","session_bindings","sensor_session_collection"} or payload["schema_version"]!=SCHEMA or payload["source_kind"] not in ("analytical-production-shaped","independent-metrology-chain"):raise ContractValidationError("traceability package contract differs")
 standards={}
 for s in payload["reference_standards"]:
  if not isinstance(s,Mapping) or set(s)!={"standard_id","quantity","unit","value","uncertainty","artifact_sha256"} or s["standard_id"] in standards or s["quantity"] not in ("position","velocity") or s["unit"]!=("m" if s["quantity"]=="position" else "m/s") or not isinstance(s["value"],(int,float)) or s["value"]<=0 or not isinstance(s["uncertainty"],(int,float)) or s["uncertainty"]<0 or not _hash(s["artifact_sha256"]):raise ContractValidationError("reference standard invalid")
  standards[s["standard_id"]]=s
 certs={}
 for c in payload["certificates"]:
  fields={"certificate_id","device_id","position_standard_id","velocity_standard_id","issued_at","expires_at","position_uncertainty_m","velocity_uncertainty_m_s","artifact_sha256"}
  if not isinstance(c,Mapping) or set(c)!=fields or c["certificate_id"] in certs or c["position_standard_id"] not in standards or c["velocity_standard_id"] not in standards or standards[c["position_standard_id"]]["quantity"]!="position" or standards[c["velocity_standard_id"]]["quantity"]!="velocity" or not _hash(c["artifact_sha256"]) or not c["issued_at"]<c["expires_at"] or c["position_uncertainty_m"]<=0 or c["velocity_uncertainty_m_s"]<=0:raise ContractValidationError("calibration certificate invalid")
  certs[c["certificate_id"]]=c
 collection=payload["sensor_session_collection"];stability=stability_audit(collection);sessions={s["session_id"]:s for s in collection["sessions"]};bindings={}
 for b in payload["session_bindings"]:
  if not isinstance(b,Mapping) or set(b)!={"session_id","certificate_id"} or b["session_id"] in bindings or b["session_id"] not in sessions or b["certificate_id"] not in certs:raise ContractValidationError("session calibration binding invalid")
  bindings[b["session_id"]]=b["certificate_id"]
 if set(bindings)!=set(sessions):raise ContractValidationError("every session requires one calibration binding")
 estimates={x["session_id"]:x for x in stability["session_estimates"]};verified=[]
 for sid,cid in sorted(bindings.items()):
  s=sessions[sid];c=certs[cid];e=estimates[sid]
  if c["device_id"]!=s["device_id"] or not c["issued_at"]<=s["started_at"]<=c["expires_at"]:raise ContractValidationError("certificate device or validity mismatch")
  if c["position_uncertainty_m"]>0.5*e["position_scale_m"] or c["velocity_uncertainty_m_s"]>0.5*e["velocity_scale_m_s"]:raise ContractValidationError("calibration uncertainty exceeds empirical budget")
  verified.append({"session_id":sid,"certificate_id":cid,"device_id":s["device_id"],"valid_at_acquisition":True,"uncertainty_budget_passed":True})
 independent=payload["source_kind"]=="independent-metrology-chain" and collection["source_kind"]=="independent-physical-sensor"
 report={"schema_version":REPORT,"stability_report_id":stability["report_id"],"verified_session_bindings":verified,"traceability":{"standards":len(standards),"certificates":len(certs),"sessions":len(verified),"structurally_complete":True,"independent_metrology_chain":independent},"authority":{"numerically_stable":stability["stability"]["stable"],"physical_scale_authority":stability["stability"]["stable"] and independent,"simulation_eligible":False,"hardware_approved":False}};report["report_id"]=_id(report,"report_id");return report
def run(input_path:Path,output_path:Path):
 if output_path.exists():raise ContractValidationError("traceability report exists; overwrite disabled")
 r=verify(json.loads(input_path.read_text()));output_path.write_bytes(canonical(r));return r
__all__=["SCHEMA","run","verify"]
