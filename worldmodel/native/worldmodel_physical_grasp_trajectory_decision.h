#ifndef WORLDMODEL_PHYSICAL_GRASP_TRAJECTORY_DECISION_H
#define WORLDMODEL_PHYSICAL_GRASP_TRAJECTORY_DECISION_H

#include "worldmodel_multicontact_grasp_trajectory_analysis.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PHYSICAL_GRASP_TRAJECTORY_DECISION_ABI_VERSION UINT32_C(243)
#define WM_PHYSICAL_GRASP_TRAJECTORY_DECISION_COMPLETE UINT32_C(1)
#define WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES UINT32_C(4)

typedef struct wm_physical_grasp_trajectory_candidate {
  uint32_t priority, reserved0, reserved1, reserved2;
  uint64_t candidate_id, expected_trajectory_request_identity;
  double normalized_goal_cost;
  wm_multicontact_grasp_trajectory_request trajectory_request;
} wm_physical_grasp_trajectory_candidate;

typedef struct wm_physical_grasp_trajectory_decision_request {
  uint32_t struct_size, abi_version, recommendation_only, candidate_count;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, decision_request_id, provenance_hash, sealing_identity;
  double goal_weight, utilization_weight, dissipation_weight;
  double energy_reference_j, cost_tie_tolerance;
  wm_physical_grasp_trajectory_candidate
      candidates[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
} wm_physical_grasp_trajectory_decision_request;

typedef struct wm_physical_grasp_trajectory_decision_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t candidate_count, viable_candidate_count, recommendation_emitted, abstained;
  uint32_t selected_candidate_index, selected_priority;
  uint32_t candidate_generated, bounded_supplied_candidates_only;
  uint32_t perception_performed, observed_state_mutated, collision_free;
  uint32_t controller_authorized, safety_authorized, hardware_approved;
  uint32_t deployment_authorized, runtime_active, execution_authorized;
  uint32_t reserved0;
  uint64_t evidence_hash, decision_request_id, provenance_hash;
  uint64_t input_content_identity, decision_certificate_id;
  uint64_t selected_candidate_id, selected_trajectory_certificate_id;
  uint32_t candidate_viable[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
  double candidate_scores[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
  double candidate_peak_utilizations[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
  double candidate_dissipations_j[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
  wm_multicontact_grasp_trajectory_certificate
      trajectory_analyses[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
} wm_physical_grasp_trajectory_decision_certificate;

typedef struct wm_physical_grasp_trajectory_decision_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t candidate_count, viable_candidate_count, recommendation_emitted, abstained;
  uint32_t selected_candidate_index, selected_priority, execution_authorized, reserved0;
  uint64_t decision_request_id, decision_certificate_id;
  uint64_t selected_candidate_id, selected_trajectory_certificate_id;
  double selected_score, selected_peak_utilization, selected_dissipation_j;
} wm_physical_grasp_trajectory_decision_summary;

WM_API uint32_t wm_decide_physical_grasp_trajectory(
    const wm_physical_grasp_trajectory_decision_request *,
    wm_physical_grasp_trajectory_decision_certificate *,
    wm_physical_grasp_trajectory_decision_summary *);

#ifdef __cplusplus
}
#endif
#endif
