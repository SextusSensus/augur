#ifndef WORLDMODEL_LIVE_STATE_PARAMETER_INTERVAL_INVERSE_DYNAMICS_H
#define WORLDMODEL_LIVE_STATE_PARAMETER_INTERVAL_INVERSE_DYNAMICS_H

#include "worldmodel_live_inverse_dynamics_state_intervals.h"
#include "worldmodel_live_interval_inverse_dynamics.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_STATE_PARAMETER_INTERVAL_DYNAMICS_ABI_VERSION UINT32_C(214)
#define WM_LIVE_STATE_PARAMETER_INTERVAL_DYNAMICS_COMPUTED UINT32_C(1)

typedef struct wm_live_interval_trigonometry_bounds {
  uint32_t struct_size, abi_version, accepted, saturated;
  double input_lower, input_upper;
  double sine_lower, sine_upper, cosine_lower, cosine_upper;
} wm_live_interval_trigonometry_bounds;

typedef struct wm_live_state_parameter_interval_dynamics_body_result {
  uint32_t struct_size, abi_version, body_index, joint_type;
  uint32_t dimension_kind, effort_unit, active_joint, reserved0;
  uint64_t body_id, joint_id;
  double nominal_effort, effort_lower, effort_upper, effort_width;
  double transmitted_wrench_lower[6], transmitted_wrench_upper[6];
} wm_live_state_parameter_interval_dynamics_body_result;

typedef struct wm_live_state_parameter_interval_dynamics_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint64_t evidence_hash, interval_effort_id, provenance_hash;
  uint64_t expected_state_intervals_identity;
  uint64_t expected_parameter_interval_identity;
  uint64_t expected_assembly_identity, expected_effort_identity;
  uint64_t expected_uncertainty_identity;
  const wm_live_inverse_dynamics_state_intervals_certificate *state_intervals;
  const wm_live_interval_inverse_dynamics_certificate *parameter_interval;
  const wm_live_inverse_dynamics_input_certificate *assembly;
  const wm_live_inverse_dynamics_effort_certificate *effort;
  const wm_live_dynamics_uncertainty_manifest *uncertainty;
} wm_live_state_parameter_interval_dynamics_request;

typedef struct wm_live_state_parameter_interval_dynamics_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, body_count, active_joint_count, torque_count;
  uint32_t force_count, lineage_valid, state_intervals_valid;
  uint32_t parameter_intervals_valid, nominal_effort_reproduced;
  uint32_t parameter_interval_reproduced, outward_rounding_applied;
  uint32_t interval_inclusion_proven, trigonometric_bounds_valid;
  uint32_t trigonometric_saturation_count, exact_interval_hull_proven;
  uint32_t physical_state_set_proven, physical_parameter_set_proven;
  uint32_t real_state_parameter_containment_proven;
  uint32_t statistical_coverage_proven, calibration_valid, proposal_only;
  uint32_t actuator_feasible, continuous_feedback_proven, collision_free;
  uint32_t runtime_active, controller_authorized, policy_authorized;
  uint32_t hardware_approved, safety_authorized, deployment_authorized;
  uint32_t execution_authorized, reserved0;
  uint64_t evidence_hash, interval_effort_id, provenance_hash;
  uint64_t state_intervals_identity, state_intervals_id;
  uint64_t parameter_interval_identity, parameter_interval_id;
  uint64_t assembly_identity, assembly_id, effort_identity, effort_id;
  uint64_t uncertainty_identity, uncertainty_id, model_id;
  uint64_t embodiment_id, action_space_id;
  uint64_t widest_body_id, widest_joint_id;
  uint64_t maximum_absolute_body_id, maximum_absolute_joint_id;
  double maximum_effort_width, maximum_absolute_effort_bound;
  wm_live_state_parameter_interval_dynamics_body_result results[WM_MAX_DYNAMICS_BODIES];
} wm_live_state_parameter_interval_dynamics_certificate;

typedef struct wm_live_state_parameter_interval_dynamics_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, body_count, active_joint_count, proposal_only;
  uint32_t outward_rounding_applied, interval_inclusion_proven;
  uint32_t trigonometric_bounds_valid, trigonometric_saturation_count;
  uint32_t exact_interval_hull_proven, execution_authorized, reserved0, reserved1;
  uint64_t interval_effort_id, state_intervals_id, parameter_interval_id;
  uint64_t assembly_id, effort_id, uncertainty_id;
  uint64_t widest_joint_id, maximum_absolute_joint_id;
  double maximum_effort_width, maximum_absolute_effort_bound;
} wm_live_state_parameter_interval_dynamics_summary;

WM_KIN_API uint32_t wm_evaluate_live_state_parameter_interval_inverse_dynamics(
    const wm_live_state_parameter_interval_dynamics_request *,
    wm_live_state_parameter_interval_dynamics_certificate *,
    wm_live_state_parameter_interval_dynamics_summary *);

WM_KIN_API uint32_t wm_bound_live_interval_trigonometry(
    double input_lower, double input_upper,
    wm_live_interval_trigonometry_bounds *);

#ifdef __cplusplus
}
#endif
#endif
