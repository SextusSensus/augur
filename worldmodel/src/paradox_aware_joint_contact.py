"""Fail-closed joint contact wrapper with one-contact algebraic diagnosis."""
from __future__ import annotations
from .joint_implicit_elastoplastic_contact import step_joint_implicit_elastoplastic_contact
from .single_contact_regime_audit import audit_single_contact_spatial


def step_paradox_aware_joint_contact(bodies,masses,body_inertias,external_forces_world,
        external_torques_body,contacts,gaps,previous_elastoplastic,stiffness,friction,dt,
        mode_budget=32,tolerance=1e-10,certificate_tolerance=2e-7,max_nonlinear_evaluations=4000):
    result=step_joint_implicit_elastoplastic_contact(bodies,masses,body_inertias,
            external_forces_world,external_torques_body,contacts,gaps,previous_elastoplastic,
            stiffness,friction,dt,mode_budget,tolerance,certificate_tolerance,max_nonlinear_evaluations)
    result=dict(result); result["schema_version"]="worldmodel-paradox-aware-joint-contact/1.0"
    if result.get("next_bodies") is not None:
        result["status"]="accepted_paradox_aware_joint_step"; result["abstention_classification"]=None
        return result
    if not isinstance(contacts,list) or len(contacts)!=1:
        result["status"]="abstained_unclassified_multicontact_joint"; result["abstention_classification"]="outside_single_contact_scope"
        return result
    audit=audit_single_contact_spatial(bodies,masses,body_inertias,external_forces_world,
            external_torques_body,contacts,gaps,previous_elastoplastic,stiffness,friction,dt,
            min(mode_budget,2),max(tolerance,1e-9))
    result["regime_audit"]=audit
    if audit["status"]=="certified_no_classical_regime":
        result["status"]="abstained_classical_friction_inconsistency"
        result["abstention_classification"]="complete_single_contact_regime_enumeration_found_none"
    elif audit["status"]=="supported_regimes":
        result["status"]="abstained_numerical_joint_search"
        result["abstention_classification"]="algebraic_regime_exists_but_production_solver_abstained"
    else:
        result["status"]="abstained_unclassified_normal_reference"
        result["abstention_classification"]="normal_reference_unavailable"
    return result
