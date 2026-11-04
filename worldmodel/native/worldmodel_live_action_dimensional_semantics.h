#ifndef WORLDMODEL_LIVE_ACTION_DIMENSIONAL_SEMANTICS_H
#define WORLDMODEL_LIVE_ACTION_DIMENSIONAL_SEMANTICS_H

#include "worldmodel_live_action_state_semantic_binding.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_ACTION_DIMENSIONAL_SEMANTICS_ABI_VERSION UINT32_C(204)

#define WM_LIVE_ACTION_SI_UNIT_RADIAN UINT32_C(1)
#define WM_LIVE_ACTION_SI_UNIT_METER UINT32_C(2)
#define WM_LIVE_ACTION_SI_UNIT_RADIAN_PER_SECOND UINT32_C(3)
#define WM_LIVE_ACTION_SI_UNIT_METER_PER_SECOND UINT32_C(4)
#define WM_LIVE_ACTION_SI_UNIT_NEWTON_METER UINT32_C(5)
#define WM_LIVE_ACTION_SI_UNIT_NORMALIZED UINT32_C(6)
#define WM_LIVE_ACTION_SI_UNIT_NEWTON UINT32_C(7)

#define WM_LIVE_ACTION_DIMENSION_ANGULAR_POSITION UINT32_C(1)
#define WM_LIVE_ACTION_DIMENSION_LINEAR_POSITION UINT32_C(2)
#define WM_LIVE_ACTION_DIMENSION_ANGULAR_VELOCITY UINT32_C(3)
#define WM_LIVE_ACTION_DIMENSION_LINEAR_VELOCITY UINT32_C(4)
#define WM_LIVE_ACTION_DIMENSION_TORQUE UINT32_C(5)
#define WM_LIVE_ACTION_DIMENSION_FORCE UINT32_C(6)
#define WM_LIVE_ACTION_DIMENSION_NORMALIZED UINT32_C(7)
#define WM_LIVE_ACTION_DIMENSION_VIRTUAL_OPAQUE UINT32_C(8)

#define WM_LIVE_ACTION_DIMENSIONS_BOUND UINT32_C(1)
#define WM_LIVE_ACTION_DIMENSIONS_ABSTAINED UINT32_C(2)
#define WM_LIVE_ACTION_DIMENSIONS_ABSTAIN_MISSING UINT32_C(1)
#define WM_LIVE_ACTION_DIMENSIONS_ABSTAIN_MISMATCH UINT32_C(2)

typedef struct wm_live_action_dimension_descriptor {
  uint32_t struct_size, abi_version, action_kind, dimension_kind;
  uint32_t canonical_unit_code, target_unit_code;
  uint32_t reserved0, reserved1;
  uint64_t source_coordinate_id, target_channel_id;
} wm_live_action_dimension_descriptor;

typedef struct wm_live_action_dimension_registry {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t descriptor_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, registry_id, provenance_hash, sealing_identity;
  wm_live_action_dimension_descriptor descriptors[WM_ADAPTER_MAX_CHANNELS];
} wm_live_action_dimension_registry;

typedef struct wm_live_action_dimensional_semantics_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, semantics_id, provenance_hash;
  uint64_t expected_binding_identity, expected_materialization_identity;
  uint64_t expected_action_schema_identity, expected_adapter_manifest_identity;
  uint64_t expected_interface_identity, expected_registry_identity;
  const wm_live_action_state_semantic_binding_certificate *binding;
  const wm_live_embodiment_action_certificate *materialization;
  const wm_canonical_live_action_schema *action_schema;
  const wm_presealed_embodiment_adapter_manifest *adapter_manifest;
  const wm_live_embodiment_action_interface *interface_descriptor;
  const wm_live_action_dimension_registry *registry;
} wm_live_action_dimensional_semantics_request;

typedef struct wm_live_action_dimensional_semantics_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t bound, abstained, abstention_reason, revision;
  uint32_t target_class, action_dimension, descriptor_count;
  uint32_t lineage_valid, registry_valid, action_dimension_valid;
  uint32_t state_dimension_valid, torque_channel_count, force_channel_count;
  uint32_t normalized_channel_count, virtual_opaque_channel_count;
  uint32_t proposal_only, unit_conversion_proven, calibration_correctness_proven;
  uint32_t dynamics_proven, actuator_feasible, collision_free;
  uint32_t runtime_active, controller_authorized, policy_authorized;
  uint32_t hardware_approved, safety_authorized, deployment_authorized;
  uint32_t execution_authorized, reserved0;
  uint64_t evidence_hash, semantics_id, provenance_hash;
  uint64_t binding_identity, binding_id;
  uint64_t materialization_identity, materialization_id;
  uint64_t action_schema_identity, adapter_manifest_identity;
  uint64_t interface_identity, interface_id, registry_identity, registry_id;
  uint64_t embodiment_id, action_space_id, target_action_schema_identity;
  wm_live_action_dimension_descriptor descriptors[WM_ADAPTER_MAX_CHANNELS];
} wm_live_action_dimensional_semantics_certificate;

typedef struct wm_live_action_dimensional_semantics_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t bound, abstained, abstention_reason, proposal_only;
  uint32_t target_class, action_dimension, descriptor_count;
  uint32_t lineage_valid, registry_valid, action_dimension_valid;
  uint32_t state_dimension_valid, torque_channel_count, force_channel_count;
  uint32_t normalized_channel_count, virtual_opaque_channel_count;
  uint32_t actuator_feasible, collision_free, runtime_active;
  uint32_t controller_authorized, hardware_approved, safety_authorized;
  uint32_t execution_authorized;
  uint64_t semantics_id, binding_id, materialization_id, registry_id;
  uint64_t embodiment_id, action_space_id;
} wm_live_action_dimensional_semantics_summary;

WM_KIN_API uint32_t wm_bind_live_action_dimensional_semantics(
    const wm_live_action_dimensional_semantics_request *,
    wm_live_action_dimensional_semantics_certificate *,
    wm_live_action_dimensional_semantics_summary *);

#ifdef __cplusplus
}
#endif
#endif
