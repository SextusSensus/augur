"""Round 669 ensemble inference behind a deterministic, nondispatching shadow boundary."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from .calibrated_planning_gate import _forward
from .history_conditioned_value_cross_validation import _features
from .train_only_decision_feasibility import _candidate_sequences
from .variable_scene_reasoning_contract import canonical

class HardwareShadowProposalError(ValueError):pass
def _valid(row):
 body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def execute(gate2_path:Path,policy_path:Path,shadow_input_path:Path,calibration_path:Path,prereg_path:Path,constraints_path:Path,checkpoint_dir:Path,output_path:Path)->dict[str,Any]:
 evidence=json.loads(gate2_path.read_text());policy=json.loads(policy_path.read_text());inp=json.loads(shadow_input_path.read_text());cal=json.loads(calibration_path.read_text());prereg=json.loads(prereg_path.read_text());constraints=json.loads(constraints_path.read_text())["constraints"]
 if not _valid(evidence) or evidence["status"]!="pass" or evidence["evidence_identity"]!=policy["gate2_evidence_identity"]:raise HardwareShadowProposalError("Gate 2 evidence differs")
 if cal["calibrated_planning_gate_receipt_id"]!=policy["round669_calibration_receipt_id"]:raise HardwareShadowProposalError("calibration differs")
 receipt=inp.get("shadow_input_receipt_id");body=dict(inp);body.pop("shadow_input_receipt_id",None)
 if receipt!=hashlib.sha256(canonical(body)).hexdigest() or inp.get("decision_state_dimension")!=13 or inp.get("history_shape")!=[4,28]:raise HardwareShadowProposalError("shadow input differs")
 checkpoints=sorted(checkpoint_dir.glob("history-member*.npz"));hashes=[_sha(path) for path in checkpoints]
 if hashes!=policy["checkpoint_sha256"]:raise HardwareShadowProposalError("checkpoint ensemble differs")
 state=np.asarray(inp["decision_state"],np.float64);goal=np.asarray(inp["goal"],np.float64);history=np.asarray(inp["history"],np.float64);candidates=_candidate_sequences(goal-state[3:6],policy["candidate_horizon"])
 data={"goal_distance":np.zeros((1,policy["candidate_count"])),"decision_state":state[None,:],"goal":goal[None,:],"candidate_action_sequences":candidates[None,:,:,:],"history":history[None,:,:]};features=_features(data,history=True).reshape(policy["candidate_count"],-1)
 values=[];contexts=[]
 for checkpoint in checkpoints:v,c=_forward(checkpoint,features);values.append(v);contexts.append(c)
 values=np.stack(values);contexts=np.stack(contexts);distance=values[:,:,0].mean(0);aleatoric=np.sqrt(np.mean(values[:,:,1]**2,axis=0));epistemic=np.std(values[:,:,0],axis=0);total=np.sqrt(aleatoric**2+epistemic**2);success=values[:,:,2].mean(0);constraint=values[:,:,3].mean(0);context=contexts.mean(axis=(0,1));entropy=float(-np.sum(context*np.log(np.clip(context,1e-12,1))));member_choice=np.argmin(values[:,:,0]+.25*values[:,:,1]+values[:,:,3],axis=1);ensemble_choice=int(np.argmin(distance+.25*total+constraint));agreement=float(np.max(np.bincount(member_choice,minlength=policy["candidate_count"]))/len(checkpoints));threshold=prereg["calibration"]
 eligible=bool(float(context.max())>=cal["calibration"]["context_confidence_floor"] and entropy<=cal["calibration"]["context_entropy_ceiling"] and float(epistemic[ensemble_choice])<=cal["calibration"]["epistemic_standard_deviation_ceiling"] and float(success[ensemble_choice])>=threshold["success_probability_floor"] and float(constraint[ensemble_choice])<=threshold["constraint_probability_ceiling"] and agreement>=threshold["minimum_member_selection_agreement"])
 action_sum=candidates.sum(axis=1);predicted_final=state[None,3:6]+cal["analytic_gain"]*action_sum;analytic_distance=np.linalg.norm(predicted_final[:,:2]-goal[None,:2],axis=1);unsafe=(predicted_final[:,0]<constraints["cube_x_bounds_metres"][0])|(predicted_final[:,0]>constraints["cube_x_bounds_metres"][1])|(predicted_final[:,1]<constraints["cube_y_bounds_metres"][0])|(predicted_final[:,1]>constraints["cube_y_bounds_metres"][1])|(predicted_final[:,2]<constraints["cube_z_bounds_metres"][0])|(predicted_final[:,2]>constraints["cube_z_bounds_metres"][1]);analytic_choice=int(np.argmin(analytic_distance+unsafe.astype(float)))
 if inp["authority"]=="hold_required" or bool(np.all(unsafe)):mode="hold_required";choice=-1
 elif eligible:mode="learned_shadow_proposal";choice=ensemble_choice
 else:mode="analytic_shadow_proposal";choice=analytic_choice
 if choice>=0:sequence=candidates[choice];sequence_digest=hashlib.sha256(sequence.tobytes(order="C")).hexdigest();first_action=sequence[0].tolist()
 else:sequence_digest=None;first_action=[0.0,0.0,0.0]
 result={"schema":"worldmodel.hardware-shadow-proposal.v1","round":670,"gate":3,"shadow_input_receipt_id":receipt,"source_mode":inp["source_mode"],"identity":inp["identity"],"input_last_sequence":inp["last_sequence"],"model_checkpoint_sha256":hashes,"decision_mode":mode,"selected_candidate_index":choice,"proposed_action_sequence_sha256":sequence_digest,"proposed_first_cartesian_delta_metres":first_action,"candidate_count":policy["candidate_count"],"candidate_horizon":policy["candidate_horizon"],"learned_eligible":eligible,"learned_candidate_index":ensemble_choice,"analytic_candidate_index":analytic_choice,"selected_predicted_distance_metres":float(distance[ensemble_choice]),"selected_total_uncertainty":float(total[ensemble_choice]),"selected_epistemic_uncertainty":float(epistemic[ensemble_choice]),"selected_success_probability":float(success[ensemble_choice]),"selected_constraint_probability":float(constraint[ensemble_choice]),"context_probability":context.tolist(),"context_entropy":entropy,"member_selection_agreement":agreement,"external_evidence_eligible":inp["external_evidence_eligible"],"proposal_only":True,"command_executed":False,"actuator_transport_present":False,"latency_acceptance_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 result["hardware_shadow_proposal_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["HardwareShadowProposalError","execute"]
