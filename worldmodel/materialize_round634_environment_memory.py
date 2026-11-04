#!/usr/bin/env python3
"""Materialize atomic structured environment-memory reconciliation."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any
from materialize_round634_occlusion_states import inspect as inspect_occlusion
from src.body_conditioned_environment_memory import initialize_environment_memory,reconcile_environment_memory,validate_environment_memory
from src.body_conditioned_observation_ingress import create_structured_observation_envelope
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/"packages/round-634-occlusion-state"
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(v:bytes)->str:return hashlib.sha256(v).hexdigest()
def reacquire(estimated:dict[str,Any],prior:dict[str,Any])->dict[str,Any]:
 x={k:copy.deepcopy(v) for k,v in estimated.items() if k!="envelope_id"};x["identity"]["sequence"]+=1;x["identity"]["timestamp_ns"]+=1_000_000;receipt=sha(b"round634-reacquired-source");x["sources"][0].update(sequence=x["identity"]["sequence"],timestamp_ns=x["identity"]["timestamp_ns"],receipt=receipt)
 x["observations"]["joints"]=copy.deepcopy(prior["observations"]["joints"]);x["observations"]["contacts"]=copy.deepcopy(prior["observations"]["contacts"]);x["observations"]["goals"]=copy.deepcopy(prior["observations"]["goals"])
 for channel in x["observations"].values():
  for row in channel:row["source_receipts"]=[receipt]
 obj=next(e for e in x["observations"]["entities"] if e["entity_id"]=="object-1");obj["lifecycle"]="observed";obj["uncertainty"]["kind"]="measured";obj["uncertainty"]["confidence"]=0.98;x["snapshot"]["contains_estimates"]=False
 return create_structured_observation_envelope(x)
def materialize(output:Path)->dict[str,Any]:
 source=inspect_occlusion(SOURCE);prior=source["prior.json"];estimated=source["occlusion-state.json"]["state_envelope"];observed=reacquire(estimated,prior);s0=initialize_environment_memory(prior);s1=reconcile_environment_memory(s0,estimated,s0["state_id"]);s2=reconcile_environment_memory(s1,observed,s1["state_id"]);states=[s0,s1,s2]
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as td:
  t=Path(td);(t/"updates.jsonl").write_bytes(b"".join(canonical(x) for x in (prior,estimated,observed)));(t/"states.jsonl").write_bytes(b"".join(canonical(x) for x in states));(t/"final-state.json").write_bytes(canonical(s2));status={"schema":"worldmodel.round634.environment-memory-status.v1","accepted_updates":3,"atomic":True,"raw_modalities_processed":[],"model_inference_executed":False,"actual_training_executed":False,"physical_execution_authorized":False};(t/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.round634.environment-memory-artifact-manifest.v1","final_state_id":s2["state_id"],"files":{n:sha((t/n).read_bytes()) for n in ("updates.jsonl","states.jsonl","final-state.json","status.json")}};(t/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(t,output)
 return inspect(output)
def inspect(package:Path)->dict[str,Any]:
 m=json.loads((package/"artifact_manifest.json").read_text());names=("updates.jsonl","states.jsonl","final-state.json","status.json")
 if m.get("schema")!="worldmodel.round634.environment-memory-artifact-manifest.v1" or set(m.get("files",{}))!=set(names) or any(sha((package/n).read_bytes())!=m["files"][n] for n in names):raise ValueError("environment memory package differs")
 updates=[json.loads(x) for x in (package/"updates.jsonl").read_text().splitlines()];states=[json.loads(x) for x in (package/"states.jsonl").read_text().splitlines()];replay=[initialize_environment_memory(updates[0])];replay.append(reconcile_environment_memory(replay[-1],updates[1],replay[-1]["state_id"]));replay.append(reconcile_environment_memory(replay[-1],updates[2],replay[-1]["state_id"]))
 if states!=replay or json.loads((package/"final-state.json").read_text())!=replay[-1] or m["final_state_id"]!=replay[-1]["state_id"]:raise ValueError("environment memory replay differs")
 for x in states:validate_environment_memory(x)
 return {"manifest":m,"updates":updates,"states":states,"status":json.loads((package/"status.json").read_text())}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path,default=ROOT/"packages/round-634-environment-memory");a=ap.parse_args();print(materialize(a.output)["manifest"]["final_state_id"])
