#ifndef WORLDMODEL_AXIS_ALIGNED_OBSTACLE_DETOUR_SUBGOAL_H
#define WORLDMODEL_AXIS_ALIGNED_OBSTACLE_DETOUR_SUBGOAL_H

#include "worldmodel_memory_candidate_obstacle_admissibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_AXIS_ALIGNED_OBSTACLE_DETOUR_SUBGOAL_ABI_VERSION UINT32_C(234)
#define WM_DETOUR_SUBGOAL_COMPLETE UINT32_C(1)
#define WM_DETOUR_ROUTE_DIRECT UINT32_C(1)
#define WM_DETOUR_ROUTE_UPPER UINT32_C(2)
#define WM_DETOUR_ROUTE_LOWER UINT32_C(3)
#define WM_DETOUR_PHASE_ENTRY UINT32_C(1)
#define WM_DETOUR_PHASE_EXIT UINT32_C(2)
#define WM_DETOUR_PHASE_FINAL UINT32_C(3)

typedef struct wm_axis_aligned_detour_specification {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t component_indices[2], reserved0, reserved1;
  uint64_t evidence_hash, specification_id, provenance_hash;
  uint64_t actor_entity_id, obstacle_entity_id;
  double robot_radius_m, safety_margin_m, detour_clearance_m;
  double waypoint_tolerance_m;
} wm_axis_aligned_detour_specification;

typedef struct wm_axis_aligned_obstacle_detour_subgoal_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, planner_id, provenance_hash, sealing_identity;
  uint64_t expected_memory_identity, expected_goal_identity;
  uint64_t expected_specification_identity;
  const wm_persistent_world_memory_certificate *memory;
  const wm_physical_goal_specification *final_goal;
  const wm_axis_aligned_detour_specification *specification;
} wm_axis_aligned_obstacle_detour_subgoal_request;

typedef struct wm_axis_aligned_obstacle_detour_subgoal_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t route_kind, route_phase, direct_segment_blocked, upper_tie_break;
  uint32_t exact_reference_domain, memory_lineage_valid, goal_lineage_valid;
  uint32_t obstacle_geometry_valid, subgoal_derived, planning_performed;
  uint32_t global_path_proven, collision_free, safety_authorized;
  uint32_t controller_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, planner_id, provenance_hash;
  uint64_t memory_identity, memory_world_identity, final_goal_identity;
  uint64_t specification_identity, actor_entity_id, obstacle_entity_id;
  uint64_t input_content_identity, subgoal_identity;
  double inflated_min_m[2], inflated_max_m[2];
  double entry_waypoint_m[2], exit_waypoint_m[2];
  double upper_route_length_m, lower_route_length_m;
  wm_physical_goal_specification subgoal;
} wm_axis_aligned_obstacle_detour_subgoal_certificate;

typedef struct wm_axis_aligned_obstacle_detour_subgoal_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, route_kind, route_phase;
  uint32_t direct_segment_blocked, subgoal_derived, execution_authorized;
  uint32_t reserved0;
  uint64_t planner_id, actor_entity_id, obstacle_entity_id;
  uint64_t subgoal_identity, input_content_identity;
} wm_axis_aligned_obstacle_detour_subgoal_summary;

WM_KIN_API uint32_t wm_derive_axis_aligned_obstacle_detour_subgoal(
    const wm_axis_aligned_obstacle_detour_subgoal_request *,
    wm_axis_aligned_obstacle_detour_subgoal_certificate *,
    wm_axis_aligned_obstacle_detour_subgoal_summary *);

#ifdef __cplusplus
}
#endif
#endif
