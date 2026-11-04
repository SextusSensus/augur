#ifndef WORLDMODEL_GOAL_DIRECTED_VELOCITY_CANDIDATES_H
#define WORLDMODEL_GOAL_DIRECTED_VELOCITY_CANDIDATES_H

#include "worldmodel_observed_receding_horizon_feedback.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_GOAL_DIRECTED_VELOCITY_CANDIDATES_ABI_VERSION UINT32_C(231)
#define WM_GOAL_VELOCITY_MAX_CANDIDATES UINT32_C(8)
#define WM_GOAL_VELOCITY_CANDIDATES_COMPLETE UINT32_C(1)

typedef struct wm_goal_velocity_candidate_specification {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t include_hold, include_axis_probes, include_goal_direction, reserved0;
  uint64_t evidence_hash, specification_id, provenance_hash, actor_entity_id;
  uint64_t horizon_ticks;
  uint64_t axis_ids[3];
  double speed_m_s;
} wm_goal_velocity_candidate_specification;

typedef struct wm_goal_directed_velocity_candidates_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, generator_id, provenance_hash, sealing_identity;
  uint64_t expected_memory_identity, expected_goal_identity;
  uint64_t expected_specification_identity;
  const wm_persistent_world_memory_certificate *memory;
  const wm_physical_goal_specification *goal;
  const wm_goal_velocity_candidate_specification *specification;
} wm_goal_directed_velocity_candidates_request;

typedef struct wm_goal_directed_velocity_candidates_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t candidate_count, action_dimension, hold_included;
  uint32_t axis_probes_included;
  uint32_t goal_direction_included, duplicate_vectors_removed;
  uint32_t canonical_order, memory_lineage_valid, goal_lineage_valid;
  uint32_t finite_values, speed_bound_respected, temporal_interval_valid;
  uint32_t candidate_generation_performed, prediction_performed;
  uint32_t ranking_performed, action_selection_performed;
  uint32_t dynamic_feasibility_proven, collision_free, safety_authorized;
  uint32_t policy_authorized, controller_authorized, hardware_approved;
  uint32_t deployment_authorized, runtime_active, execution_authorized;
  uint32_t reserved0;
  uint64_t evidence_hash, generator_id, provenance_hash;
  uint64_t memory_identity, memory_world_identity, memory_world_id;
  uint64_t goal_identity, goal_id, specification_identity, specification_id;
  uint64_t actor_entity_id, target_entity_id, interval_start_tick;
  uint64_t interval_end_tick, input_content_identity;
  wm_observed_transition_action actions[WM_GOAL_VELOCITY_MAX_CANDIDATES];
} wm_goal_directed_velocity_candidates_certificate;

typedef struct wm_goal_directed_velocity_candidates_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, abstention_reason, proposal_only;
  uint32_t candidate_count, action_dimension, goal_direction_included;
  uint32_t action_selection_performed, execution_authorized;
  uint64_t generator_id, goal_id, actor_entity_id, target_entity_id;
  uint64_t interval_start_tick, interval_end_tick, input_content_identity;
} wm_goal_directed_velocity_candidates_summary;

WM_KIN_API uint32_t wm_generate_goal_directed_velocity_candidates(
    const wm_goal_directed_velocity_candidates_request *,
    wm_goal_directed_velocity_candidates_certificate *,
    wm_goal_directed_velocity_candidates_summary *);

#ifdef __cplusplus
}
#endif
#endif

