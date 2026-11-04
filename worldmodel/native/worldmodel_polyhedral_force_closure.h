#ifndef WORLDMODEL_POLYHEDRAL_FORCE_CLOSURE_H
#define WORLDMODEL_POLYHEDRAL_FORCE_CLOSURE_H

#include "worldmodel_observed_attachment_memory.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_POLYHEDRAL_FORCE_CLOSURE_ABI_VERSION UINT32_C(238)
#define WM_FORCE_CLOSURE_MAX_CONTACTS UINT32_C(8)
#define WM_FORCE_CLOSURE_MAX_CONE_SIDES UINT32_C(16)
#define WM_FORCE_CLOSURE_MAX_SCENARIOS UINT32_C(8)
#define WM_FORCE_CLOSURE_COMPLETE UINT32_C(1)

typedef struct wm_force_closure_contact {
  double point_world_m[3];
  double inward_normal_world[3];
  double tangent_direction_world[3];
  double friction_coefficient, normal_force_cap_n;
} wm_force_closure_contact;

typedef struct wm_force_closure_external_wrench {
  double force_world_n[3];
  double torque_world_nm[3];
} wm_force_closure_external_wrench;

typedef struct wm_polyhedral_force_closure_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t contact_count, cone_sides, external_wrench_count, reserved0;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t observation_id, action_id, contact_evidence_id;
  uint64_t robot_id, object_id, tick;
  double object_com_world_m[3];
  double characteristic_length_m, rank_tolerance, solver_tolerance;
  double relative_distance_m, grasp_distance_m;
  double maximum_normal_force_per_contact_n;
  wm_force_closure_contact contacts[WM_FORCE_CLOSURE_MAX_CONTACTS];
  wm_force_closure_external_wrench
      external_wrenches[WM_FORCE_CLOSURE_MAX_SCENARIOS];
} wm_polyhedral_force_closure_request;

typedef struct wm_force_closure_scenario_result {
  uint32_t feasible, resisted, reserved0, reserved1;
  double maximum_contact_cap_utilization, reserve_fraction;
} wm_force_closure_scenario_result;

typedef struct wm_polyhedral_force_closure_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t contact_count, cone_sides, primitive_wrench_count, wrench_rank;
  uint32_t force_closure, external_wrench_count;
  uint32_t all_external_wrenches_resisted, grasp_stable;
  uint32_t within_grasp_distance, certificate_applies_to_discretized_cone;
  uint32_t exact_circular_coulomb_cone, proposal_emitted;
  uint32_t attachment_authorized, hardware_approved, safety_authorized;
  uint32_t execution_authorized;
  uint32_t image_processing_used, video_processing_used, world_generation_used;
  uint32_t reserved0;
  uint64_t evidence_hash, request_id, provenance_hash, input_content_identity;
  uint64_t force_closure_certificate_id, proposal_content_identity;
  double characteristic_length_m, positive_span_margin;
  wm_force_closure_scenario_result
      scenarios[WM_FORCE_CLOSURE_MAX_SCENARIOS];
  wm_force_aware_attachment_proposal proposal;
} wm_polyhedral_force_closure_certificate;

typedef struct wm_polyhedral_force_closure_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t wrench_rank, force_closure, all_external_wrenches_resisted;
  uint32_t grasp_stable;
  uint32_t attachment_transition_proposed, execution_authorized;
  uint32_t reserved0, reserved1;
  uint64_t request_id, force_closure_certificate_id, proposal_id;
  double positive_span_margin, maximum_scenario_utilization;
} wm_polyhedral_force_closure_summary;

WM_API uint32_t wm_certify_polyhedral_force_closure(
    const wm_polyhedral_force_closure_request *,
    wm_polyhedral_force_closure_certificate *,
    wm_polyhedral_force_closure_summary *);

#ifdef __cplusplus
}
#endif
#endif
