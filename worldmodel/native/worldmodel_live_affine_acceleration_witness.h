#ifndef WORLDMODEL_LIVE_AFFINE_ACCELERATION_WITNESS_H
#define WORLDMODEL_LIVE_AFFINE_ACCELERATION_WITNESS_H

#include "worldmodel_live_robust_kinematic_reachability.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_AFFINE_ACCELERATION_WITNESS_ABI_VERSION UINT32_C(207)
#define WM_LIVE_AFFINE_ACCELERATION_WITNESSES_BOUND UINT32_C(1)
#define WM_LIVE_AFFINE_ACCELERATION_WITNESS_ABSTAINED UINT32_C(2)

typedef struct wm_live_affine_acceleration_channel_witness {
  uint32_t struct_size, abi_version, target_index, action_kind;
  uint32_t target_unit, interval_image_exact, endpoint_equation_exact, reserved0;
  uint64_t target_channel_id, entity_id;
  double horizon_seconds, target_value;
  double position_gain, velocity_gain, bias;
  double initial_position_lower, initial_position_upper;
  double initial_velocity_lower, initial_velocity_upper;
  double acceleration_lower, acceleration_upper, maximum_absolute_acceleration;
} wm_live_affine_acceleration_channel_witness;

typedef struct wm_live_affine_acceleration_witness_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint64_t evidence_hash, witness_id, provenance_hash;
  uint64_t expected_reachability_identity, expected_binding_identity;
  uint64_t expected_materialization_identity, expected_current_ingress_identity;
  const wm_live_robust_kinematic_reachability_certificate *reachability;
  const wm_live_action_state_semantic_binding_certificate *binding;
  const wm_live_embodiment_action_certificate *materialization;
  const wm_structured_observation_ingress_certificate *current_ingress;
} wm_live_affine_acceleration_witness_request;

typedef struct wm_live_affine_acceleration_witness_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, witness_count, unsupported_action_channel_count, abstained;
  uint32_t lineage_valid, interval_images_exact, endpoint_equations_exact, proposal_only;
  uint32_t continuous_feedback_proven, inverse_dynamics_proven, actuator_feasible;
  uint32_t calibration_valid, collision_free, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, witness_id, provenance_hash;
  uint64_t reachability_identity, reachability_id, binding_identity, binding_id;
  uint64_t materialization_identity, materialization_id;
  uint64_t current_ingress_identity, current_ingress_id;
  uint64_t embodiment_id, action_space_id;
  wm_live_affine_acceleration_channel_witness witnesses[WM_ADAPTER_MAX_CHANNELS];
} wm_live_affine_acceleration_witness_certificate;

typedef struct wm_live_affine_acceleration_witness_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, witness_count, unsupported_action_channel_count, proposal_only;
  uint32_t lineage_valid, interval_images_exact, endpoint_equations_exact, execution_authorized;
  uint64_t witness_id, reachability_id, binding_id, materialization_id;
  uint64_t embodiment_id, action_space_id;
} wm_live_affine_acceleration_witness_summary;

WM_KIN_API uint32_t wm_bind_live_affine_acceleration_witnesses(
    const wm_live_affine_acceleration_witness_request *,
    wm_live_affine_acceleration_witness_certificate *,
    wm_live_affine_acceleration_witness_summary *);

#ifdef __cplusplus
}
#endif
#endif
