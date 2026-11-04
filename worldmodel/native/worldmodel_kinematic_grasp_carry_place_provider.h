#ifndef WORLDMODEL_KINEMATIC_GRASP_CARRY_PLACE_PROVIDER_H
#define WORLDMODEL_KINEMATIC_GRASP_CARRY_PLACE_PROVIDER_H

#include "worldmodel_memory_conditioned_transition.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_KINEMATIC_GRASP_CARRY_PLACE_PROVIDER_ABI_VERSION UINT32_C(235)
#define WM_GRASP_PROVIDER_COMPLETE UINT32_C(1)
#define WM_GRASP_OPERATION_CLOSE UINT32_C(1)
#define WM_GRASP_OPERATION_CARRY UINT32_C(2)
#define WM_GRASP_OPERATION_OPEN_PLACE UINT32_C(3)

typedef struct wm_kinematic_grasp_place_specification {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t operation, action_dimension, component_indices[3];
  uint32_t reserved0;
  uint64_t evidence_hash, specification_id, provenance_hash;
  uint64_t robot_entity_id, object_entity_id;
  uint64_t source_surface_entity_id, target_surface_entity_id;
  uint64_t source_support_relation_id, attachment_relation_id;
  uint64_t target_support_relation_id, gripper_axis_id;
  double grasp_distance_m, placement_tolerance_m;
  double placement_position_m[3];
} wm_kinematic_grasp_place_specification;

typedef struct wm_kinematic_grasp_carry_place_provider_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, result_id, provenance_hash, sealing_identity;
  uint64_t provider_id, expected_memory_identity, expected_action_identity;
  uint64_t expected_timing_identity, expected_specification_identity;
  const wm_persistent_world_memory_certificate *memory;
  const wm_observed_transition_action *action;
  const wm_exact_transition_timing *timing;
  const wm_kinematic_grasp_place_specification *specification;
} wm_kinematic_grasp_carry_place_provider_request;

typedef struct wm_kinematic_grasp_carry_place_provider_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t operation, action_dimension, robot_found, object_found;
  uint32_t source_surface_found, target_surface_found, preconditions_valid;
  uint32_t exact_reference_domain, support_removed, attachment_created;
  uint32_t attachment_preserved, attachment_removed, target_support_created;
  uint32_t relative_pose_preserved, memory_lineage_valid, action_lineage_valid;
  uint32_t timing_lineage_valid, specification_lineage_valid;
  uint32_t provider_result_valid, memory_input_immutable;
  uint32_t prediction_hypotheses_only, force_closure_proven;
  uint32_t dynamic_feasibility_proven, collision_free, safety_authorized;
  uint32_t controller_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, result_id, provenance_hash, provider_id;
  uint64_t memory_identity, memory_world_identity, action_identity, action_id;
  uint64_t timing_identity, timing_id, specification_identity;
  uint64_t robot_entity_id, object_entity_id, attachment_relation_id;
  uint64_t provider_result_identity, input_content_identity;
  wm_unified_world_transition_provider_result provider_result;
} wm_kinematic_grasp_carry_place_provider_certificate;

typedef struct wm_kinematic_grasp_carry_place_provider_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, operation, action_dimension;
  uint32_t support_removed, attachment_created, attachment_preserved;
  uint32_t attachment_removed, target_support_created, execution_authorized;
  uint32_t reserved0, reserved1;
  uint64_t result_id, provider_id, robot_entity_id, object_entity_id;
  uint64_t attachment_relation_id, provider_result_identity;
} wm_kinematic_grasp_carry_place_provider_summary;

WM_KIN_API uint32_t wm_build_kinematic_grasp_carry_place_provider(
    const wm_kinematic_grasp_carry_place_provider_request *,
    wm_kinematic_grasp_carry_place_provider_certificate *,
    wm_kinematic_grasp_carry_place_provider_summary *);

#ifdef __cplusplus
}
#endif
#endif
