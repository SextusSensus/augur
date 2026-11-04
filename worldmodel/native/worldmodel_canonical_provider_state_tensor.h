#ifndef WORLDMODEL_CANONICAL_PROVIDER_STATE_TENSOR_H
#define WORLDMODEL_CANONICAL_PROVIDER_STATE_TENSOR_H

#include "worldmodel_offline_portable_inference_session.h"
#include "worldmodel_structured_observation_world_state_ingress.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_CANONICAL_PROVIDER_STATE_TENSOR_ABI_VERSION UINT32_C(197)
#define WM_PROVIDER_STATE_STATISTIC_NOMINAL UINT32_C(1)
#define WM_PROVIDER_STATE_STATISTIC_LOWER UINT32_C(2)
#define WM_PROVIDER_STATE_STATISTIC_UPPER UINT32_C(3)
#define WM_PROVIDER_STATE_STATISTIC_WIDTH UINT32_C(4)
#define WM_PROVIDER_STATE_TENSOR_MATERIALIZED UINT32_C(1)
#define WM_PROVIDER_STATE_TENSOR_ABSTAINED UINT32_C(2)
#define WM_PROVIDER_STATE_TENSOR_ABSTAIN_INGRESS UINT32_C(1)
#define WM_PROVIDER_STATE_TENSOR_ABSTAIN_CHANNEL UINT32_C(2)

typedef struct wm_provider_state_feature_mapping {
  uint32_t struct_size, abi_version, tensor_index, statistic;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint64_t entity_id;
  double offset, scale;
} wm_provider_state_feature_mapping;

typedef struct wm_provider_state_tensor_schema {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t state_dimension, memory_dimension, numerical_mode, tensor_layout;
  uint32_t missing_data_policy, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, schema_id, provenance_hash, sealing_identity;
  wm_provider_state_feature_mapping features[WM_OFFLINE_INFERENCE_MAX_VALUES];
} wm_provider_state_tensor_schema;

typedef struct wm_canonical_provider_state_tensor_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t step_index, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, materialization_id, provenance_hash;
  uint64_t expected_ingress_identity, expected_schema_identity;
  const wm_structured_observation_ingress_certificate *ingress;
  const wm_provider_state_tensor_schema *schema;
  double memory_in[WM_OFFLINE_INFERENCE_MAX_VALUES];
} wm_canonical_provider_state_tensor_request;

typedef struct wm_canonical_provider_state_tensor_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t materialized, abstained, abstention_reason, revision;
  uint32_t state_dimension, memory_dimension, mapped_feature_count;
  uint32_t exact_channel_identity, affine_transform_verified;
  uint32_t finite_output, canonical_tensor_order;
  uint32_t perception_correctness_proven, feature_sufficiency_proven;
  uint32_t dynamics_model_validated, causality_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t safety_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, materialization_id, provenance_hash;
  uint64_t ingress_identity, ingress_id, schema_identity, schema_id;
  uint64_t input_content_identity;
  wm_offline_inference_provider_input provider_input;
} wm_canonical_provider_state_tensor_certificate;

typedef struct wm_canonical_provider_state_tensor_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t materialized, abstained, abstention_reason, proposal_only;
  uint32_t state_dimension, memory_dimension, mapped_feature_count;
  uint32_t perception_correctness_proven, feature_sufficiency_proven;
  uint32_t dynamics_model_validated, causality_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t safety_authorized, execution_authorized;
  uint64_t materialization_id, ingress_id, schema_id;
} wm_canonical_provider_state_tensor_summary;

WM_KIN_API uint32_t wm_materialize_canonical_provider_state_tensor(
    const wm_canonical_provider_state_tensor_request *,
    wm_canonical_provider_state_tensor_certificate *,
    wm_canonical_provider_state_tensor_summary *);

#ifdef __cplusplus
}
#endif
#endif
