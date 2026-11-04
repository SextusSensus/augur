#ifndef WORLDMODEL_LIVE_EMBODIMENT_ACTION_MATERIALIZATION_H
#define WORLDMODEL_LIVE_EMBODIMENT_ACTION_MATERIALIZATION_H

#include "worldmodel_authenticated_live_provider_inference.h"
#include "worldmodel_embodiment_adapter_conformance.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_EMBODIMENT_ACTION_ABI_VERSION UINT32_C(199)
#define WM_LIVE_EMBODIMENT_ACTION_MATERIALIZED UINT32_C(1)
#define WM_LIVE_EMBODIMENT_ACTION_ABSTAINED UINT32_C(2)
#define WM_LIVE_EMBODIMENT_ACTION_ABSTAIN_UNAVAILABLE UINT32_C(1)
#define WM_LIVE_EMBODIMENT_ACTION_ABSTAIN_BOUNDS UINT32_C(2)

typedef struct wm_live_embodiment_action_axis {
  uint32_t struct_size, abi_version, target_index, action_kind;
  uint32_t target_unit, reserved0, reserved1, reserved2;
  uint64_t channel_id;
} wm_live_embodiment_action_axis;

typedef struct wm_live_embodiment_action_interface {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t available, target_class, action_dimension, reserved0;
  uint64_t evidence_hash, interface_id, provenance_hash, sealing_identity;
  uint64_t adapter_manifest_identity, adapter_conformance_identity;
  uint64_t canonical_action_schema_identity, target_action_schema_identity;
  uint64_t registered_canonical_action_schema_identity;
  uint64_t embodiment_id, action_space_id;
  wm_live_embodiment_action_axis axes[WM_ADAPTER_MAX_CHANNELS];
} wm_live_embodiment_action_interface;

typedef struct wm_live_embodiment_action_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, materialization_id, provenance_hash;
  uint64_t expected_inference_identity, expected_action_schema_identity;
  uint64_t expected_adapter_manifest_identity;
  uint64_t expected_adapter_conformance_identity;
  uint64_t expected_interface_identity;
  const wm_authenticated_live_provider_inference_certificate *inference;
  const wm_canonical_live_action_schema *action_schema;
  const wm_presealed_embodiment_adapter_manifest *adapter_manifest;
  const wm_embodiment_adapter_conformance_certificate *adapter_conformance;
  const wm_live_embodiment_action_interface *interface_descriptor;
} wm_live_embodiment_action_request;

typedef struct wm_live_embodiment_action_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t materialized, abstained, abstention_reason, revision;
  uint32_t target_class, action_dimension, adapter_conformant;
  uint32_t mapping_bijective, finite_values, bounds_respected;
  uint32_t proposal_only, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, materialization_id, provenance_hash;
  uint64_t inference_identity, inference_id, provider_result_identity;
  uint64_t action_schema_identity, adapter_manifest_identity;
  uint64_t registered_action_schema_identity;
  uint64_t adapter_conformance_identity, interface_identity, interface_id;
  uint64_t embodiment_id, action_space_id, target_action_schema_identity;
  uint64_t source_coordinate_ids[WM_ADAPTER_MAX_CHANNELS];
  uint64_t channel_ids[WM_ADAPTER_MAX_CHANNELS];
  uint32_t action_kinds[WM_ADAPTER_MAX_CHANNELS];
  uint32_t target_units[WM_ADAPTER_MAX_CHANNELS];
  double values[WM_ADAPTER_MAX_CHANNELS];
  double lower_bounds[WM_ADAPTER_MAX_CHANNELS];
  double upper_bounds[WM_ADAPTER_MAX_CHANNELS];
} wm_live_embodiment_action_certificate;

typedef struct wm_live_embodiment_action_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t materialized, abstained, abstention_reason, proposal_only;
  uint32_t target_class, action_dimension, adapter_conformant;
  uint32_t bounds_respected, runtime_active, controller_authorized;
  uint32_t hardware_approved, safety_authorized, execution_authorized;
  uint64_t materialization_id, inference_id, interface_id;
  uint64_t embodiment_id, action_space_id, target_action_schema_identity;
} wm_live_embodiment_action_summary;

WM_KIN_API uint32_t wm_materialize_live_embodiment_action(
    const wm_live_embodiment_action_request *,
    wm_live_embodiment_action_certificate *,
    wm_live_embodiment_action_summary *);

#ifdef __cplusplus
}
#endif
#endif
