"""Atomic composition of structured contact tracking and certified temporal physics."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .structured_contact_tracker import initialize_structured_contact_tracker,update_structured_contact_tracker
from .temporal_contact_world import initialize_temporal_contact_world,step_temporal_contact_world

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def initialize_observed_temporal_world(bodies):return{"schema_version":"worldmodel-observed-temporal-world/1.0","status":"initialized_observed_temporal_world","step":0,"tracker":initialize_structured_contact_tracker(),"temporal_world":initialize_temporal_contact_world(bodies),"authority":_authority()}
def _abstain(status,tracking=None,transition=None,details=None):return{"schema_version":"worldmodel-observed-temporal-transition/1.0","status":status,"next_observed_world":None,"tracking_result":tracking,"temporal_transition":transition,"details":details,"authority":_authority()}

def step_observed_temporal_world(previous,masses,body_inertias,external_forces_world,
        external_torques_body,detections,dt,stiffness,friction,
        maximum_position_std=.02,maximum_normal_std_radians=.05,maximum_gap_std=.01,
        tracker_policy=None,router_policy=None):
 if previous.get("schema_version")!="worldmodel-observed-temporal-world/1.0":raise ContractValidationError("observed temporal world differs")
 if not np.isscalar(stiffness)or not np.isscalar(friction)or float(stiffness)<=0 or float(friction)<0:raise ContractValidationError("observed material policy differs")
 tracker_policy={}if tracker_policy is None else dict(tracker_policy);router_policy={}if router_policy is None else dict(router_policy);world=previous["temporal_world"];tracking=update_structured_contact_tracker(previous["tracker"],world["bodies"],detections,**tracker_policy)
 if tracking["status"]=="partial_ambiguous_observation":return _abstain("abstained_observation_ambiguity",tracking,details={"ambiguous_observation_ids":tracking["ambiguous_observation_ids"]})
 contacts=tracking["contacts"]
 excessive=[c["contact_id"]for c in contacts if c["position_std"]>maximum_position_std or c["normal_std_radians"]>maximum_normal_std_radians or c["gap_std"]>maximum_gap_std]
 if excessive:return _abstain("abstained_observation_uncertainty",tracking,details={"excessive_uncertainty_track_ids":tuple(excessive)})
 physics_contacts=[{k:c[k]for k in("contact_id","body_a","body_b","point_world","normal_b_to_a")}for c in contacts];gaps=np.asarray([c["gap"]for c in contacts]);k=np.full(len(contacts),float(stiffness));mu=np.full(len(contacts),float(friction));transition=step_temporal_contact_world(world,masses,body_inertias,external_forces_world,external_torques_body,physics_contacts,gaps,k,mu,dt,**router_policy)
 if transition["next_world"]is None:return _abstain("abstained_observed_physics",tracking,transition,details={"temporal_status":transition["status"]})
 next_state={"schema_version":"worldmodel-observed-temporal-world/1.0","status":"advanced_observed_temporal_world","step":previous["step"]+1,"tracker":tracking["next_tracker"],"temporal_world":transition["next_world"],"authority":_authority()}
 return{"schema_version":"worldmodel-observed-temporal-transition/1.0","status":"accepted_observed_temporal_transition","next_observed_world":next_state,"tracking_result":tracking,"temporal_transition":transition,"details":{"material_stiffness":float(stiffness),"material_friction":float(friction),"contact_count":len(contacts)},"authority":_authority()}

__all__=["initialize_observed_temporal_world","step_observed_temporal_world"]
