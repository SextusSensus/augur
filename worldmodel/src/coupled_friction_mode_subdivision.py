from __future__ import annotations

import hashlib, json, math
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical
from src.validated_interval_dependency_kernel import Interval

GATE5_IDENTITY = "00205fabb74d43bf99fa8ee291e003e336266cb09f3c3a8ee3bc9a976db7fc91"


class CoupledFrictionModeSubdivisionError(ValueError): pass


def _load(path: Path) -> dict[str, Any]:
    value=json.loads(path.read_text())
    if not isinstance(value,dict): raise CoupledFrictionModeSubdivisionError("JSON root differs")
    return value


def _verified_gate5(path: Path) -> None:
    value=_load(path); unsigned=dict(value); stored=unsigned.pop("evidence_identity",None)
    if value.get("schema")!="worldmodel.round653.interbody-contact-guard-reset-evidence.v1" or value.get("gate")!=5 or value.get("status")!="pass" or value.get("checks_passed")!=16 or stored!=GATE5_IDENTITY or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("continuous_containment_claimed") is not False or value.get("physical_execution_authorized") is not False: raise CoupledFrictionModeSubdivisionError("Gate 5 evidence differs")


def _expected() -> dict[str,Any]:
    return {"schema":"worldmodel.coupled-friction-mode-subdivision-policy.v1","policy_id":"round653-two-contact-coupled-coulomb-subdivision","gate_5_evidence_identity":GATE5_IDENTITY,"normal_delassus":[[1.,.2],[.2,1.2]],"tangential_delassus":[[1.,.3],[.3,.9]],"nominal_incoming_normal_velocity_m_s":[-1.,-.8],"tangential_velocity_per_actuator_gain_m_s":[.44,.088],"friction_coefficients":[.5,.5],"uncertainty_axes":{"rigid_center_x_offset_m":[-2e-7,2e-7],"rigid_center_y_offset_m":[-2e-7,2e-7],"rigid_center_z_offset_m":[-5e-9,5e-9],"rigid_normal_velocity_offset_m_s":[-2e-4,2e-4],"actuator_gain":[.98,1.02]},"normal_uncertainty_scale":"one_plus_rigid_normal_velocity_offset_m_s","subdivision":"three_actuator_gain_slabs_with_closed_overlapping_boundaries","boundary_policy":"ambiguous_band_carries_stick_and_slide_candidates","modalities":{"image_input":False,"image_output":False,"video_input":False,"video_output":False},"authority":AUTHORITY}


def _scale(x:Interval,s:float)->Interval:return x.mul(Interval(s,s))


def compile_coupled_friction_mode_subdivision(gate5_path:Path,policy_path:Path)->dict[str,Any]:
    _verified_gate5(gate5_path);q=_load(policy_path)
    if q!=_expected():raise CoupledFrictionModeSubdivisionError("coupled friction policy differs")
    wn=q["normal_delassus"];wt=q["tangential_delassus"];detn=wn[0][0]*wn[1][1]-wn[0][1]*wn[1][0];dett=wt[0][0]*wt[1][1]-wt[0][1]*wt[1][0]
    if detn<=0 or dett<=0 or wn[0][1]==0 or wt[0][1]==0:raise CoupledFrictionModeSubdivisionError("operator not positive coupled")
    dv=Interval(*q["uncertainty_axes"]["rigid_normal_velocity_offset_m_s"]);alpha=dv.add(Interval(1.,1.));u0=_scale(alpha,-1.);u1=_scale(alpha,-.8)
    # lambda_n = -W_n^-1 u_n
    ln0=_scale(_scale(u0,wn[1][1]).sub(_scale(u1,wn[0][1])),-1./detn);ln1=_scale(_scale(u1,wn[0][0]).sub(_scale(u0,wn[1][0])),-1./detn)
    if ln0.lower<=0 or ln1.lower<=0:raise CoupledFrictionModeSubdivisionError("normal impulses not positive")
    gain=Interval(*q["uncertainty_axes"]["actuator_gain"]);ut0=_scale(gain,.44);ut1=_scale(gain,.088)
    # unconstrained sticking impulses
    lt0=_scale(_scale(ut0,wt[1][1]).sub(_scale(ut1,wt[0][1])),-1./dett);lt1=_scale(_scale(ut1,wt[0][0]).sub(_scale(ut0,wt[1][0])),-1./dett)
    base_ln0=(1.2-.16)/1.16;base_lt0=(.9*.44-.3*.088)/.81;threshold=.5*base_ln0/base_lt0;dv_bounds=q["uncertainty_axes"]["rigid_normal_velocity_offset_m_s"];lower_boundary=threshold*(1.+dv_bounds[0]);upper_boundary=threshold*(1.+dv_bounds[1]);g0,g1=q["uncertainty_axes"]["actuator_gain"]
    branches=[{"branch_id":"guaranteed-stick","actuator_gain_interval":[g0,lower_boundary],"admissible_modes":["stick"],"classification":"stick_certified"},{"branch_id":"boundary-ambiguous","actuator_gain_interval":[lower_boundary,upper_boundary],"admissible_modes":["stick","slide_contact_0"],"classification":"both_candidates_retained"},{"branch_id":"guaranteed-slide","actuator_gain_interval":[upper_boundary,g1],"admissible_modes":["slide_contact_0"],"classification":"slide_certified"}]
    limit0=_scale(ln0,.5);limit1=_scale(ln1,.5);slide_gain=Interval(upper_boundary,g1);slide_ut0=_scale(slide_gain,.44);slide_ut1=_scale(slide_gain,.088)
    slide_lt0=_scale(limit0,-1.);slide_lt1=_scale(slide_ut1.add(_scale(slide_lt0,wt[1][0])),-1./wt[1][1]);residual_gain_coefficient=.44-wt[0][1]*.088/wt[1][1];residual_normal_coefficient=.5*base_ln0*(wt[0][0]-wt[0][1]*wt[1][0]/wt[1][1]);slide_residual0=_scale(slide_gain,residual_gain_coefficient).sub(_scale(alpha,residual_normal_coefficient))
    if max(abs(slide_lt1.lower),abs(slide_lt1.upper))>limit1.lower or slide_residual0.lower < -1e-14:raise CoupledFrictionModeSubdivisionError("slide candidate invalid")
    result={"schema":"worldmodel.coupled-friction-mode-subdivision-certificate.v1","status":"coupled_mode_union_certified","gate_5_evidence_identity":GATE5_IDENTITY,"policy_id":q["policy_id"],"uncertainty_dimension":5,"named_symbols_preserved":sorted(q["uncertainty_axes"]),"normal_operator_determinant":detn,"tangential_operator_determinant":dett,"cross_contact_coupling_present":True,"normal_impulse_intervals_n_s":[ln0.as_list(),ln1.as_list()],"unconstrained_stick_tangent_impulse_intervals_n_s":[lt0.as_list(),lt1.as_list()],"friction_limit_intervals_n_s":[limit0.as_list(),limit1.as_list()],"stick_slide_threshold_nominal_gain":threshold,"stick_slide_threshold_gain_interval":[lower_boundary,upper_boundary],"subdivision_branches":branches,"branch_count":3,"closed_boundary_overlap":True,"child_union_covers_parent":branches[0]["actuator_gain_interval"][0]==g0 and branches[-1]["actuator_gain_interval"][1]==g1 and branches[0]["actuator_gain_interval"][1]==branches[1]["actuator_gain_interval"][0] and branches[1]["actuator_gain_interval"][1]==branches[2]["actuator_gain_interval"][0],"ambiguous_cells_retain_all_admissible_modes":True,"slide_contact_0_candidate":{"tangent_impulse_intervals_n_s":[slide_lt0.as_list(),slide_lt1.as_list()],"contact_0_residual_tangent_velocity_interval_m_s":slide_residual0.as_list(),"contact_1_sticking_velocity_target_m_s":[0.,0.],"contact_1_friction_limit_satisfied":True},"coupled_contact_mode_subdivision_executed":True,"full_multidepth_reachability_executed":False,"continuous_hybrid_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["coupled_friction_mode_subdivision_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
