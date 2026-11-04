#ifndef WORLDMODEL_LIVE_INVERSE_DYNAMICS_INPUT_ASSEMBLY_H
#define WORLDMODEL_LIVE_INVERSE_DYNAMICS_INPUT_ASSEMBLY_H

#include "worldmodel_live_affine_acceleration_witness.h"
#include "worldmodel_inverse_dynamics.h"
#include "worldmodel_action_filter.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_INVERSE_DYNAMICS_INPUT_ASSEMBLY_ABI_VERSION UINT32_C(208)
#define WM_LIVE_INVERSE_DYNAMICS_INPUT_ASSEMBLED UINT32_C(1)
#define WM_LIVE_INVERSE_DYNAMICS_INPUT_ABSTAINED UINT32_C(2)

typedef struct wm_live_dynamics_joint_binding {
  uint32_t struct_size, abi_version, joint_type, component_index;
  uint32_t canonical_position_unit, canonical_velocity_unit, reserved0, reserved1;
  uint64_t body_id, joint_id, entity_id, target_channel_id;
  double dynamics_sign, dynamics_scale, dynamics_position_offset;
} wm_live_dynamics_joint_binding;

typedef struct wm_live_inverse_dynamics_model_manifest {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t body_count, binding_count, external_wrench_count, reserved0;
  uint64_t evidence_hash, model_id, provenance_hash, sealing_identity;
  uint64_t embodiment_id, action_space_id;
  wm_dynamics_config config;
  wm_rigid_body bodies[WM_MAX_DYNAMICS_BODIES];
  wm_live_dynamics_joint_binding bindings[WM_MAX_DYNAMICS_BODIES];
  wm_body_external_wrench external_wrenches[WM_MAX_DYNAMICS_BODIES];
} wm_live_inverse_dynamics_model_manifest;

typedef struct wm_live_inverse_dynamics_input_assembly_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint64_t evidence_hash, assembly_id, provenance_hash;
  uint64_t expected_witness_identity, expected_binding_identity;
  uint64_t expected_current_ingress_identity, expected_model_identity;
  const wm_live_affine_acceleration_witness_certificate *witnesses;
  const wm_live_action_state_semantic_binding_certificate *binding;
  const wm_structured_observation_ingress_certificate *current_ingress;
  const wm_live_inverse_dynamics_model_manifest *model;
} wm_live_inverse_dynamics_input_assembly_request;

typedef struct wm_live_inverse_dynamics_input_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t assembled, body_count, active_joint_count, external_wrench_count;
  uint32_t lineage_valid, state_complete, transforms_valid, legacy_input_accepted;
  uint32_t proposal_only, effort_published, inverse_dynamics_proven;
  uint32_t actuator_feasible, continuous_feedback_proven, calibration_valid;
  uint32_t collision_free, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, assembly_id, provenance_hash;
  uint64_t witness_identity, witness_id, binding_identity, binding_id;
  uint64_t current_ingress_identity, current_ingress_id;
  uint64_t model_identity, model_id, embodiment_id, action_space_id;
  wm_dynamics_config config;
  wm_rigid_body bodies[WM_MAX_DYNAMICS_BODIES];
  wm_joint_dynamics_state states[WM_MAX_DYNAMICS_BODIES];
  wm_body_external_wrench external_wrenches[WM_MAX_DYNAMICS_BODIES];
} wm_live_inverse_dynamics_input_certificate;

typedef struct wm_live_inverse_dynamics_input_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t assembled, body_count, active_joint_count, external_wrench_count;
  uint32_t lineage_valid, state_complete, transforms_valid, legacy_input_accepted;
  uint32_t proposal_only, effort_published, execution_authorized, reserved0;
  uint64_t assembly_id, witness_id, binding_id, model_id;
  uint64_t embodiment_id, action_space_id;
} wm_live_inverse_dynamics_input_summary;

WM_KIN_API uint32_t wm_assemble_live_inverse_dynamics_input(
    const wm_live_inverse_dynamics_input_assembly_request *,
    wm_live_inverse_dynamics_input_certificate *,
    wm_live_inverse_dynamics_input_summary *);

#ifdef __cplusplus
}
#endif
#endif
