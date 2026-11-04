from pathlib import Path
import sys
import numpy as np

root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root));from src.physical_world_model import PhysicalWorldModel
source=np.load(root/"data/round741-fresh-evaluation-corpus/counterfactuals.npz");i=0;history=np.zeros((1,204),np.float32);history[0]=np.concatenate([source["state"][i].reshape(-1),source["edge_features"][i].reshape(-1),source["previous_action"][i]]);goal={"task_id":str(source["task_id"][i]),"task_geometry":source["task_geometry"][i],"task_geometry_mask":source["task_geometry_mask"][i],"previous_action":source["previous_action"][i]};decision=PhysicalWorldModel(root).decide(source["state"][i],history,source["candidate_actions"][i],goal);print({"selected_index":decision.selected_index,"decision_source":decision.decision_source,"expected_utility":decision.expected_utility,"catastrophic_probability":decision.catastrophic_probability,"execution_authorized":decision.diagnostics["execution_authorized"]})
