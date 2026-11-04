#ifndef WORLDMODEL_AUTHENTICATED_LIVE_PROVIDER_INFERENCE_H
#define WORLDMODEL_AUTHENTICATED_LIVE_PROVIDER_INFERENCE_H

#include "worldmodel_authenticated_provider_activation_session.h"
#include "worldmodel_canonical_provider_state_tensor.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_AUTHENTICATED_LIVE_INFERENCE_ABI_VERSION UINT32_C(198)
#define WM_LIVE_ACTION_KIND_POSITION UINT32_C(1)
#define WM_LIVE_ACTION_KIND_VELOCITY UINT32_C(2)
#define WM_LIVE_ACTION_KIND_EFFORT UINT32_C(3)
#define WM_LIVE_ACTION_KIND_GRIPPER UINT32_C(4)
#define WM_LIVE_ACTION_KIND_VIRTUAL_CONTROL UINT32_C(5)
#define WM_LIVE_INFERENCE_COMPLETE UINT32_C(1)
#define WM_LIVE_INFERENCE_ABSTAINED UINT32_C(2)
#define WM_LIVE_INFERENCE_ABSTAIN_INPUT UINT32_C(1)
#define WM_LIVE_INFERENCE_ABSTAIN_TRUST UINT32_C(2)
#define WM_LIVE_INFERENCE_ABSTAIN_CONTAINMENT UINT32_C(3)
#define WM_LIVE_INFERENCE_ABSTAIN_PROTOCOL UINT32_C(4)
#define WM_LIVE_INFERENCE_ABSTAIN_PROVIDER UINT32_C(5)
#define WM_LIVE_INFERENCE_ABSTAIN_TIMEOUT UINT32_C(6)
#define WM_LIVE_INFERENCE_ABSTAIN_REPLAY UINT32_C(7)

typedef struct wm_live_action_coordinate {
  uint32_t struct_size, abi_version, action_index, action_kind;
  uint32_t entity_kind, component_index, unit, reserved0;
  uint64_t entity_id, coordinate_id;
  double lower_bound, upper_bound;
} wm_live_action_coordinate;

typedef struct wm_canonical_live_action_schema {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t action_dimension, numerical_mode, tensor_layout, reserved0;
  uint64_t evidence_hash, schema_id, provenance_hash, sealing_identity;
  wm_live_action_coordinate coordinates[WM_OFFLINE_INFERENCE_MAX_VALUES];
} wm_canonical_live_action_schema;

typedef struct wm_authenticated_live_provider_inference_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t target_class, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, inference_id, provenance_hash;
  uint64_t session_identity, request_identity, request_sequence;
  uint64_t expected_tensor_identity, expected_action_schema_identity;
  uint64_t expected_binding_identity, expected_manifest_identity;
  uint64_t expected_process_request_identity, expected_plugin_descriptor_identity;
  const wm_canonical_provider_state_tensor_certificate *tensor;
  const wm_canonical_live_action_schema *action_schema;
  const wm_authenticated_provider_bundle_binding *binding;
  const wm_authenticated_provider_activation_manifest *activation_manifest;
  const wm_provider_process_request *process_request;
} wm_authenticated_live_provider_inference_request;

typedef struct wm_authenticated_live_provider_inference_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t target_class, tensor_valid, action_schema_valid, binding_valid;
  uint32_t exact_worker_used, worker_launched, request_sent, response_received;
  uint32_t sequence_valid, length_valid, digest_valid, canaries_valid;
  uint32_t dimensions_valid, finite_result, canonical_unused_zero;
  uint32_t worker_exited, worker_reaped, resources_accounted;
  uint32_t lock_closed_exactly_once, proposal_only;
  uint32_t controller_authorized, hardware_approved, execution_authorized;
  uint32_t provider_quality_proven, physical_correctness_proven;
  uint32_t realtime_guarantee_proven, safety_proven, deployment_authorized;
  uint32_t reserved0, reserved1;
  uint64_t evidence_hash, inference_id, provenance_hash;
  uint64_t session_identity, request_identity, request_sequence;
  uint64_t tensor_identity, input_content_identity, action_schema_identity;
  uint64_t binding_identity, manifest_identity, process_request_identity;
  uint64_t plugin_descriptor_identity, provider_identity, bundle_identity;
  uint64_t process_identity, result_identity, provider_state_identity;
  uint64_t elapsed_time_ns, peak_memory_bytes;
  wm_offline_inference_provider_output proposal;
  unsigned char provider_state_sha256[WM_PROVIDER_PROCESS_SHA256_BYTES];
} wm_authenticated_live_provider_inference_certificate;

typedef struct wm_authenticated_live_provider_inference_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, abstention_reason, proposal_only;
  uint32_t target_class, exact_worker_used, protocol_valid, finite_result;
  uint32_t worker_reaped, controller_authorized, hardware_approved;
  uint32_t execution_authorized, safety_proven, deployment_authorized;
  uint64_t inference_id, session_identity, request_identity, request_sequence;
  uint64_t provider_identity, bundle_identity, result_identity;
} wm_authenticated_live_provider_inference_summary;

/* The execution entry point is intentionally added only when both OS backends satisfy
 * the preregistered lifecycle. */
WM_KIN_API uint32_t wm_run_authenticated_live_provider_inference(
    const wm_authenticated_live_provider_inference_request *,
    wm_authenticated_live_provider_inference_certificate *,
    wm_authenticated_live_provider_inference_summary *);

#ifdef __cplusplus
}
#endif
#endif
