#ifndef WORLDMODEL_ACTUATOR_FEASIBILITY_H
#define WORLDMODEL_ACTUATOR_FEASIBILITY_H
#include "worldmodel_inverse_dynamics.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_ACTUATOR_FEASIBILITY_ABI_VERSION UINT32_C(10)
#define WM_MAX_ACTUATORS UINT32_C(32)
#define WM_MAX_ACTUATOR_ENVELOPE_KNOTS UINT32_C(8)
typedef enum wm_actuator_constraint {WM_ACTUATOR_LIMIT_NONE=0,WM_ACTUATOR_LIMIT_CONTINUOUS=1,WM_ACTUATOR_LIMIT_PEAK=2,WM_ACTUATOR_LIMIT_SPEED=3,WM_ACTUATOR_LIMIT_ENVELOPE=4,WM_ACTUATOR_LIMIT_QUADRANT=5,WM_ACTUATOR_LIMIT_PEAK_DURATION=6} wm_actuator_constraint;
typedef struct wm_actuator_model {
 uint32_t struct_size,abi_version;uint64_t actuator_id,joint_id;
 uint32_t joint_type,effort_unit,speed_unit,quadrant_mask;
 double signed_motor_per_joint_ratio,efficiency,continuous_effort_limit,peak_effort_limit;
 double maximum_peak_duration_s,no_load_speed,max_sample_gap_s;
 uint32_t knot_count,reserved0;double speed_knots[WM_MAX_ACTUATOR_ENVELOPE_KNOTS];
 double positive_effort_limits[WM_MAX_ACTUATOR_ENVELOPE_KNOTS];
 double negative_effort_limits[WM_MAX_ACTUATOR_ENVELOPE_KNOTS];
} wm_actuator_model;
typedef struct wm_actuator_request {
 uint32_t struct_size,abi_version,time_unit,proposal_only;
 uint64_t candidate_id,model_identity,trajectory_identity;double timestamp_s;
} wm_actuator_request;
typedef struct wm_actuator_observation {
 uint32_t struct_size,abi_version;uint64_t actuator_id,joint_id;
 double joint_velocity,required_joint_effort;uint32_t effort_unit,speed_unit;
} wm_actuator_observation;
typedef struct wm_actuator_exposure_state {
 uint32_t struct_size,abi_version,initialized,reserved0;uint64_t actuator_id;
 double last_timestamp_s,peak_exposure_s;
} wm_actuator_exposure_state;
typedef struct wm_actuator_result {
 uint32_t struct_size,abi_version;uint64_t actuator_id,joint_id;
 uint32_t feasible,continuous_feasible,peak_feasible,speed_feasible,envelope_feasible,quadrant_feasible,peak_duration_feasible,limiting_constraint;
 double motor_speed,motor_effort,joint_power,motor_power,modeled_loss_power;
 double continuous_ratio,peak_ratio,speed_ratio,envelope_ratio,peak_exposure_s;
} wm_actuator_result;
typedef struct wm_actuator_summary {
 uint32_t struct_size,abi_version,status,actuator_count,feasible,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,limiting_constraint;
 uint64_t candidate_id,model_identity,trajectory_identity,limiting_actuator_id,limiting_joint_id;
 double maximum_constraint_ratio;
} wm_actuator_summary;
WM_KIN_API uint32_t wm_certify_actuator_feasibility(
 const wm_actuator_request*request,const wm_actuator_model*models,uint32_t model_count,
 const wm_actuator_observation*observations,uint32_t observation_count,
 const wm_actuator_exposure_state*prior_states,uint32_t prior_state_count,
 wm_actuator_result*results,uint32_t result_capacity,
 wm_actuator_exposure_state*next_states,uint32_t state_capacity,
 wm_actuator_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
