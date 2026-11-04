from __future__ import annotations
import json,os
from pathlib import Path
from typing import Protocol
from .semantic_schemas import GoalIntent,DecisionExplanation

class JsonLanguageBackend(Protocol):
 def generate_json(self,system:str,user:str,schema:dict)->str:...

class LlamaCppQwenBackend:
 def __init__(self,model_path:Path|str|None=None,*,context_size:int=2048,threads:int|None=None):
  from llama_cpp import Llama
  path=Path(model_path or os.environ.get("WORLDMODEL_QWEN_GGUF","models/Qwen3-0.6B-Q8_0.gguf"))
  if not path.is_file():raise FileNotFoundError(f"Qwen GGUF not found: {path}. Run download_qwen_semantic_model.py")
  self.model=Llama(model_path=str(path),n_ctx=context_size,n_threads=threads or max(1,(os.cpu_count() or 2)//2),n_gpu_layers=0,verbose=False)
 def generate_json(self,system:str,user:str,schema:dict)->str:
  out=self.model.create_chat_completion(messages=[{"role":"system","content":system},{"role":"user","content":user+" /no_think"}],temperature=0,max_tokens=256,response_format={"type":"json_object","schema":schema});return str(out["choices"][0]["message"]["content"])
 def close(self)->None:self.model.close()

class QwenSemanticInterface:
 def __init__(self,backend:JsonLanguageBackend):self.backend=backend
 def parse_goal(self,instruction:str,current_task:str)->GoalIntent:
  if not isinstance(instruction,str) or not instruction.strip():raise ValueError("instruction must be nonempty")
  system=("You translate a human robotics instruction into JSON only. You never select motor actions. "
          "Use exactly the supplied current task_id and only schema-listed constraints. "
          "risk_tolerance means willingness to accept physical risk: careful, safely, cautiously, or avoid unstable means 0.1; normal means 0.5; fast or risk-accepting means 0.8. "
          "Map careful/safe to prefer_low_uncertainty; avoid collision to avoid_collision; gentle/minimal movement to minimize_motion; maintain grip/contact to preserve_contact; and completion language to stop_on_success. "
          "Do not invent constraints not implied by the instruction.")
  raw=self.backend.generate_json(system,f"Current task_id: {current_task}\nInstruction: {instruction}",GoalIntent.model_json_schema());intent=GoalIntent.model_validate_json(raw)
  if intent.task_id!=current_task:raise ValueError("language model changed the active simulator task")
  text=instruction.lower();constraints=[]
  rules=(("avoid_collision",("collision","obstacle")),("prefer_low_uncertainty",("careful","safely","safe","cautious","unstable")),("minimize_motion",("gentle","minimal movement","minimum movement")),("preserve_contact",("maintain contact","keep contact","maintain grip","keep grip")),("stop_on_success",("stop when","once complete","when complete")))
  for name,terms in rules:
   if any(term in text for term in terms):constraints.append(name)
  risk=.1 if any(x in text for x in ("careful","safely","safe","cautious","unstable")) else .8 if any(x in text for x in ("fast","risk-accepting","aggressive")) else .5
  return intent.model_copy(update={"risk_tolerance":risk,"constraints":constraints})
 def explain(self,intent:GoalIntent,decision)->DecisionExplanation:
  payload={"objective":intent.objective,"selected_action_index":decision.selected_index,"decision_source":decision.decision_source,"expected_utility":decision.expected_utility,"uncertainty":decision.uncertainty,"regret_q90":decision.regret_q90,"catastrophic_probability":decision.catastrophic_probability,"simulation_only":True};system="Explain a structured physical-world decision. Do not claim safety, hardware authority, or task success. Return JSON only.";raw=self.backend.generate_json(system,json.dumps(payload,separators=(",",":")),DecisionExplanation.model_json_schema());result=DecisionExplanation.model_validate_json(raw)
  if result.selected_action_index!=decision.selected_index:raise ValueError("explanation changed the selected action")
  return result

__all__=["QwenSemanticInterface","LlamaCppQwenBackend","JsonLanguageBackend"]
