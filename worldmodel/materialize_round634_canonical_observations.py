#!/usr/bin/env python3
"""Materialize nontrivial frame/unit/clock canonicalization fixtures."""
from __future__ import annotations
import argparse,copy,hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any
import numpy as np
from materialize_round634_observation_envelopes import inspect as inspect_envelopes
from src.body_conditioned_observation_canonicalization import RAW_SCHEMA,REQUEST_SCHEMA,canonicalize_provider_observation,matrix,qmul
from src.body_conditioned_observation_ingress import validate_structured_observation_envelope
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/"packages/round-634-structured-observation-envelopes"
Q=np.asarray([0.0,0.0,math.sqrt(0.5),math.sqrt(0.5)]);QI=np.asarray([0.0,0.0,-math.sqrt(0.5),math.sqrt(0.5)]);R=matrix(Q);T=np.asarray([1.0,2.0,3.0]);UNITS={"length":"cm","angle":"deg","time":"ns","linear_velocity":"cm/s","angular_velocity":"deg/s","mass":"g","inertia":"g*cm^2","force":"kN","torque":"N*cm"}
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(v:bytes)->str:return hashlib.sha256(v).hexdigest()
def request_from(envelope:dict[str,Any])->dict[str,Any]:
 raw={k:copy.deepcopy(v) for k,v in envelope.items() if k!="envelope_id"};raw["schema"]=RAW_SCHEMA;raw["units"]=UNITS;raw["identity"]["frame_id"]="sensor";raw["identity"]["timestamp_ns"]-=5000
 for s in raw["sources"]:s["frame_id"]="sensor";s["timestamp_ns"]-=5000
 for e in raw["observations"]["entities"]:
  if e["pose"] is None:continue
  e["pose"]["position_m"]=(R.T@(np.asarray(e["pose"]["position_m"])-T)/0.01).tolist();q=qmul(QI,np.asarray(e["pose"]["orientation_xyzw"]));e["pose"]["orientation_xyzw"]=(q/np.linalg.norm(q)).tolist();e["twist"]["linear_m_s"]=(R.T@np.asarray(e["twist"]["linear_m_s"])/0.01).tolist();e["twist"]["angular_rad_s"]=(R.T@np.asarray(e["twist"]["angular_rad_s"])/(math.pi/180)).tolist();e["physical"]["mass_kg"]/=0.001;e["physical"]["inertia_diagonal_kg_m2"]=(np.asarray(e["physical"]["inertia_diagonal_kg_m2"])/1e-7).tolist()
  for key,scale in (("position_variance_m2",0.01),("orientation_variance_rad2",math.pi/180),("linear_velocity_variance_m2_s2",0.01),("angular_velocity_variance_rad2_s2",math.pi/180)):e["uncertainty"][key]=(np.asarray(e["uncertainty"][key])/(scale*scale)).tolist()
 for j in raw["observations"]["joints"]:j["position"]/=math.pi/180;j["velocity"]/=math.pi/180;j["effort"]/=0.01;j["axis"]=(R.T@np.asarray(j["axis"])).tolist()
 for c in raw["observations"]["contacts"]:c["point_m"]=(R.T@(np.asarray(c["point_m"])-T)/0.01).tolist();c["normal_unit"]=(R.T@np.asarray(c["normal_unit"])).tolist();c["normal_force_n"]/=1000;c["tangent_force_n"]/=1000
 for g in raw["observations"]["goals"]:
  if len(g["target"])==3:g["target"]=(R.T@(np.asarray(g["target"])-T)/0.01).tolist();g["target_units"]="cm";g["target_frame_id"]="sensor"
 return {"schema":REQUEST_SCHEMA,"raw":raw,"transform":{"source_frame_id":"sensor","target_frame_id":"world","translation_m":T.tolist(),"rotation_xyzw":Q.tolist()},"clock":{"source_time_unit":"ns","reference_source_time":0,"offset_ns":5000,"drift_ppm":0.0,"maximum_abs_drift_ppm":100.0},"target_frame_id":"world"}
def materialize(output:Path)->dict[str,Any]:
 source=inspect_envelopes(SOURCE)["envelopes"];requests=[request_from(x) for x in source];outputs=[canonicalize_provider_observation(x) for x in requests]
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as td:
  t=Path(td);(t/"requests.jsonl").write_bytes(b"".join(canonical(x) for x in requests));(t/"canonical-envelopes.jsonl").write_bytes(b"".join(canonical(x) for x in outputs));status={"schema":"worldmodel.round634.canonical-observation-status.v1","requests":4,"target_frame_id":"world","training_executed":False,"model_inference_executed":False,"physical_execution_authorized":False};(t/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.round634.canonical-observation-artifact-manifest.v1","canonical_envelope_ids":[x["envelope_id"] for x in outputs],"files":{n:sha((t/n).read_bytes()) for n in ("requests.jsonl","canonical-envelopes.jsonl","status.json")}};(t/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(t,output)
 return inspect(output)
def inspect(package:Path)->dict[str,Any]:
 m=json.loads((package/"artifact_manifest.json").read_text());names=("requests.jsonl","canonical-envelopes.jsonl","status.json");
 if m.get("schema")!="worldmodel.round634.canonical-observation-artifact-manifest.v1" or set(m.get("files",{}))!=set(names) or any(sha((package/n).read_bytes())!=m["files"][n] for n in names):raise ValueError("canonicalization package differs")
 requests=[json.loads(x) for x in (package/"requests.jsonl").read_text().splitlines()];outputs=[json.loads(x) for x in (package/"canonical-envelopes.jsonl").read_text().splitlines()];replay=[canonicalize_provider_observation(x) for x in requests]
 if outputs!=replay or [x["envelope_id"] for x in outputs]!=m["canonical_envelope_ids"]:raise ValueError("canonical replay differs")
 for x in outputs:validate_structured_observation_envelope(x)
 return {"manifest":m,"requests":requests,"outputs":outputs,"status":json.loads((package/"status.json").read_text())}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path,default=ROOT/"packages/round-634-canonical-observations");a=ap.parse_args();print(materialize(a.output)["manifest"]["canonical_envelope_ids"][0])
