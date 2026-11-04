#ifndef WORLDMODEL_CONTACT_TRACKING_H
#define WORLDMODEL_CONTACT_TRACKING_H
#include "worldmodel_contact_load_pipeline.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_CONTACT_TRACKING_ABI_VERSION UINT32_C(20)
typedef struct wm_joint_tracking_target {
 uint32_t struct_size,abi_version;uint64_t joint_id;
 double target_position,target_velocity,target_acceleration;
 double position_gain,velocity_gain,maximum_absolute_acceleration,maximum_absolute_velocity;
 uint32_t coordinate_unit,time_unit,reserved0,reserved1;
} wm_joint_tracking_target;
typedef struct wm_contact_tracking_request {
 uint32_t struct_size,abi_version,time_unit,proposal_only;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 double timestamp_s,step_duration_s,contraction_factor,numerical_tolerance;
} wm_contact_tracking_request;
typedef struct wm_contact_tracking_inputs {
 uint32_t struct_size,abi_version;
 const wm_contact_load_pipeline_request*pipeline_request;
 const wm_contact_load_pipeline_inputs*pipeline_inputs;
 const wm_joint_tracking_target*targets;uint32_t target_count,reserved0;
} wm_contact_tracking_inputs;
typedef struct wm_joint_tracking_result {
 uint32_t struct_size,abi_version;uint64_t joint_id;
 double position_error,velocity_error,proposed_acceleration;
 double predicted_position,predicted_velocity,initial_lyapunov,predicted_lyapunov;
 double required_effort,motor_effort,acceleration_ratio,velocity_ratio;
 uint32_t coordinate_unit,tracking_feasible,physical_feasible,reserved0;
} wm_joint_tracking_result;
typedef struct wm_contact_tracking_certificate {
 uint32_t struct_size,abi_version,feasible,blocking_stage;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 wm_joint_tracking_result joints[WM_MAX_DYNAMICS_BODIES];
 double initial_lyapunov,predicted_lyapunov,contraction_residual;
 wm_contact_load_pipeline_certificate pipeline_certificate;
} wm_contact_tracking_certificate;
typedef struct wm_contact_tracking_summary {
 uint32_t struct_size,abi_version,status,feasible,blocking_stage,joint_count;
 uint32_t tracking_feasible,physical_feasible,state_committed,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,reserved0;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 double initial_lyapunov,predicted_lyapunov,contraction_residual;
 double maximum_acceleration_ratio,maximum_velocity_ratio;
} wm_contact_tracking_summary;
WM_KIN_API uint32_t wm_evaluate_contact_tracking(
 const wm_contact_tracking_request*request,const wm_contact_tracking_inputs*inputs,
 wm_contact_tracking_certificate*certificate,
 wm_joint_dynamics_state*next_joint_states,uint32_t joint_state_capacity,
 wm_compliant_contact_state*next_contact_states,uint32_t contact_state_capacity,
 wm_contact_mode_state*next_mode_states,uint32_t mode_state_capacity,
 wm_actuator_exposure_state*next_exposure_states,uint32_t exposure_capacity,
 wm_electrothermal_state*next_thermal_states,uint32_t thermal_capacity,
 wm_source_state*next_source_states,uint32_t source_capacity,
 wm_contact_tracking_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
