from __future__ import annotations
import hashlib,itertools,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.conforming_tetrahedral_mesh_contract import AUTHORITY,canonical
from src.global_tetrahedral_mechanics_assembly import compile_global_tetrahedral_assembly
from src.sparse_global_mechanics_operator import SparseGlobalOperatorError,compile_sparse_global_mechanics_operator

GATE4_EVIDENCE="60c83599f309ca7b6038c68f0536548eb852e73e58b488dc9f4a856af60b879d"
class MonolithicConstraintError(ValueError):pass
def _evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round646.sparse-global-mechanics-operator-evidence.v1" or value.get("gate")!=4 or value.get("status")!="pass" or stored!=GATE4_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise MonolithicConstraintError("Gate 4 evidence differs")
 return value
def _dense(csr:dict[str,Any])->np.ndarray:
 out=np.zeros(csr["shape"])
 for i in range(csr["shape"][0]):
  for k in range(csr["row_ptr"][i],csr["row_ptr"][i+1]):out[i,csr["column_indices"][k]]=csr["values"][k]
 return out
def _finite(value:Any,label:str)->float:
 if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value):raise MonolithicConstraintError(label+" differs")
 return float(value)
def _vec3(value:Any,label:str)->np.ndarray:
 if not isinstance(value,list) or len(value)!=3:return (_ for _ in ()).throw(MonolithicConstraintError(label+" differs"))
 return np.asarray([_finite(x,label) for x in value],dtype=np.float64)
def _solve(m:np.ndarray,vstar:np.ndarray,a:np.ndarray,b:np.ndarray,n:np.ndarray,lower:np.ndarray,tol:float,rank_tol:float)->tuple[dict[str,Any],list[dict[str,Any]]]:
 minv=np.linalg.inv(m);candidates=[];feasible=[];contacts=len(n)
 for mask in range(1<<contacts):
  active=[i for i in range(contacts) if mask&(1<<i)];c=np.vstack((a,n[active])) if active else a.copy();d=np.concatenate((b,lower[active])) if active else b.copy()
  schur=c@minv@c.T
  if np.linalg.matrix_rank(schur,tol=rank_tol)<len(d):
   candidates.append({"active_contact_indices":active,"status":"rank_deficient"});continue
  y=np.linalg.solve(schur,c@vstar-d);v=vstar-minv@c.T@y;eq_res=float(np.max(np.abs(a@v-b))) if len(a) else 0.;slack=n@v-lower;normal_impulse=np.zeros(contacts)
  if active:normal_impulse[active]=-y[len(b):]
  dual_min=float(np.min(normal_impulse[active])) if active else 0.;comp=float(np.max(np.abs(normal_impulse*slack))) if contacts else 0.;station=m@(v-vstar)+a.T@y[:len(b)]-n.T@normal_impulse;station_norm=float(np.linalg.norm(station));objective=.5*float((v-vstar)@m@(v-vstar));valid=eq_res<=tol and float(np.min(slack))>=-tol and dual_min>=-tol and comp<=tol and station_norm<=tol*max(1.,float(np.linalg.norm(m@vstar)))
  summary={"active_contact_indices":active,"status":"feasible" if valid else "infeasible","objective_impulse_energy_j":objective,"minimum_contact_slack_m_s":float(np.min(slack)),"minimum_active_normal_impulse_n_s":dual_min,"equality_residual_m_s":eq_res,"complementarity_residual_n_m":comp,"stationarity_residual_n_s":station_norm}
  candidates.append(summary)
  if valid:feasible.append({"summary":summary,"velocity":v,"equality_multiplier":y[:len(b)],"normal_impulse":normal_impulse,"slack":slack,"stationarity":station})
 if not feasible:raise MonolithicConstraintError("no feasible monolithic active set")
 feasible.sort(key=lambda x:(x["summary"]["objective_impulse_energy_j"],x["summary"]["active_contact_indices"]));best=feasible[0]
 if len(feasible)>1 and abs(feasible[1]["summary"]["objective_impulse_energy_j"]-best["summary"]["objective_impulse_energy_j"])<=tol:raise MonolithicConstraintError("monolithic solution is not unique")
 return best,candidates

def compile_monolithic_equality_contact_solve(gate1_path:Path,gate3_path:Path,gate4_path:Path,mesh_path:Path,rest_request_path:Path,request_path:Path)->dict[str,Any]:
 gate4=_evidence(gate4_path)
 try:sparse=compile_sparse_global_mechanics_operator(gate1_path,gate3_path,mesh_path,rest_request_path)
 except (SparseGlobalOperatorError,OSError,ValueError) as exc:raise MonolithicConstraintError(str(exc)) from exc
 rest_value=json.loads(rest_request_path.read_text(encoding="utf-8"));rest_assembly=compile_global_tetrahedral_assembly(gate1_path,mesh_path,rest_request_path);rest_assembly["request_sha256"]=hashlib.sha256(canonical(rest_value)).hexdigest();rest_assembly.pop("global_assembly_receipt_id",None);rest_assembly["global_assembly_receipt_id"]=hashlib.sha256(canonical(rest_assembly)).hexdigest();sparse["rest_assembly_receipt_id"]=rest_assembly["global_assembly_receipt_id"];sparse.pop("sparse_operator_receipt_id",None);sparse["sparse_operator_receipt_id"]=hashlib.sha256(canonical(sparse)).hexdigest()
 if sparse["sparse_operator_receipt_id"]!=gate4.get("sparse_operator_receipt_id"):raise MonolithicConstraintError("Gate 4 sparse lineage differs")
 raw=request_path.read_bytes();request=json.loads(raw);required={"schema","request_id","gate4_evidence_identity","time_step_s","predicted_velocity_m_s","equalities","contacts","solver","authority"}
 if not isinstance(request,dict) or set(request)!=required or request["schema"]!="worldmodel.monolithic-equality-unilateral-contact-request.v1" or request["request_id"]!="round646-coupled-equality-contact" or request["gate4_evidence_identity"]!=GATE4_EVIDENCE or request["authority"]!=AUTHORITY:raise MonolithicConstraintError("monolithic request differs")
 dt=_finite(request["time_step_s"],"time step")
 if dt<=0:raise MonolithicConstraintError("time step differs")
 solver=request["solver"]
 if not isinstance(solver,dict) or set(solver)!={"method","feasibility_tolerance","rank_tolerance"} or solver["method"]!="complete_active_set_enumeration":raise MonolithicConstraintError("solver differs")
 tol=_finite(solver["feasibility_tolerance"],"feasibility tolerance");rank_tol=_finite(solver["rank_tolerance"],"rank tolerance")
 if not 0<tol<=1e-6 or not 0<rank_tol<=tol:raise MonolithicConstraintError("solver tolerance differs")
 nodes=sparse["node_ids"];node_index={n:i for i,n in enumerate(nodes)};pred=request["predicted_velocity_m_s"]
 if not isinstance(pred,dict) or list(pred)!=nodes:raise MonolithicConstraintError("predicted velocity order differs")
 vstar=np.concatenate([_vec3(pred[n],"predicted velocity") for n in nodes]);axis={"x":0,"y":1,"z":2};equalities=request["equalities"]
 if not isinstance(equalities,list) or not equalities:raise MonolithicConstraintError("equalities differ")
 rows=[];b=[];eq_ids=[]
 for equality in equalities:
  if not isinstance(equality,dict) or set(equality)!={"constraint_id","terms","rhs_m_s"} or not isinstance(equality["constraint_id"],str) or not equality["constraint_id"] or equality["constraint_id"] in eq_ids or not isinstance(equality["terms"],list) or not equality["terms"]:raise MonolithicConstraintError("equality differs")
  row=np.zeros(len(vstar));used=set()
  for term in equality["terms"]:
   if not isinstance(term,dict) or set(term)!={"node_id","axis","coefficient"} or term["node_id"] not in node_index or term["axis"] not in axis or (term["node_id"],term["axis"]) in used:raise MonolithicConstraintError("equality term differs")
   used.add((term["node_id"],term["axis"]));coefficient=_finite(term["coefficient"],"coefficient")
   if coefficient==0:raise MonolithicConstraintError("coefficient differs")
   row[3*node_index[term["node_id"]]+axis[term["axis"]]]=coefficient
  rows.append(row);b.append(_finite(equality["rhs_m_s"],"equality rhs"));eq_ids.append(equality["constraint_id"])
 a=np.asarray(rows);b=np.asarray(b);contacts=request["contacts"]
 if not isinstance(contacts,list) or not contacts or len(contacts)>12:raise MonolithicConstraintError("contacts differ")
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));position={n["node_id"]:np.asarray(n["reference_position_m"],dtype=np.float64) for n in mesh["nodes"]};nrows=[];lower=[];contact_ids=[];gaps=[]
 for contact in contacts:
  if not isinstance(contact,dict) or set(contact)!={"contact_id","node_id","plane_point_m","normal"} or not isinstance(contact["contact_id"],str) or not contact["contact_id"] or contact["contact_id"] in contact_ids or contact["node_id"] not in node_index:raise MonolithicConstraintError("contact differs")
  normal=_vec3(contact["normal"],"normal");norm=float(np.linalg.norm(normal))
  if abs(norm-1.)>1e-12:raise MonolithicConstraintError("normal differs")
  plane=_vec3(contact["plane_point_m"],"plane point");gap=float(normal@(position[contact["node_id"]]-plane))
  if gap< -tol:raise MonolithicConstraintError("initial penetration differs")
  row=np.zeros(len(vstar));row[3*node_index[contact["node_id"]]:3*node_index[contact["node_id"]]+3]=normal;nrows.append(row);lower.append(-gap/dt);gaps.append(gap);contact_ids.append(contact["contact_id"])
 n=np.asarray(nrows);lower=np.asarray(lower);m=_dense(sparse["lumped_mass_csr"]);best,candidates=_solve(m,vstar,a,b,n,lower,tol,rank_tol);v=best["velocity"];impulse=best["normal_impulse"];eq_multiplier=best["equality_multiplier"];slack=best["slack"]
 delta_momentum=m@(v-vstar);contact_generalized=n.T@impulse;equality_generalized=-a.T@eq_multiplier;balance=float(np.linalg.norm(delta_momentum-contact_generalized-equality_generalized));initial_ke=.5*float(vstar@m@vstar);final_ke=.5*float(v@m@v);projection_loss=initial_ke-final_ke
 # Coordinate covariance: rotate every node vector and every constraint row in one block transformation.
 theta=.41;q=np.asarray([[math.cos(theta),-math.sin(theta),0.],[math.sin(theta),math.cos(theta),0.],[0.,0.,1.]]);block=np.kron(np.eye(len(nodes)),q);mr=block@m@block.T;vr=block@vstar;ar=a@block.T;nr=n@block.T;br=b.copy();lr=lower.copy();rotated,_=_solve(mr,vr,ar,br,nr,lr,tol,rank_tol);rotation_error=float(np.max(np.abs(rotated["velocity"]-block@v)))
 permutation=list(reversed(range(len(nodes))));dofs=[3*i+j for i in permutation for j in range(3)];p=np.eye(len(vstar))[dofs];permuted,_=_solve(p@m@p.T,p@vstar,a@p.T,b,n@p.T,lower,tol,rank_tol);permutation_error=float(np.max(np.abs(permuted["velocity"]-p@v)))
 scale=max(1.,float(np.linalg.norm(delta_momentum)))
 if balance>tol*scale or best["summary"]["equality_residual_m_s"]>tol or best["summary"]["minimum_contact_slack_m_s"]< -tol or best["summary"]["complementarity_residual_n_m"]>tol or best["summary"]["stationarity_residual_n_s"]>tol*scale or projection_loss< -tol or rotation_error>tol or permutation_error>tol:raise MonolithicConstraintError("monolithic certificate differs")
 velocity={node:v[3*i:3*i+3].tolist() for i,node in enumerate(nodes)};normal_impulses={cid:float(impulse[i]) for i,cid in enumerate(contact_ids)};contact_slacks={cid:float(slack[i]) for i,cid in enumerate(contact_ids)};equality_multipliers={cid:float(eq_multiplier[i]) for i,cid in enumerate(eq_ids)}
 out={"schema":"worldmodel.monolithic-equality-unilateral-contact-receipt.v1","status":"unique_monolithic_equality_contact_solution_verified","gate4_evidence_identity":GATE4_EVIDENCE,"sparse_operator_receipt_id":sparse["sparse_operator_receipt_id"],"request_id":request["request_id"],"request_sha256":hashlib.sha256(raw).hexdigest(),"node_ids":nodes,"equality_constraint_ids":eq_ids,"contact_ids":contact_ids,"contact_initial_gaps_m":gaps,"contact_velocity_lower_bounds_m_s":lower.tolist(),"candidate_active_sets_evaluated":len(candidates),"candidate_summaries":candidates,"selected_active_contact_ids":[contact_ids[i] for i in best["summary"]["active_contact_indices"]],"solved_velocity_m_s":velocity,"equality_multipliers_n_s":equality_multipliers,"normal_impulses_n_s":normal_impulses,"contact_slacks_m_s":contact_slacks,"equality_residual_m_s":best["summary"]["equality_residual_m_s"],"minimum_contact_slack_m_s":best["summary"]["minimum_contact_slack_m_s"],"complementarity_residual_n_m":best["summary"]["complementarity_residual_n_m"],"stationarity_residual_n_s":best["summary"]["stationarity_residual_n_s"],"momentum_impulse_balance_residual_n_s":balance,"initial_kinetic_energy_j":initial_ke,"final_kinetic_energy_j":final_ke,"projection_energy_loss_j":projection_loss,"rotation_covariance_max_error_m_s":rotation_error,"node_permutation_covariance_max_error_m_s":permutation_error,"primal_feasibility_verified":True,"dual_feasibility_verified":True,"complementarity_verified":True,"stationarity_verified":True,"monolithic_solve_verified":True,"repository_fixture_only":True,"authority":AUTHORITY,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["monolithic_solve_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
