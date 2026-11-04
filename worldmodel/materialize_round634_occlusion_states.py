#!/usr/bin/env python3
"""Materialize short-horizon conservative occlusion states."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any
from materialize_round634_entity_associations import inspect as inspect_associations
from src.body_conditioned_entity_association import associate_entities
from src.body_conditioned_observation_ingress import create_structured_observation_envelope
from src.body_conditioned_occlusion_state import propagate_occlusion_state,validate_occlusion_state
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/"packages/round-634-entity-associations";POLICY={"maximum_horizon_ns":100_000_000,"maximum_acceleration_m_s2":2.0,"position_process_variance_m2_s":0.001,"velocity_process_variance_m2_s3":0.01,"confidence_decay_per_s":2.0}
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(v:bytes)->str:return hashlib.sha256(v).hexdigest()
def materialize(output:Path)->dict[str,Any]:
 source=inspect_associations(SOURCE);request=copy.deepcopy(source["requests"][1]);prior={k:copy.deepcopy(v) for k,v in request["prior"].items() if k!="envelope_id"};next(e for e in prior["observations"]["entities"] if e["entity_id"]=="object-1")["twist"]["linear_m_s"]=[0.1,-0.05,0.0];request["prior"]=create_structured_observation_envelope(prior);current=associate_entities(request);state=propagate_occlusion_state(request["prior"],current,POLICY)
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as td:
  t=Path(td);files={"prior.json":request["prior"],"occluded.json":current,"policy.json":POLICY,"occlusion-state.json":state,"status.json":{"schema":"worldmodel.round634.occlusion-package-status.v1","raw_modalities_processed":[],"model_inference_executed":False,"actual_training_executed":False,"physical_execution_authorized":False}}
  for n,v in files.items():(t/n).write_bytes(canonical(v))
  manifest={"schema":"worldmodel.round634.occlusion-state-artifact-manifest.v1","state_id":state["state_id"],"files":{n:sha((t/n).read_bytes()) for n in files}};(t/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(t,output)
 return inspect(output)
def inspect(package:Path)->dict[str,Any]:
 m=json.loads((package/"artifact_manifest.json").read_text());names=("prior.json","occluded.json","policy.json","occlusion-state.json","status.json")
 if m.get("schema")!="worldmodel.round634.occlusion-state-artifact-manifest.v1" or set(m.get("files",{}))!=set(names) or any(sha((package/n).read_bytes())!=m["files"][n] for n in names):raise ValueError("occlusion package differs")
 values={n:json.loads((package/n).read_text()) for n in names};validate_occlusion_state(values["occlusion-state.json"],values["prior.json"],values["occluded.json"],values["policy.json"])
 if m["state_id"]!=values["occlusion-state.json"]["state_id"]:raise ValueError("occlusion identity differs")
 return {"manifest":m,**values}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path,default=ROOT/"packages/round-634-occlusion-state");a=ap.parse_args();print(materialize(a.output)["manifest"]["state_id"])
