from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical

PREDECESSOR=("worldmodel.round649.packaging-regression-seal-evidence.v1","cf7849760ae120331058801b133162cc7789c96737355c8f8f75e9d1646a0068")
class MultibodyActuatorActionError(ValueError):pass
def _vec(v,n):return isinstance(v,list) and len(v)==n and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in v)
def _rotation(q):
 w,x,y,z=map(float,q);return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]],float)
def compile_multibody_actuator_action(predecessor_path:Path,scene_path:Path,action_path:Path)->dict[str,Any]:
 pred=json.loads(predecessor_path.read_text(encoding="utf-8"));u=dict(pred);stored=u.pop("evidence_identity",None)
 if (pred.get("schema"),stored)!=PREDECESSOR or pred.get("status")!="pass" or pred.get("seal_gate_closed") is not True or stored!=hashlib.sha256(canonical(u)).hexdigest() or pred.get("physical_execution_authorized") is not False:raise MultibodyActuatorActionError("Round 649 predecessor differs")
 scene=json.loads(scene_path.read_text(encoding="utf-8"));rigid=scene.get("bodies",[{},{}])[1]
 if scene.get("schema")!="worldmodel.dimensioned-multibody-contact-graph-scene.v1" or rigid.get("body_id")!="rigid:sphere" or scene.get("authority")!=AUTHORITY:raise MultibodyActuatorActionError("scene differs")
 a=json.loads(action_path.read_text(encoding="utf-8"));fields={"schema","action_id","predecessor_evidence_identity","state_coordinate_order","actuators","authority"}
 if not isinstance(a,dict) or set(a)!=fields or a["schema"]!="worldmodel.dimensioned-multibody-actuator-action.v1" or a["action_id"]!="round650-bounded-multibody-command" or a["predecessor_evidence_identity"]!=stored or a["authority"]!=AUTHORITY:raise MultibodyActuatorActionError("action boundary differs")
 expected=[f"n{i}:{axis}" for i in range(7) for axis in "xyz"]+[f"rigid:sphere:{v}" for v in ("tx","ty","tz","rx","ry","rz")]
 if a["state_coordinate_order"]!=expected or not isinstance(a["actuators"],list) or len(a["actuators"])!=2:raise MultibodyActuatorActionError("coordinate or actuator manifest differs")
 rw,nf=a["actuators"]
 if set(rw)!={"actuator_id","kind","body_id","frame","force_limit_n","torque_limit_n_m","command"} or (rw["actuator_id"],rw["kind"],rw["body_id"],rw["frame"])!=("rigid:sphere:wrench","body_wrench","rigid:sphere","body") or rw["force_limit_n"]!=50.0 or rw["torque_limit_n_m"]!=2.0 or set(rw["command"])!={"force_n","torque_n_m"}:raise MultibodyActuatorActionError("rigid actuator differs")
 force=rw["command"]["force_n"];torque=rw["command"]["torque_n_m"]
 if not _vec(force,3) or not _vec(torque,3) or np.linalg.norm(force)>rw["force_limit_n"] or np.linalg.norm(torque)>rw["torque_limit_n_m"]:raise MultibodyActuatorActionError("rigid command invalid")
 if set(nf)!={"actuator_id","kind","body_id","frame","node_ids","per_node_force_limit_n","command"} or (nf["actuator_id"],nf["kind"],nf["body_id"],nf["frame"])!=("deformable:chain:nodal-force","nodal_force","deformable:chain","world") or nf["node_ids"]!=["n0","n4","n6"] or nf["per_node_force_limit_n"]!=20.0 or set(nf["command"])!={"force_n_by_node"} or set(nf["command"]["force_n_by_node"])!=set(nf["node_ids"]):raise MultibodyActuatorActionError("nodal actuator differs")
 nodal=nf["command"]["force_n_by_node"]
 if any(not _vec(nodal[n],3) or np.linalg.norm(nodal[n])>20 for n in nf["node_ids"]):raise MultibodyActuatorActionError("nodal command invalid")
 R=_rotation(rigid["orientation_quaternion_wxyz"]);B=np.zeros((27,15));cmd=np.zeros(15)
 B[21:24,0:3]=R;B[24:27,3:6]=R;cmd[:3]=force;cmd[3:6]=torque
 for j,node in enumerate(nf["node_ids"]):
  i=int(node[1:]);B[3*i:3*i+3,6+3*j:9+3*j]=np.eye(3);cmd[6+3*j:9+3*j]=nodal[node]
 tau=B@cmd;qdot=np.array([(i-13)/17 for i in range(27)],float);port=B.T@qdot;power=float(qdot@tau);port_power=float(port@cmd)
 if abs(power-port_power)>1e-12:raise MultibodyActuatorActionError("power duality differs")
 receipt={"schema":"worldmodel.multibody-actuator-action-injection.v1","status":"dimensioned_action_injection_verified","predecessor_evidence_identity":stored,"action_id":a["action_id"],"state_dimension":27,"action_dimension":15,"actuator_ids":[x["actuator_id"] for x in a["actuators"]],"actuated_body_ids":[x["body_id"] for x in a["actuators"]],"injection_shape":[27,15],"injection_rank":int(np.linalg.matrix_rank(B)),"injection_nonzero_count":int(np.count_nonzero(B)),"generalized_force_n_and_n_m":tau.tolist(),"generalized_force_norm":float(np.linalg.norm(tau)),"generalized_power_w":power,"port_power_w":port_power,"power_duality_error_w":abs(power-port_power),"proper_frame_covariance_error":float(np.linalg.norm(R.T@R-np.eye(3))),"commands_within_limits":True,"action_applied_to_dynamics":False,"repository_fixture_only":True,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY}
 receipt["multibody_action_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
