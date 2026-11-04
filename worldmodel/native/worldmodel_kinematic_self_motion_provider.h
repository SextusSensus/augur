#ifndef WORLDMODEL_KINEMATIC_SELF_MOTION_PROVIDER_H
#define WORLDMODEL_KINEMATIC_SELF_MOTION_PROVIDER_H

#include "worldmodel_memory_conditioned_transition.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_KINEMATIC_SELF_MOTION_PROVIDER_ABI_VERSION UINT32_C(232)
#define WM_KINEMATIC_SELF_MOTION_PROVIDER_COMPLETE UINT32_C(1)

typedef struct wm_kinematic_self_motion_provider_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t component_indices[3], reserved0;
  uint64_t evidence_hash, result_id, provenance_hash, sealing_identity;
  uint64_t provider_id, actor_entity_id;
  uint64_t expected_memory_identity, expected_action_identity;
  uint64_t expected_timing_identity;
  const wm_persistent_world_memory_certificate *memory;
  const wm_observed_transition_action *action;
  const wm_exact_transition_timing *timing;
} wm_kinematic_self_motion_provider_request;

typedef struct wm_kinematic_self_motion_provider_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t action_dimension, actor_found, actor_only_motion;
  uint32_t exact_kinematics_applied;
  uint32_t memory_lineage_valid, action_lineage_valid, timing_lineage_valid;
  uint32_t provider_result_valid, memory_input_immutable;
  uint32_t prediction_hypotheses_only, prediction_committed_to_memory;
  uint32_t dynamic_feasibility_proven, inverse_kinematics_proven;
  uint32_t collision_free, controller_authorized, safety_authorized;
  uint32_t hardware_approved, deployment_authorized, runtime_active;
  uint32_t execution_authorized, reserved0;
  uint64_t evidence_hash, result_id, provenance_hash, provider_id;
  uint64_t actor_entity_id, memory_identity, memory_world_identity;
  uint64_t action_identity, action_id, timing_identity, timing_id;
  uint64_t provider_result_identity, input_content_identity;
  wm_unified_world_transition_provider_result provider_result;
} wm_kinematic_self_motion_provider_certificate;

typedef struct wm_kinematic_self_motion_provider_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, abstention_reason, proposal_only;
  uint32_t action_dimension, actor_only_motion, execution_authorized, reserved0;
  uint64_t result_id, provider_id, actor_entity_id, action_id, timing_id;
  uint64_t provider_result_identity;
} wm_kinematic_self_motion_provider_summary;

WM_KIN_API uint32_t wm_build_kinematic_self_motion_provider(
    const wm_kinematic_self_motion_provider_request *,
    wm_kinematic_self_motion_provider_certificate *,
    wm_kinematic_self_motion_provider_summary *);

#ifdef __cplusplus
}
#endif
#endif

