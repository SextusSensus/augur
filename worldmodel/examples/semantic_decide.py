from pathlib import Path
import sys,json
import numpy as np
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from src.qwen_semantic_interface import LlamaCppQwenBackend
from src.semantic_schemas import TaskContext
from src.semantic_world_model import SemanticWorldModel

z=np.load(root/"data/round741-fresh-evaluation-corpus/counterfactuals.npz");i=0;history=np.concatenate([z["state"][i].reshape(-1),z["edge_features"][i].reshape(-1),z["previous_action"][i]])[None].astype(np.float32);context=TaskContext(task_id="PegInsertionSide-v1",task_geometry=z["task_geometry"][i].tolist(),task_geometry_mask=z["task_geometry_mask"][i].tolist(),previous_action=z["previous_action"][i].tolist());backend=LlamaCppQwenBackend(root/"models/Qwen3-0.6B-Q8_0.gguf",context_size=1024)
try:result=SemanticWorldModel(backend,root).decide("Insert the peg carefully while avoiding unstable movements.",z["state"][i],history,z["candidate_actions"][i],context);print(json.dumps({"intent":result["intent"].model_dump(),"decision":{"selected_index":result["decision"].selected_index,"decision_source":result["decision"].decision_source,"catastrophic_probability":result["decision"].catastrophic_probability,"experimental_simulation_enabled":result["decision"].diagnostics["experimental_simulation_enabled"],"hardware_execution_enabled":result["decision"].diagnostics["hardware_execution_enabled"]},"explanation":result["explanation"].model_dump()},indent=2))
finally:backend.close()
