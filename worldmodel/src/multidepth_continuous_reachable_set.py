from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
from src.validated_interval_dependency_kernel import Interval
GATE7_IDENTITY="0b4a4c9ab55d7038b13b13abe23d5a364e1f88c626df37e36ad7f87018315eb1"
class MultidepthContinuousReachableSetError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise MultidepthContinuousReachableSetError("JSON root differs")
 return v
def _verify(p:Path)->dict[str,Any]:
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round653.adaptive-hybrid-cell-subdivision-evidence.v1" or v.get("gate")!=7 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=GATE7_IDENTITY or stored!=hashlib.sha256(canonical(u)).hexdigest() or not v.get("every_terminal_cell_certified") or v.get("physical_execution_authorized") is not False:raise MultidepthContinuousReachableSetError("Gate 7 evidence differs")
 return v
def _expected():return {"schema":"worldmodel.multidepth-reachable-set-policy.v1","policy_id":"round653-three-step-coupled-contact-terminal-bounds","gate_7_evidence_identity":GATE7_IDENTITY,"horizon_steps":3,"step_duration_s":.01,"effective_tangential_mass_kg":1.2,"initial_tangential_velocity_per_gain_m_s":.44,"kinetic_friction_deceleration_m_s2":2.,"stick_transition":"instantaneous_zero_tangential_velocity_then_persistent_contact","slide_transition":"constant_deceleration_without_stop_over_frozen_horizon","contact_gap_m":0.,"terminal_constraints":{"absolute_contact_gap_max_m":1e-12,"stick_absolute_velocity_max_m_s":1e-12,"slide_velocity_lower_m_s":.35,"slide_velocity_upper_m_s":.5,"absolute_slip_distance_max_m":.02,"kinetic_energy_min_j":0.},"branch_policy":"one_path_per_gate7_leaf_admissible_mode","unresolved_or_missing_path":"abstain","modalities":{"image_input":False,"image_output":False,"video_input":False,"video_output":False},"authority":AUTHORITY}
def _scale(x:Interval,s:float):return x.mul(Interval(s,s))
def compile_multidepth_continuous_reachable_set(gate7_path:Path,gate7_certificate_path:Path,policy_path:Path)->dict[str,Any]:
 evidence=_verify(gate7_path);partition=_load(gate7_certificate_path);q=_load(policy_path)
 if q!=_expected():raise MultidepthContinuousReachableSetError("multidepth policy differs")
 if partition.get("schema")!="worldmodel.adaptive-hybrid-cell-subdivision-certificate.v1" or partition.get("adaptive_hybrid_cell_subdivision_receipt_id")!=evidence.get("adaptive_hybrid_cell_subdivision_receipt_id") or not partition.get("every_terminal_cell_certified") or partition.get("abstention_required"):raise MultidepthContinuousReachableSetError("Gate 7 partition differs")
 h=q["step_duration_s"];steps=q["horizon_steps"];mass=q["effective_tangential_mass_kg"];decel=q["kinetic_friction_deceleration_m_s2"];constraints=q["terminal_constraints"];paths=[]
 for cell in partition["terminal_cells"]:
  gain=Interval(*cell["bounds"]["actuator_gain"]);initial_v=_scale(gain,q["initial_tangential_velocity_per_gain_m_s"])
  for mode in cell["admissible_modes"]:
   v=initial_v;slip=Interval(0.,0.);states=[]
   initial_energy=_scale(initial_v.square(),.5*mass)
   for depth in range(1,steps+1):
    if mode=="stick":vnext=Interval(0.,0.);increment=Interval(0.,0.)
    elif mode=="slide_contact_0":
     decrement=decel*h;vnext=v.sub(Interval(decrement,decrement));increment=_scale(v,h).sub(Interval(.5*decel*h*h,.5*decel*h*h))
     if vnext.lower<=0:raise MultidepthContinuousReachableSetError("slide stops inside frozen horizon")
    else:raise MultidepthContinuousReachableSetError("unknown terminal mode")
    slip=slip.add(increment);raw_energy=_scale(vnext.square(),.5*mass);energy=Interval(max(0.,raw_energy.lower),raw_energy.upper);dissipated=initial_energy.sub(energy);states.append({"depth":depth,"contact_gap_interval_m":[0.,0.],"tangential_velocity_interval_m_s":vnext.as_list(),"slip_distance_interval_m":slip.as_list(),"kinetic_energy_interval_j":energy.as_list(),"cumulative_dissipated_energy_interval_j":dissipated.as_list()});v=vnext
   terminal=states[-1];ok=abs(terminal["contact_gap_interval_m"][0])<=constraints["absolute_contact_gap_max_m"] and max(abs(x) for x in terminal["slip_distance_interval_m"])<=constraints["absolute_slip_distance_max_m"] and terminal["kinetic_energy_interval_j"][0]>=constraints["kinetic_energy_min_j"]
   if mode=="stick":ok=ok and max(abs(x) for x in terminal["tangential_velocity_interval_m_s"])<=constraints["stick_absolute_velocity_max_m_s"]
   else:ok=ok and terminal["tangential_velocity_interval_m_s"][0]>=constraints["slide_velocity_lower_m_s"] and terminal["tangential_velocity_interval_m_s"][1]<=constraints["slide_velocity_upper_m_s"]
   paths.append({"path_id":cell["cell_id"]+":"+mode,"source_cell_id":cell["cell_id"],"source_depth":cell["depth"],"mode":mode,"source_bounds":cell["bounds"],"states":states,"terminal_constraints_satisfied":ok})
 expected=sum(len(x["admissible_modes"]) for x in partition["terminal_cells"]);all_ok=len(paths)==expected and all(x["terminal_constraints_satisfied"] for x in paths);result={"schema":"worldmodel.multidepth-continuous-reachable-set-certificate.v1","status":"bounded_multidepth_reachable_set_certified" if all_ok else "abstain","gate_7_evidence_identity":GATE7_IDENTITY,"gate_7_partition_receipt_id":partition["adaptive_hybrid_cell_subdivision_receipt_id"],"policy_id":q["policy_id"],"uncertainty_dimension":5,"source_leaf_count":len(partition["terminal_cells"]),"expected_reachable_path_count":expected,"reachable_path_count":len(paths),"horizon_steps":steps,"reachable_paths":paths,"every_source_cell_mode_has_path":len(paths)==expected,"every_path_has_complete_depth":all(len(x["states"])==steps for x in paths),"terminal_constraints_certified":all_ok,"missing_or_failed_paths_force_abstention":True,"abstention_required":not all_ok,"multi_depth_reachable_set_propagation_executed":True,"bounded_fixture_continuous_hybrid_reachability_executed":True,"continuous_hybrid_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["multidepth_continuous_reachable_set_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
