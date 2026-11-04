from __future__ import annotations
import sys,threading,uuid
from pathlib import Path
from typing import Any
import numpy as np
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,ConfigDict,Field

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.qwen_semantic_interface import LlamaCppQwenBackend
from src.semantic_schemas import TaskContext
from src.semantic_world_model import SemanticWorldModel

app=FastAPI(title="Physical World Model Lab",version="0.2.0");STATIC=Path(__file__).resolve().parent/"static";app.mount("/static",StaticFiles(directory=STATIC),name="static");_lock=threading.Lock();_runtime:SemanticWorldModel|None=None;_backend:LlamaCppQwenBackend|None=None;_jobs:dict[str,dict[str,Any]]={}

class DecideRequest(BaseModel):
 model_config=ConfigDict(extra="forbid",strict=True)
 instruction:str=Field(min_length=3,max_length=500)
 sample_index:int=Field(ge=0,le=255)

def corpus()->dict[str,np.ndarray]:
 with np.load(ROOT/"data/round741-fresh-evaluation-corpus/counterfactuals.npz",allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}

def runtime()->SemanticWorldModel:
 global _runtime,_backend
 if _runtime is None:
  model=ROOT/"models/Qwen3-0.6B-Q8_0.gguf"
  if not model.is_file():raise HTTPException(503,"Qwen model is missing; run python download_qwen_semantic_model.py")
  _backend=LlamaCppQwenBackend(model,context_size=1024);_runtime=SemanticWorldModel(_backend,ROOT)
 return _runtime

def history_for(x:dict[str,np.ndarray],index:int)->np.ndarray:
 seed=int(x["episode_seed"][index]);step=int(x["step_index"][index]);lookup={(int(x["episode_seed"][i]),int(x["step_index"][i])):i for i in range(len(x["state"]))};rows=[]
 for s in range(step+1):
  j=lookup[(seed,s)];rows.append(np.concatenate([x["state"][j].reshape(-1),x["edge_features"][j].reshape(-1),x["previous_action"][j]]))
 return np.asarray(rows[-8:],dtype=np.float32)

@app.get("/")
def index():return FileResponse(STATIC/"index.html")

@app.get("/api/health")
def health():return {"status":"ready","qwen_downloaded":(ROOT/"models/Qwen3-0.6B-Q8_0.gguf").is_file(),"experimental_simulation_enabled":True,"hardware_execution_enabled":False}

@app.get("/api/cases")
def cases():
 x=corpus();return [{"index":i,"role":str(x["role"][i]),"seed":int(x["episode_seed"][i]),"step":int(x["step_index"][i]),"task":str(x["task_id"][i])} for i in range(len(x["state"]))]

@app.post("/api/decide")
def decide(body:DecideRequest)->dict[str,Any]:
 x=corpus();i=body.sample_index
 context=TaskContext(task_id=str(x["task_id"][i]),task_geometry=x["task_geometry"][i].tolist(),task_geometry_mask=x["task_geometry_mask"][i].tolist(),previous_action=x["previous_action"][i].tolist(),decision_index=int(x["step_index"][i]))
 try:
  with _lock:result=runtime().decide(body.instruction,x["state"][i],history_for(x,i),x["candidate_actions"][i],context)
 except (ValueError,KeyError) as exc:raise HTTPException(422,str(exc)) from exc
 d=result["decision"];truth=x["candidate_utilities"][i];oracle=int(np.argmax(truth));regret=float(truth.max()-truth[d.selected_index]);positions=x["state"][i,:,0:3];predicted=d.predicted_successor[:,0:3]
 return {"intent":result["intent"].model_dump(),"decision":{"selected_index":d.selected_index,"selected_action":d.selected_action.astype(float).tolist(),"decision_source":d.decision_source,"expected_utility":d.expected_utility,"uncertainty":d.uncertainty,"regret_q90":d.regret_q90,"catastrophic_probability":d.catastrophic_probability,"predicted_positions":predicted.astype(float).tolist(),"current_positions":positions.astype(float).tolist(),"candidate_scores":d.diagnostics["candidate_scores"],"candidate_uncertainty":d.diagnostics["candidate_uncertainty"],"candidate_risk":d.diagnostics["candidate_catastrophic_probability"]},"evaluation":{"oracle_index":oracle,"selected_oracle_regret":regret,"epsilon_optimal":regret<=.01},"explanation":result["explanation"].model_dump(),"authority":{"experimental_simulation_enabled":True,"validated_simulation_autonomy":False,"hardware_execution_enabled":False}}

def run_selection_job(job_id:str,instruction:str)->None:
 job=_jobs[job_id]
 try:
  x=corpus();indices=np.flatnonzero(x["role"]=="selection");rt=runtime()
  with _lock:intent=rt.language.parse_goal(instruction,"PegInsertionSide-v1")
  rows=[]
  for count,raw_i in enumerate(indices,1):
   i=int(raw_i);goal={"task_id":str(x["task_id"][i]),"task_geometry":x["task_geometry"][i],"task_geometry_mask":x["task_geometry_mask"][i],"previous_action":x["previous_action"][i],"decision_index":int(x["step_index"][i])}
   with _lock:d=rt.physical.decide(x["state"][i],history_for(x,i),x["candidate_actions"][i],goal)
   truth=x["candidate_utilities"][i];oracle=int(np.argmax(truth));regret=float(truth.max()-truth[d.selected_index]);rows.append({"sample_index":i,"seed":int(x["episode_seed"][i]),"step":int(x["step_index"][i]),"selected_index":d.selected_index,"oracle_index":oracle,"regret":regret,"epsilon_optimal":regret<=.01,"catastrophic":regret>.1,"decision_source":d.decision_source,"uncertainty":d.uncertainty,"predicted_risk":d.catastrophic_probability});job.update({"completed":count,"progress":count/len(indices)})
  regrets=np.asarray([row["regret"] for row in rows]);failures=[row for row in rows if not row["epsilon_optimal"]];job.update({"status":"complete","result":{"intent":intent.model_dump(),"case_count":len(rows),"epsilon_optimal_rate":float(np.mean(regrets<=.01)),"mean_regret":float(regrets.mean()),"maximum_regret":float(regrets.max()),"catastrophic_count":int(np.sum(regrets>.1)),"learned_count":sum(row["decision_source"]=="learned" for row in rows),"fallback_count":sum(row["decision_source"]!="learned" for row in rows),"failure_count":len(failures),"failures":failures,"rows":rows}})
 except Exception as exc:job.update({"status":"failed","error":str(exc)})

@app.post("/api/run-selection")
def run_selection(body:DecideRequest):
 job_id=uuid.uuid4().hex;_jobs[job_id]={"status":"running","completed":0,"total":128,"progress":0.0};threading.Thread(target=run_selection_job,args=(job_id,body.instruction),daemon=True).start();return {"job_id":job_id,"case_count":128}

@app.get("/api/jobs/{job_id}")
def job_status(job_id:str):
 if job_id not in _jobs:raise HTTPException(404,"job not found")
 return _jobs[job_id]

@app.on_event("shutdown")
def close_model():
 if _backend is not None:_backend.close()
