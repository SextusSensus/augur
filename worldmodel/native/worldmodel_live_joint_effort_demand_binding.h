#ifndef WORLDMODEL_LIVE_JOINT_EFFORT_DEMAND_BINDING_H
#define WORLDMODEL_LIVE_JOINT_EFFORT_DEMAND_BINDING_H

#include "worldmodel_live_action_dimensional_semantics.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_JOINT_EFFORT_DEMAND_BINDING_ABI_VERSION UINT32_C(205)

#define WM_LIVE_JOINT_EFFORT_DEMANDS_BOUND UINT32_C(1)
#define WM_LIVE_JOINT_EFFORT_DEMANDS_ABSTAINED UINT32_C(2)

#define WM_LIVE_JOINT_EFFORT_ABSTAIN_UNSUPPORTED_TARGET UINT32_C(1)
#define WM_LIVE_JOINT_EFFORT_ABSTAIN_NO_EFFORT_CHANNEL UINT32_C(2)
#define WM_LIVE_JOINT_EFFORT_ABSTAIN_VELOCITY_MISSING UINT32_C(3)
#define WM_LIVE_JOINT_EFFORT_ABSTAIN_VELOCITY_AMBIGUOUS UINT32_C(4)
#define WM_LIVE_JOINT_EFFORT_ABSTAIN_DIMENSION_MISMATCH UINT32_C(5)

typedef struct wm_live_joint_effort_demand {
  uint32_t struct_size, abi_version, target_index, dimension_kind;
  uint32_t canonical_effort_unit, canonical_velocity_unit;
  uint32_t component_index, reserved0;
  uint64_t source_coordinate_id, target_channel_id, joint_id;
  double canonical_effort;
  double velocity_nominal, velocity_lower, velocity_upper;
} wm_live_joint_effort_demand;

typedef struct wm_live_joint_effort_demand_binding_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, demand_binding_id, provenance_hash;
  uint64_t expected_dimensional_semantics_identity;
  uint64_t expected_semantic_binding_identity;
  uint64_t expected_materialization_identity;
  uint64_t expected_inference_identity;
  uint64_t expected_action_schema_identity;
  uint64_t expected_current_ingress_identity;
  const wm_live_action_dimensional_semantics_certificate *dimensional_semantics;
  const wm_live_action_state_semantic_binding_certificate *semantic_binding;
  const wm_live_embodiment_action_certificate *materialization;
  const wm_authenticated_live_provider_inference_certificate *inference;
  const wm_canonical_live_action_schema *action_schema;
  const wm_structured_observation_ingress_certificate *current_ingress;
} wm_live_joint_effort_demand_binding_request;

typedef struct wm_live_joint_effort_demand_binding_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t bound, abstained, abstention_reason, revision;
  uint32_t target_class, action_dimension, effort_demand_count;
  uint32_t torque_demand_count, force_demand_count;
  uint32_t lineage_valid, dimensional_semantics_valid;
  uint32_t same_joint_velocity_valid, finite_intervals, proposal_only;
  uint32_t inverse_dynamics_proven, actuator_feasible;
  uint32_t transmission_correctness_proven, calibration_correctness_proven;
  uint32_t collision_free, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, demand_binding_id, provenance_hash;
  uint64_t dimensional_semantics_identity, dimensional_semantics_id;
  uint64_t semantic_binding_identity, semantic_binding_id;
  uint64_t materialization_identity, materialization_id;
  uint64_t inference_identity, inference_id;
  uint64_t action_schema_identity;
  uint64_t current_ingress_identity, current_ingress_id;
  uint64_t current_snapshot_identity, current_snapshot_id;
  uint64_t embodiment_id, action_space_id, current_tick;
  wm_live_joint_effort_demand demands[WM_ADAPTER_MAX_CHANNELS];
} wm_live_joint_effort_demand_binding_certificate;

typedef struct wm_live_joint_effort_demand_binding_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t bound, abstained, abstention_reason, proposal_only;
  uint32_t target_class, action_dimension, effort_demand_count;
  uint32_t torque_demand_count, force_demand_count;
  uint32_t lineage_valid, same_joint_velocity_valid, finite_intervals;
  uint32_t inverse_dynamics_proven, actuator_feasible;
  uint32_t runtime_active, controller_authorized, hardware_approved;
  uint32_t safety_authorized, execution_authorized;
  uint64_t demand_binding_id, dimensional_semantics_id, semantic_binding_id;
  uint64_t materialization_id, inference_id, current_ingress_id;
  uint64_t current_snapshot_id, embodiment_id, action_space_id, current_tick;
} wm_live_joint_effort_demand_binding_summary;

WM_KIN_API uint32_t wm_bind_live_joint_effort_demands(
    const wm_live_joint_effort_demand_binding_request *,
    wm_live_joint_effort_demand_binding_certificate *,
    wm_live_joint_effort_demand_binding_summary *);

#ifdef __cplusplus
}
#endif
#endif
