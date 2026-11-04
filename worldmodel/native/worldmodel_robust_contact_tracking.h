#ifndef WORLDMODEL_ROBUST_CONTACT_TRACKING_H
#define WORLDMODEL_ROBUST_CONTACT_TRACKING_H
#include "worldmodel_contact_tracking.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_ROBUST_CONTACT_TRACKING_ABI_VERSION UINT32_C(21)
#define WM_MAX_TRACKING_SCENARIOS UINT32_C(16)
typedef struct wm_tracking_disturbance_scenario {
 uint32_t struct_size,abi_version;uint64_t scenario_id;
 const uint64_t*joint_ids;const double*acceleration_disturbances;
 uint32_t joint_count,acceleration_unit,reserved0,reserved1;
} wm_tracking_disturbance_scenario;
typedef struct wm_robust_contact_tracking_request {
 uint32_t struct_size,abi_version,time_unit,proposal_only;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 double timestamp_s,step_duration_s,contraction_factor,numerical_tolerance;
} wm_robust_contact_tracking_request;
typedef struct wm_robust_contact_tracking_inputs {
 uint32_t struct_size,abi_version;
 const wm_contact_load_pipeline_request*pipeline_request;
 const wm_contact_load_pipeline_inputs*pipeline_inputs;
 const wm_joint_tracking_target*targets;uint32_t target_count,reserved0;
 const wm_tracking_disturbance_scenario*scenarios;uint32_t scenario_count,reserved1;
} wm_robust_contact_tracking_inputs;
typedef struct wm_robust_tracking_scenario_result {
 uint32_t struct_size,abi_version,tracking_feasible,physical_feasible;
 uint64_t scenario_id;
 double initial_lyapunov,predicted_lyapunov,contraction_residual;
 double maximum_acceleration_ratio,maximum_velocity_ratio,maximum_absolute_effort;
 wm_joint_tracking_result joints[WM_MAX_DYNAMICS_BODIES];
 wm_contact_load_pipeline_certificate pipeline_certificate;
} wm_robust_tracking_scenario_result;
typedef struct wm_robust_contact_tracking_certificate {
 uint32_t struct_size,abi_version,robust_feasible,scenario_count;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 uint64_t limiting_scenario_id;
 double worst_contraction_residual,worst_acceleration_ratio,worst_velocity_ratio;
 wm_robust_tracking_scenario_result scenarios[WM_MAX_TRACKING_SCENARIOS];
} wm_robust_contact_tracking_certificate;
typedef struct wm_robust_contact_tracking_summary {
 uint32_t struct_size,abi_version,status,robust_feasible,scenario_count,feasible_count;
 uint32_t state_committed,proposal_only,runtime_active,hardware_approved,execution_authorized,reserved0;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 uint64_t limiting_scenario_id;
 double worst_contraction_residual,worst_acceleration_ratio,worst_velocity_ratio;
} wm_robust_contact_tracking_summary;
WM_KIN_API uint32_t wm_evaluate_robust_contact_tracking(
 const wm_robust_contact_tracking_request*request,
 const wm_robust_contact_tracking_inputs*inputs,
 wm_robust_contact_tracking_certificate*certificate,
 wm_robust_contact_tracking_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
