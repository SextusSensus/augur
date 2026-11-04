#!/usr/bin/env python3
"""Materialize deterministic association and explicit-missingness fixtures."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any
from materialize_round634_canonical_observations import inspect as inspect_canonical
from src.body_conditioned_entity_association import SCHEMA,associate_entities
from src.body_conditioned_observation_ingress import create_structured_observation_envelope,validate_structured_observation_envelope
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/"packages/round-634-canonical-observations"
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(v:bytes)->str:return hashlib.sha256(v).hexdigest()
def advance(prior:dict[str,Any],suffix:str,missing:str|None)->dict[str,Any]:
 x={k:copy.deepcopy(v) for k,v in prior.items() if k!="envelope_id"};x["identity"]["sequence"]+=1;x["identity"]["timestamp_ns"]+=1_000_000;receipt=sha((suffix+":source").encode());x["sources"][0].update(sequence=x["identity"]["sequence"],timestamp_ns=x["identity"]["timestamp_ns"],receipt=receipt)
 for channel in ("entities","joints","contacts","goals"):
  for row in x["observations"][channel]:row["source_receipts"]=[receipt]
 if missing:
  x["observations"]["entities"]=[e for e in x["observations"]["entities"] if e["entity_id"]!="object-1"];x["observations"]["joints"]=[];x["observations"]["contacts"]=[];x["observations"]["goals"]=[]
 else:
  for e in x["observations"]["entities"]:
   if e["entity_id"]=="object-1":e["entity_id"]="detection-object"
  for j in x["observations"]["joints"]:j["child_entity_id"]="detection-object"
  for c in x["observations"]["contacts"]:c["entity_b"]="detection-object"
  for g in x["observations"]["goals"]:g["entity_id"]="detection-object"
 return create_structured_observation_envelope(x)
def request(prior:dict[str,Any],suffix:str,state:str|None)->dict[str,Any]:
 current=advance(prior,suffix,state);evidence=lambda p,c:{"prior_entity_id":p,"current_entity_id":c,"evidence_type":"exact-tag" if p==c else "geometry-and-type","evidence_receipt":sha((suffix+":"+p+":"+c).encode()),"type_match":True,"distance_m":0.0 if p==c else 0.01,"maximum_distance_m":0.05}
 associations=[evidence("robot-base","robot-base")];missing=[]
 if state:missing=[{"prior_entity_id":"object-1","state":state,"reason":suffix+" explicit provider declaration","evidence_receipt":sha((suffix+":missing").encode())}]
 else:associations.append(evidence("object-1","detection-object"))
 return {"schema":SCHEMA,"prior":prior,"current":current,"associations":associations,"missingness":missing,"capacity":{"entities":16,"joints":32,"contacts":32,"goals":16}}
def materialize(output:Path)->dict[str,Any]:
 prior=inspect_canonical(SOURCE)["outputs"][0];requests=[request(prior,"associated",None),request(prior,"occluded","occluded"),request(prior,"unknown","unknown"),request(prior,"deleted","deleted")];results=[associate_entities(x) for x in requests]
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as td:
  t=Path(td);(t/"requests.jsonl").write_bytes(b"".join(canonical(x) for x in requests));(t/"associated-envelopes.jsonl").write_bytes(b"".join(canonical(x) for x in results));status={"schema":"worldmodel.round634.entity-association-status.v1","requests":4,"actual_training_executed":False,"model_inference_executed":False,"physical_execution_authorized":False};(t/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.round634.entity-association-artifact-manifest.v1","result_ids":[x["envelope_id"] for x in results],"files":{n:sha((t/n).read_bytes()) for n in ("requests.jsonl","associated-envelopes.jsonl","status.json")}};(t/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(t,output)
 return inspect(output)
def inspect(package:Path)->dict[str,Any]:
 m=json.loads((package/"artifact_manifest.json").read_text());names=("requests.jsonl","associated-envelopes.jsonl","status.json")
 if m.get("schema")!="worldmodel.round634.entity-association-artifact-manifest.v1" or set(m.get("files",{}))!=set(names) or any(sha((package/n).read_bytes())!=m["files"][n] for n in names):raise ValueError("association package differs")
 requests=[json.loads(x) for x in (package/"requests.jsonl").read_text().splitlines()];results=[json.loads(x) for x in (package/"associated-envelopes.jsonl").read_text().splitlines()];replay=[associate_entities(x) for x in requests]
 if results!=replay or [x["envelope_id"] for x in results]!=m["result_ids"]:raise ValueError("association replay differs")
 for x in results:validate_structured_observation_envelope(x)
 return {"manifest":m,"requests":requests,"results":results,"status":json.loads((package/"status.json").read_text())}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path,default=ROOT/"packages/round-634-entity-associations");a=ap.parse_args();print(materialize(a.output)["manifest"]["result_ids"][0])
