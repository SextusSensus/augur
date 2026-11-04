#ifndef WORLDMODEL_LIVE_INVERSE_DYNAMICS_EFFORT_H
#define WORLDMODEL_LIVE_INVERSE_DYNAMICS_EFFORT_H

#include "worldmodel_live_inverse_dynamics_input_assembly.h"
#include "worldmodel_live_action_dimensional_semantics.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_INVERSE_DYNAMICS_EFFORT_ABI_VERSION UINT32_C(209)
#define WM_LIVE_INVERSE_DYNAMICS_EFFORT_COMPUTED UINT32_C(1)

typedef struct wm_live_inverse_dynamics_body_effort {
  uint32_t struct_size, abi_version, body_index, joint_type;
  uint32_t dimension_kind, effort_unit, active_joint, reserved0;
  uint64_t body_id, joint_id;
  double joint_velocity, required_effort;
  double transmitted_wrench_body[6];
} wm_live_inverse_dynamics_body_effort;

typedef struct wm_live_inverse_dynamics_effort_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint64_t evidence_hash, effort_id, provenance_hash;
  uint64_t expected_assembly_identity;
  const wm_live_inverse_dynamics_input_certificate *assembly;
} wm_live_inverse_dynamics_effort_request;

typedef struct wm_live_inverse_dynamics_effort_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, body_count, active_joint_count, torque_count;
  uint32_t force_count, lineage_valid, assembly_valid, finite_outputs;
  uint32_t declared_inverse_dynamics_evaluated, required_effort_computed;
  uint32_t proposal_only, model_truth_proven, parameter_identification_proven;
  uint32_t actuator_feasible, calibration_valid, continuous_feedback_proven;
  uint32_t collision_free, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, effort_id, provenance_hash;
  uint64_t assembly_identity, assembly_id, model_identity, model_id;
  uint64_t witness_identity, witness_id, embodiment_id, action_space_id;
  uint64_t limiting_body_id, limiting_joint_id;
  double maximum_absolute_effort;
  wm_live_inverse_dynamics_body_effort results[WM_MAX_DYNAMICS_BODIES];
} wm_live_inverse_dynamics_effort_certificate;

typedef struct wm_live_inverse_dynamics_effort_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, body_count, active_joint_count, torque_count;
  uint32_t force_count, lineage_valid, finite_outputs, proposal_only;
  uint32_t declared_inverse_dynamics_evaluated, required_effort_computed;
  uint32_t actuator_feasible, execution_authorized;
  uint64_t effort_id, assembly_id, model_id, limiting_body_id, limiting_joint_id;
  double maximum_absolute_effort;
} wm_live_inverse_dynamics_effort_summary;

WM_KIN_API uint32_t wm_evaluate_live_inverse_dynamics_effort(
    const wm_live_inverse_dynamics_effort_request *,
    wm_live_inverse_dynamics_effort_certificate *,
    wm_live_inverse_dynamics_effort_summary *);

#ifdef __cplusplus
}
#endif
#endif
