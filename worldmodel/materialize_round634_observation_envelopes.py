#!/usr/bin/env python3
"""Materialize deterministic Gate-1 structured-observation fixtures."""
from __future__ import annotations
import argparse, hashlib, json, shutil, tempfile
from pathlib import Path
from typing import Any
from src.body_conditioned_observation_ingress import PROVIDERS,SCHEMA,UNITS,create_structured_observation_envelope,validate_structured_observation_envelope
ROOT=Path(__file__).resolve().parent
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(v:bytes)->str:return hashlib.sha256(v).hexdigest()
def fixture(provider_class:str,index:int)->dict[str,Any]:
 provider_id=provider_class+"-fixture";source=sha((provider_id+":source").encode());cap=sha((provider_id+":capability").encode());robot="arm" if index%2==0 else "mobile-manipulator";base="robot-base";obj="object-1"
 uncertainty={"position_variance_m2":[1e-6]*3,"orientation_variance_rad2":[1e-6]*3,"linear_velocity_variance_m2_s2":[1e-4]*3,"angular_velocity_variance_rad2_s2":[1e-4]*3,"confidence":0.99,"kind":"measured"}
 entity=lambda eid,etype,pos,mass:{"entity_id":eid,"entity_type":etype,"lifecycle":"observed","pose":{"position_m":pos,"orientation_xyzw":[0,0,0,1]},"twist":{"linear_m_s":[0,0,0],"angular_rad_s":[0,0,0]},"physical":{"mass_kg":mass,"inertia_diagonal_kg_m2":[0.1,0.1,0.1]},"uncertainty":uncertainty,"source_receipts":[source]}
 payload={"schema":SCHEMA,"identity":{"provider_id":provider_id,"provider_class":provider_class,"robot_id":robot+"-001","embodiment_id":robot,"environment_id":"round634-lab","session_id":"session-634","epoch":1,"frame_id":"world","sequence":index,"timestamp_ns":1_000_000_000+index,"capability_manifest_sha256":cap},"units":UNITS,"sources":[{"source_id":provider_id+"-source","provider_class":provider_class,"frame_id":"world","sequence":index,"timestamp_ns":1_000_000_000+index,"receipt":source}],"observations":{"entities":[entity(base,"robot-base",[0,0,0.5],20),entity(obj,"object",[0.5,0,0.1],1)],"joints":[{"joint_id":"base-object-fixture","joint_type":"fixed","parent_entity_id":base,"child_entity_id":obj,"position":0.0,"velocity":0.0,"effort":0.0,"axis":[0,0,0],"confidence":0.99,"source_receipts":[source]}],"contacts":[{"contact_id":"object-support","entity_a":base,"entity_b":obj,"point_m":[0.5,0,0.05],"normal_unit":[0,0,1],"normal_force_n":9.81,"tangent_force_n":0.0,"mode":"sticking","confidence":0.99,"source_receipts":[source]}],"goals":[{"goal_id":"reach-object","goal_type":"relative-position","entity_id":obj,"target_frame_id":"world","target":[0.6,0,0.1],"target_units":"m","source_receipts":[source]}]},"snapshot":{"complete":True,"contains_estimates":False,"contains_occlusions":False,"raw_modalities_included":False},"authority":{"training_executed":False,"model_inference_executed":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}}
 return create_structured_observation_envelope(payload)
def materialize(output:Path)->dict[str,Any]:
 rows=[fixture(p,i+1) for i,p in enumerate(sorted(PROVIDERS))]
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as td:
  t=Path(td);(t/"envelopes.jsonl").write_bytes(b"".join(canonical(x) for x in rows));status={"schema":"worldmodel.round634.observation-envelope-package-status.v1","providers":len(rows),"raw_modalities_included":False,"training_executed":False,"model_inference_executed":False,"physical_execution_authorized":False};(t/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.round634.observation-envelope-artifact-manifest.v1","envelope_ids":[x["envelope_id"] for x in rows],"files":{"envelopes.jsonl":sha((t/"envelopes.jsonl").read_bytes()),"status.json":sha((t/"status.json").read_bytes())}};(t/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(t,output)
 return inspect(output)
def inspect(package:Path)->dict[str,Any]:
 manifest=json.loads((package/"artifact_manifest.json").read_text());status=json.loads((package/"status.json").read_text());rows=[json.loads(x) for x in (package/"envelopes.jsonl").read_text().splitlines()]
 if manifest.get("schema")!="worldmodel.round634.observation-envelope-artifact-manifest.v1" or set(manifest.get("files",{}))!={"envelopes.jsonl","status.json"}:raise ValueError("manifest differs")
 if any(sha((package/n).read_bytes())!=d for n,d in manifest["files"].items()):raise ValueError("package receipt differs")
 validated=[validate_structured_observation_envelope(x) for x in rows]
 if [x.envelope_id for x in validated]!=manifest["envelope_ids"] or status!={"schema":"worldmodel.round634.observation-envelope-package-status.v1","providers":4,"raw_modalities_included":False,"training_executed":False,"model_inference_executed":False,"physical_execution_authorized":False}:raise ValueError("package content differs")
 return {"manifest":manifest,"status":status,"envelopes":rows}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path,default=ROOT/"packages/round-634-structured-observation-envelopes");args=ap.parse_args();print(materialize(args.output)["manifest"]["envelope_ids"][0])
