#ifndef WORLDMODEL_LIVE_ACTION_STATE_SEMANTIC_BINDING_H
#define WORLDMODEL_LIVE_ACTION_STATE_SEMANTIC_BINDING_H

#include "worldmodel_live_temporal_action_feasibility.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_ACTION_STATE_SEMANTIC_BINDING_ABI_VERSION UINT32_C(202)
#define WM_LIVE_ACTION_STATE_SEMANTICS_BOUND UINT32_C(1)
#define WM_LIVE_ACTION_STATE_SEMANTICS_ABSTAINED UINT32_C(2)
#define WM_LIVE_ACTION_STATE_SEMANTICS_ABSTAIN_LINEAGE UINT32_C(1)
#define WM_LIVE_ACTION_STATE_SEMANTICS_ABSTAIN_STATE UINT32_C(2)
#define WM_LIVE_ACTION_STATE_RELATION_DIRECT UINT32_C(1)
#define WM_LIVE_ACTION_STATE_RELATION_NO_STANDARD_ANALOG UINT32_C(2)

typedef struct wm_live_action_state_relation {
  uint32_t struct_size, abi_version, target_index, action_kind;
  uint32_t relation_kind, entity_kind, quantity_kind, component_index;
  uint32_t canonical_unit, target_unit, reserved0, reserved1;
  uint64_t source_coordinate_id, target_channel_id, entity_id;
  double canonical_nominal, canonical_lower, canonical_upper;
  double target_nominal, target_lower, target_upper;
  double action_sign, action_scale;
} wm_live_action_state_relation;

typedef struct wm_live_action_state_semantic_binding_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, binding_id, provenance_hash;
  uint64_t expected_feasibility_identity, expected_materialization_identity;
  uint64_t expected_revalidation_identity, expected_inference_identity;
  uint64_t expected_action_schema_identity, expected_current_ingress_identity;
  uint64_t expected_adapter_manifest_identity, expected_interface_identity;
  const wm_live_temporal_action_feasibility_certificate *feasibility;
  const wm_live_embodiment_action_certificate *materialization;
  const wm_live_proposal_state_revalidation_certificate *revalidation;
  const wm_authenticated_live_provider_inference_certificate *inference;
  const wm_canonical_live_action_schema *action_schema;
  const wm_structured_observation_ingress_certificate *current_ingress;
  const wm_presealed_embodiment_adapter_manifest *adapter_manifest;
  const wm_live_embodiment_action_interface *interface_descriptor;
} wm_live_action_state_semantic_binding_request;

typedef struct wm_live_action_state_semantic_binding_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t bound, abstained, abstention_reason, revision;
  uint32_t target_class, action_dimension, direct_relation_count;
  uint32_t no_standard_analog_count, lineage_valid, mapping_valid;
  uint32_t state_semantics_valid, finite_transform, proposal_only;
  uint32_t dynamics_proven, causality_proven, collision_free;
  uint32_t runtime_active, controller_authorized, policy_authorized;
  uint32_t hardware_approved, safety_authorized, deployment_authorized;
  uint32_t execution_authorized, reserved0, reserved1;
  uint64_t evidence_hash, binding_id, provenance_hash;
  uint64_t feasibility_identity, feasibility_id;
  uint64_t materialization_identity, materialization_id;
  uint64_t revalidation_identity, revalidation_id;
  uint64_t inference_identity, inference_id, action_schema_identity;
  uint64_t current_ingress_identity, current_ingress_id;
  uint64_t current_snapshot_identity, current_snapshot_id;
  uint64_t adapter_manifest_identity, adapter_manifest_id;
  uint64_t interface_identity, interface_id;
  uint64_t embodiment_id, action_space_id, target_action_schema_identity;
  uint64_t clock_domain_id, current_tick;
  wm_live_action_state_relation relations[WM_ADAPTER_MAX_CHANNELS];
} wm_live_action_state_semantic_binding_certificate;

typedef struct wm_live_action_state_semantic_binding_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t bound, abstained, abstention_reason, proposal_only;
  uint32_t target_class, action_dimension, direct_relation_count;
  uint32_t no_standard_analog_count, lineage_valid, mapping_valid;
  uint32_t state_semantics_valid, finite_transform, dynamics_proven;
  uint32_t collision_free, runtime_active, controller_authorized;
  uint32_t hardware_approved, safety_authorized, execution_authorized;
  uint64_t binding_id, feasibility_id, materialization_id, revalidation_id;
  uint64_t current_snapshot_id, embodiment_id, action_space_id, current_tick;
} wm_live_action_state_semantic_binding_summary;

WM_KIN_API uint32_t wm_bind_live_action_state_semantics(
    const wm_live_action_state_semantic_binding_request *,
    wm_live_action_state_semantic_binding_certificate *,
    wm_live_action_state_semantic_binding_summary *);

#ifdef __cplusplus
}
#endif
#endif
