"""Atomic calibrated-sensor-to-certified-temporal-world composition."""
from __future__ import annotations
from .calibrated_contact_sensor_adapter import adapt_calibrated_contact_measurements
from .contracts import ContractValidationError
from .observed_temporal_world import initialize_observed_temporal_world,step_observed_temporal_world

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def initialize_sensor_driven_physical_world(bodies):return{"schema_version":"worldmodel-sensor-driven-physical-world/1.0","status":"initialized_sensor_driven_physical_world","step":0,"observed_world":initialize_observed_temporal_world(bodies),"authority":_authority()}
def _abstain(status,sensor=None,observed=None,details=None):return{"schema_version":"worldmodel-sensor-driven-transition/1.0","status":status,"next_sensor_world":None,"sensor_result":sensor,"observed_transition":observed,"details":details,"authority":_authority()}

def step_sensor_driven_physical_world(previous,masses,body_inertias,external_forces_world,
        external_torques_body,frame_id,frame_time,measurements,dt,stiffness,friction,
        clock_tolerance=.003,sensor_policy=None,observation_policy=None):
 if previous.get("schema_version")!="worldmodel-sensor-driven-physical-world/1.0":raise ContractValidationError("sensor-driven world differs")
 temporal=previous["observed_world"]["temporal_world"];expected=temporal["time"]+dt
 if abs(float(frame_time)-expected)>clock_tolerance:return _abstain("abstained_sensor_frame_clock",details={"frame_time":float(frame_time),"expected_time":float(expected),"clock_tolerance":float(clock_tolerance)})
 sensor_policy={}if sensor_policy is None else dict(sensor_policy);observation_policy={}if observation_policy is None else dict(observation_policy);sensor=adapt_calibrated_contact_measurements(frame_id,frame_time,measurements,**sensor_policy)
 if sensor["conflicts"]:return _abstain("abstained_sensor_conflict",sensor,details={"conflicts":sensor["conflicts"]})
 if measurements and not sensor["detections"]:return _abstain("abstained_sensor_evidence_unavailable",sensor,details={"rejected_measurements":sensor["rejected_measurements"]})
 observed=step_observed_temporal_world(previous["observed_world"],masses,body_inertias,external_forces_world,external_torques_body,sensor["detections"],dt,stiffness,friction,**observation_policy)
 if observed["next_observed_world"]is None:return _abstain("abstained_sensor_driven_observed_world",sensor,observed,details={"observed_status":observed["status"]})
 state={"schema_version":"worldmodel-sensor-driven-physical-world/1.0","status":"advanced_sensor_driven_physical_world","step":previous["step"]+1,"observed_world":observed["next_observed_world"],"authority":_authority()}
 return{"schema_version":"worldmodel-sensor-driven-transition/1.0","status":"accepted_sensor_driven_transition","next_sensor_world":state,"sensor_result":sensor,"observed_transition":observed,"details":{"frame_id":frame_id,"frame_time":float(frame_time),"confirmed_empty_frame":not measurements},"authority":_authority()}

__all__=["initialize_sensor_driven_physical_world","step_sensor_driven_physical_world"]
