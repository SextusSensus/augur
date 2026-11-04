"""Deterministic fail-closed routing between bounded and scalable contact solvers."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .joint_implicit_elastoplastic_contact import step_joint_implicit_elastoplastic_contact
from .non_enumerative_spatial_contact import step_non_enumerative_spatial_contact

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _abstain(status,n,attempted,details=None):return{"schema_version":"worldmodel-certified-contact-solver-router/1.0","status":status,"next_bodies":None,"next_elastoplastic":None,"normal_impulses":None,"selected_solver":None,"attempted_solvers":attempted,"contact_count":n,"routing_details":details,"authority":_authority()}

def step_certified_routed_contact(bodies,masses,body_inertias,external_forces_world,
        external_torques_body,contacts,gaps,previous_elastoplastic,stiffness,friction,dt,
        crosscheck_limit=3,bounded_contact_limit=5,crosscheck_tolerance=2e-6,
        certificate_tolerance=2e-7,bounded_max_nonlinear_evaluations=4000,
        scalable_max_nonlinear_evaluations=3000,bounded_mode_budget=None):
    n=len(contacts)if isinstance(contacts,list)else 0
    if not isinstance(crosscheck_limit,int)or isinstance(crosscheck_limit,bool)or not isinstance(bounded_contact_limit,int)or isinstance(bounded_contact_limit,bool)or crosscheck_limit<0 or bounded_contact_limit<max(1,crosscheck_limit)or crosscheck_tolerance<=0:raise ContractValidationError("contact router policy differs")
    if bounded_mode_budget is not None and (not isinstance(bounded_mode_budget,int)or isinstance(bounded_mode_budget,bool)or bounded_mode_budget<=0):raise ContractValidationError("contact router mode budget differs")
    args=(bodies,masses,body_inertias,external_forces_world,external_torques_body,contacts,gaps,previous_elastoplastic,stiffness,friction,dt)
    def bounded():return step_joint_implicit_elastoplastic_contact(*args,mode_budget=(1<<n)if bounded_mode_budget is None else bounded_mode_budget,certificate_tolerance=certificate_tolerance,max_nonlinear_evaluations=bounded_max_nonlinear_evaluations)
    def scalable():return step_non_enumerative_spatial_contact(*args,certificate_tolerance=certificate_tolerance,max_nonlinear_evaluations=scalable_max_nonlinear_evaluations)
    if n<=crosscheck_limit:
        a=bounded();b=scalable();attempted=["bounded_joint","non_enumerative_spatial"]
        if a.get("normal_impulses")is None or b.get("normal_impulses")is None:return _abstain("abstained_crosscheck_unavailable",n,attempted,{"bounded_status":a["status"],"non_enumerative_status":b["status"]})
        errors={"velocity":float(np.max(np.abs(a["next_generalized_velocity"]-b["next_generalized_velocity"]))),"normal_impulse":float(np.max(np.abs(a["normal_impulses"]-b["normal_impulses"]))),"traction":float(np.max(np.abs(a["contact_tractions_world"]-b["contact_tractions_world"])))};maximum=max(errors.values())
        if maximum>crosscheck_tolerance:return _abstain("abstained_crosscheck_disagreement",n,attempted,{"errors":errors,"maximum_error":maximum,"tolerance":crosscheck_tolerance})
        selected=dict(a);selected.update({"schema_version":"worldmodel-certified-contact-solver-router/1.0","status":"accepted_crosschecked_bounded_contact_step","selected_solver":"bounded_joint","attempted_solvers":attempted,"contact_count":n,"routing_details":{"branch":"crosscheck","errors":errors,"maximum_error":maximum,"tolerance":crosscheck_tolerance}});return selected
    if n<=bounded_contact_limit:
        a=bounded();attempted=["bounded_joint"]
        if a.get("normal_impulses")is not None:
            selected=dict(a);selected.update({"schema_version":"worldmodel-certified-contact-solver-router/1.0","status":"accepted_bounded_primary_contact_step","selected_solver":"bounded_joint","attempted_solvers":attempted,"contact_count":n,"routing_details":{"branch":"bounded_primary"}});return selected
        b=scalable();attempted.append("non_enumerative_spatial")
        if b.get("normal_impulses")is None:return _abstain("abstained_bounded_and_scalable",n,attempted,{"bounded_status":a["status"],"non_enumerative_status":b["status"]})
        selected=dict(b);selected.update({"schema_version":"worldmodel-certified-contact-solver-router/1.0","status":"accepted_non_enumerative_fallback_contact_step","selected_solver":"non_enumerative_spatial","attempted_solvers":attempted,"contact_count":n,"routing_details":{"branch":"bounded_fallback","bounded_status":a["status"]}});return selected
    b=scalable();attempted=["non_enumerative_spatial"]
    if b.get("normal_impulses")is None:return _abstain("abstained_non_enumerative_large_contact",n,attempted,{"non_enumerative_status":b["status"]})
    selected=dict(b);selected.update({"schema_version":"worldmodel-certified-contact-solver-router/1.0","status":"accepted_non_enumerative_large_contact_step","selected_solver":"non_enumerative_spatial","attempted_solvers":attempted,"contact_count":n,"routing_details":{"branch":"non_enumerative_large"}});return selected

__all__=["step_certified_routed_contact"]
