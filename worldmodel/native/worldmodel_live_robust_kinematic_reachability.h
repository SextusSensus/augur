#ifndef WORLDMODEL_LIVE_ROBUST_KINEMATIC_REACHABILITY_H
#define WORLDMODEL_LIVE_ROBUST_KINEMATIC_REACHABILITY_H

#include "worldmodel_live_action_state_semantic_binding.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_ROBUST_KINEMATIC_REACHABILITY_ABI_VERSION UINT32_C(203)
#define WM_LIVE_KINEMATIC_REACHABLE UINT32_C(1)
#define WM_LIVE_KINEMATIC_ABSTAINED UINT32_C(2)
#define WM_LIVE_KINEMATIC_ABSTAIN_POLICY UINT32_C(1)
#define WM_LIVE_KINEMATIC_ABSTAIN_VELOCITY_STATE UINT32_C(2)
#define WM_LIVE_KINEMATIC_ABSTAIN_SPEED UINT32_C(3)
#define WM_LIVE_KINEMATIC_ABSTAIN_ACCELERATION UINT32_C(4)
#define WM_LIVE_KINEMATIC_ABSTAIN_SPEED_AND_ACCELERATION UINT32_C(5)

typedef struct wm_live_kinematic_channel_policy {
  uint32_t struct_size, abi_version, action_kind, target_unit;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t target_channel_id;
  double horizon_seconds;
  double maximum_absolute_speed;
  double maximum_absolute_acceleration;
} wm_live_kinematic_channel_policy;

typedef struct wm_live_kinematic_reachability_policy {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t modeled_channel_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, policy_id, provenance_hash, sealing_identity;
  wm_live_kinematic_channel_policy channels[WM_ADAPTER_MAX_CHANNELS];
} wm_live_kinematic_reachability_policy;

typedef struct wm_live_kinematic_channel_result {
  uint32_t struct_size, abi_version, target_index, action_kind;
  uint32_t target_unit, speed_feasible, acceleration_feasible, reachable;
  uint64_t target_channel_id, entity_id;
  double horizon_seconds, target_value;
  double initial_position_lower, initial_position_upper;
  double initial_velocity_lower, initial_velocity_upper;
  double required_acceleration_lower, required_acceleration_upper;
  double terminal_velocity_lower, terminal_velocity_upper;
  double required_absolute_speed, maximum_absolute_speed;
  double required_absolute_acceleration, maximum_absolute_acceleration;
} wm_live_kinematic_channel_result;

typedef struct wm_live_robust_kinematic_reachability_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, reachability_id, provenance_hash;
  uint64_t expected_binding_identity, expected_feasibility_identity;
  uint64_t expected_materialization_identity, expected_current_ingress_identity;
  uint64_t expected_policy_identity;
  const wm_live_action_state_semantic_binding_certificate *binding;
  const wm_live_temporal_action_feasibility_certificate *feasibility;
  const wm_live_embodiment_action_certificate *materialization;
  const wm_structured_observation_ingress_certificate *current_ingress;
  const wm_live_kinematic_reachability_policy *policy;
} wm_live_robust_kinematic_reachability_request;

typedef struct wm_live_robust_kinematic_reachability_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, kinematic_channels_reachable, abstained, abstention_reason;
  uint32_t revision, target_class, modeled_channel_count, evaluated_channel_count;
  uint32_t unsupported_action_channel_count, lineage_valid, policy_valid;
  uint32_t velocity_state_valid, interval_math_valid, proposal_only;
  uint32_t overall_action_feasible, dynamics_model_valid, causality_proven;
  uint32_t collision_free, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, reachability_id, provenance_hash;
  uint64_t binding_identity, binding_id, feasibility_identity, feasibility_id;
  uint64_t materialization_identity, materialization_id;
  uint64_t current_ingress_identity, current_ingress_id;
  uint64_t current_snapshot_identity, current_snapshot_id;
  uint64_t policy_identity, policy_id, embodiment_id, action_space_id;
  uint64_t limiting_channel_id;
  double maximum_speed_ratio, maximum_acceleration_ratio;
  wm_live_kinematic_channel_result results[WM_ADAPTER_MAX_CHANNELS];
} wm_live_robust_kinematic_reachability_certificate;

typedef struct wm_live_robust_kinematic_reachability_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, kinematic_channels_reachable, abstained, abstention_reason;
  uint32_t proposal_only, target_class, modeled_channel_count;
  uint32_t unsupported_action_channel_count, lineage_valid, policy_valid;
  uint32_t velocity_state_valid, interval_math_valid, overall_action_feasible;
  uint32_t collision_free, runtime_active, controller_authorized;
  uint32_t hardware_approved, safety_authorized, execution_authorized;
  uint64_t reachability_id, binding_id, feasibility_id, materialization_id;
  uint64_t policy_id, embodiment_id, action_space_id, limiting_channel_id;
  double maximum_speed_ratio, maximum_acceleration_ratio;
} wm_live_robust_kinematic_reachability_summary;

WM_KIN_API uint32_t wm_evaluate_live_robust_kinematic_reachability(
    const wm_live_robust_kinematic_reachability_request *,
    wm_live_robust_kinematic_reachability_certificate *,
    wm_live_robust_kinematic_reachability_summary *);

#ifdef __cplusplus
}
#endif
#endif
