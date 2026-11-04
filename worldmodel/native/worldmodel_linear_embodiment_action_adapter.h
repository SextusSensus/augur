#ifndef WORLDMODEL_LINEAR_EMBODIMENT_ACTION_ADAPTER_H
#define WORLDMODEL_LINEAR_EMBODIMENT_ACTION_ADAPTER_H

#include "worldmodel_embodiment_adapter_conformance.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LINEAR_EMBODIMENT_ACTION_ADAPTER_ABI_VERSION UINT32_C(236)
#define WM_LINEAR_ADAPTER_MAX_CANONICAL UINT32_C(4)
#define WM_LINEAR_ADAPTER_MAX_TARGET UINT32_C(8)
#define WM_LINEAR_ADAPTER_COMPLETE UINT32_C(1)
#define WM_LINEAR_ADAPTER_ABSTAINED UINT32_C(2)
#define WM_LINEAR_ADAPTER_ABSTAIN_BOUNDS UINT32_C(1)

typedef struct wm_linear_embodiment_action_specification {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t target_class, canonical_dimension, target_dimension, reserved0;
  uint64_t evidence_hash, specification_id, provenance_hash, sealing_identity;
  uint64_t adapter_id, embodiment_id, action_space_id;
  uint64_t canonical_action_schema_identity, target_action_schema_identity;
  double rank_tolerance;
  double matrix[WM_LINEAR_ADAPTER_MAX_TARGET][WM_LINEAR_ADAPTER_MAX_CANONICAL];
  uint64_t target_channel_ids[WM_LINEAR_ADAPTER_MAX_TARGET];
  uint32_t target_units[WM_LINEAR_ADAPTER_MAX_TARGET];
  double target_lower_limits[WM_LINEAR_ADAPTER_MAX_TARGET];
  double target_upper_limits[WM_LINEAR_ADAPTER_MAX_TARGET];
} wm_linear_embodiment_action_specification;

typedef struct wm_linear_embodiment_action_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t canonical_dimension, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, materialization_id, provenance_hash, action_id;
  uint64_t canonical_action_schema_identity, expected_specification_identity;
  double values[WM_LINEAR_ADAPTER_MAX_CANONICAL];
  double lower_bounds[WM_LINEAR_ADAPTER_MAX_CANONICAL];
  double upper_bounds[WM_LINEAR_ADAPTER_MAX_CANONICAL];
  const wm_linear_embodiment_action_specification *specification;
} wm_linear_embodiment_action_request;

typedef struct wm_linear_embodiment_action_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t target_class, canonical_dimension, target_dimension;
  uint32_t finite_mapping, complete_mapping, full_column_rank, bounds_respected;
  uint32_t proposal_only, runtime_active, controller_authorized, safety_authorized;
  uint32_t hardware_approved, deployment_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, materialization_id, provenance_hash, action_id;
  uint64_t specification_identity, specification_id, adapter_id;
  uint64_t embodiment_id, action_space_id;
  uint64_t canonical_action_schema_identity, target_action_schema_identity;
  uint64_t target_channel_ids[WM_LINEAR_ADAPTER_MAX_TARGET];
  uint32_t target_units[WM_LINEAR_ADAPTER_MAX_TARGET];
  double values[WM_LINEAR_ADAPTER_MAX_TARGET];
  double lower_bounds[WM_LINEAR_ADAPTER_MAX_TARGET];
  double upper_bounds[WM_LINEAR_ADAPTER_MAX_TARGET];
} wm_linear_embodiment_action_certificate;

typedef struct wm_linear_embodiment_action_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, abstention_reason, proposal_only;
  uint32_t target_class, canonical_dimension, target_dimension, full_column_rank;
  uint32_t bounds_respected, execution_authorized, reserved0, reserved1;
  uint64_t materialization_id, action_id, adapter_id, embodiment_id, action_space_id;
} wm_linear_embodiment_action_summary;

WM_KIN_API uint32_t wm_apply_linear_embodiment_action_adapter(
    const wm_linear_embodiment_action_request *,
    wm_linear_embodiment_action_certificate *,
    wm_linear_embodiment_action_summary *);

#ifdef __cplusplus
}
#endif
#endif
