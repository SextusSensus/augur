#ifndef WORLDMODEL_MEMORY_CANDIDATE_OBSTACLE_ADMISSIBILITY_H
#define WORLDMODEL_MEMORY_CANDIDATE_OBSTACLE_ADMISSIBILITY_H

#include "worldmodel_action_filter.h"
#include "worldmodel_goal_directed_velocity_candidates.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MEMORY_CANDIDATE_OBSTACLE_ADMISSIBILITY_ABI_VERSION UINT32_C(233)
#define WM_OBSTACLE_ADMISSIBILITY_MAX_OBSTACLES UINT32_C(16)
#define WM_OBSTACLE_ADMISSIBILITY_COMPLETE UINT32_C(1)

typedef struct wm_memory_obstacle_filter_specification {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t obstacle_count, slices, component_indices[3], reserved0;
  uint64_t evidence_hash, specification_id, provenance_hash, actor_entity_id;
  uint64_t obstacle_entity_ids[WM_OBSTACLE_ADMISSIBILITY_MAX_OBSTACLES];
  double duration_seconds, robot_radius_m, safety_margin_m;
  double strict_clearance_epsilon_m;
  double confidence_sigma, angular_jerk_bound_rad_s3;
} wm_memory_obstacle_filter_specification;

typedef struct wm_memory_candidate_obstacle_admissibility_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, filter_id, provenance_hash, sealing_identity;
  uint64_t expected_memory_identity, expected_candidates_identity;
  uint64_t expected_specification_identity;
  const wm_persistent_world_memory_certificate *memory;
  const wm_goal_directed_velocity_candidates_certificate *candidates;
  const wm_memory_obstacle_filter_specification *specification;
} wm_memory_candidate_obstacle_admissibility_request;

typedef struct wm_obstacle_candidate_admissibility_receipt {
  uint32_t candidate_index, safe, evaluated_obstacle_count, reserved0;
  uint64_t action_id, blocking_obstacle_entity_id;
  double minimum_quadratic_margin;
} wm_obstacle_candidate_admissibility_receipt;

typedef struct wm_memory_candidate_obstacle_admissibility_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t input_candidate_count, admissible_count, blocked_count;
  uint32_t obstacle_count;
  uint32_t canonical_order, memory_lineage_valid, candidate_lineage_valid;
  uint32_t specification_valid;
  uint32_t exact_reference_domain, swept_filter_applied, actor_state_immutable;
  uint32_t input_candidates_immutable;
  uint32_t prediction_performed, goal_ranking_performed, action_selection_performed;
  uint32_t dynamic_feasibility_proven, collision_free, safety_authorized;
  uint32_t controller_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, filter_id, provenance_hash;
  uint64_t memory_identity, memory_world_identity, candidates_identity;
  uint64_t specification_identity, actor_entity_id, input_content_identity;
  wm_observed_transition_action actions[WM_GOAL_VELOCITY_MAX_CANDIDATES];
  wm_obstacle_candidate_admissibility_receipt
      receipts[WM_GOAL_VELOCITY_MAX_CANDIDATES];
} wm_memory_candidate_obstacle_admissibility_certificate;

typedef struct wm_memory_candidate_obstacle_admissibility_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, abstention_reason, proposal_only;
  uint32_t input_candidate_count, admissible_count, blocked_count, obstacle_count;
  uint32_t action_selection_performed, execution_authorized, reserved0, reserved1;
  uint64_t filter_id, actor_entity_id, input_content_identity;
} wm_memory_candidate_obstacle_admissibility_summary;

WM_KIN_API uint32_t wm_filter_memory_candidates_against_obstacles(
    const wm_memory_candidate_obstacle_admissibility_request *,
    wm_memory_candidate_obstacle_admissibility_certificate *,
    wm_memory_candidate_obstacle_admissibility_summary *);

#ifdef __cplusplus
}
#endif
#endif
