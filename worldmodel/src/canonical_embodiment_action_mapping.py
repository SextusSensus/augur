from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.fresh_state_receding_horizon import compile_fresh_state_replan
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical

GATE7="c798e18fcd900341eaee73553beed5358a77059af7e9588f4c8e5dc34697a1a7"
class EmbodimentActionMappingError(ValueError):pass
def _verified(path:Path)->dict[str,Any]:
 v=json.loads(path.read_text());u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round650.fresh-state-receding-horizon-evidence.v1" or v.get("gate")!=7 or v.get("status")!="pass" or stored!=GATE7 or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("hardware_dispatch_performed") is not False:raise EmbodimentActionMappingError("Gate 7 evidence differs")
 return v
def compile_embodiment_action_mapping(gate7_path:Path,gate6_path:Path,gate5_path:Path,gate4_path:Path,gate3_path:Path,gate2_path:Path,gate1_path:Path,request_path:Path,examples_root:Path,evidence_root:Path,action_path:Path,event_query_path:Path,transition_query_path:Path,attribution_query_path:Path,evaluation_query_path:Path,minimax_query_path:Path,replan_query_path:Path,mapping_query_path:Path)->dict[str,Any]:
 ev=_verified(gate7_path);replan=compile_fresh_state_replan(gate6_path,gate5_path,gate4_path,gate3_path,gate2_path,gate1_path,request_path,examples_root,evidence_root,action_path,event_query_path,transition_query_path,attribution_query_path,evaluation_query_path,minimax_query_path,replan_query_path)
 if replan["fresh_state_replan_receipt_id"]!=ev["fresh_state_replan_receipt_id"]:raise EmbodimentActionMappingError("Gate 7 receipt differs")
 q=json.loads(mapping_query_path.read_text());expected={"schema":"worldmodel.canonical-to-embodiment-action-mapping-query.v1","query_id":"round650-two-embodiment-orthogonal-action-map","gate_7_evidence_identity":GATE7,"branch_scales":{"reverse":-1.,"hold":0.,"forward":1.},"selected_branch_id":"hold","profiles":[{"embodiment_id":"canonical-si","device_frame":"canonical","vector_transform":[[1,0,0],[0,1,0],[0,0,1]]},{"embodiment_id":"yaw90-mounted-si","device_frame":"mount-yaw-plus-90","vector_transform":[[0,1,0],[-1,0,0],[0,0,1]]}],"mapping_policy":"same_proper_orthogonal_transform_per_dimensioned_three_vector","limit_policy":"preserve_euclidean_group_norm_limits","maximum_roundtrip_error":1e-12,"maximum_virtual_power_error_w":1e-12,"proposal_only":True,"authority":AUTHORITY}
 if q!=expected or q["selected_branch_id"]!=replan["replanned_branch_id"]:raise EmbodimentActionMappingError("mapping query differs")
 a=json.loads(action_path.read_text());rw,nf=a["actuators"];vectors=[rw["command"]["force_n"],rw["command"]["torque_n_m"]]+[nf["command"]["force_n_by_node"][n] for n in nf["node_ids"]];limits=[rw["force_limit_n"],rw["torque_limit_n_m"]]+[nf["per_node_force_limit_n"]]*3;units=["N","N m","N","N","N"];canonical_command=np.concatenate([np.array(x,float) for x in vectors]);canonical_velocity=np.array([(i-7)/13 for i in range(15)],float);records=[];max_rt=max_power=max_orth=max_det=0.
 for profile in q["profiles"]:
  R=np.array(profile["vector_transform"],float);orth=float(np.linalg.norm(R.T@R-np.eye(3)));det=abs(float(np.linalg.det(R))-1.);max_orth=max(max_orth,orth);max_det=max(max_det,det)
  if orth>1e-12 or det>1e-12:raise EmbodimentActionMappingError("profile transform is not proper orthogonal")
  M=np.kron(np.eye(5),R)
  for bid,scale in q["branch_scales"].items():
   c=scale*canonical_command;d=M@c;back=M.T@d;cv=canonical_velocity;dv=M@cv;rt=float(np.linalg.norm(back-c));power=abs(float(cv@c-dv@d));norms=[float(np.linalg.norm(d[3*i:3*i+3])) for i in range(5)];within=all(n<=limit+1e-12 for n,limit in zip(norms,limits));max_rt=max(max_rt,rt);max_power=max(max_power,power)
   if not within or rt>q["maximum_roundtrip_error"] or power>q["maximum_virtual_power_error_w"]:raise EmbodimentActionMappingError("mapping invariant differs")
   records.append({"embodiment_id":profile["embodiment_id"],"device_frame":profile["device_frame"],"branch_id":bid,"branch_scale":scale,"device_command":d.tolist(),"group_units":units,"group_norms":norms,"group_limits":limits,"within_limits":within,"roundtrip_error":rt,"virtual_power_error_w":power,"selected":bid==q["selected_branch_id"]})
 r={"schema":"worldmodel.canonical-to-embodiment-action-mapping.v1","status":"embodiment_mapping_and_limits_verified","gate_7_evidence_identity":GATE7,"fresh_state_replan_receipt_id":replan["fresh_state_replan_receipt_id"],"query_id":q["query_id"],"canonical_action_dimension":15,"three_vector_group_count":5,"embodiment_count":len(q["profiles"]),"branch_count":len(q["branch_scales"]),"mapped_record_count":len(records),"selected_branch_id":q["selected_branch_id"],"mapping_records":records,"maximum_roundtrip_error":max_rt,"maximum_virtual_power_error_w":max_power,"maximum_orthogonality_error":max_orth,"maximum_proper_determinant_error":max_det,"all_mappings_within_limits":all(x["within_limits"] for x in records),"units_preserved":True,"proposal_only":True,"action_dispatched":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};r["embodiment_action_mapping_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
