#ifndef WORLDMODEL_LIVE_PROPOSAL_STATE_REVALIDATION_H
#define WORLDMODEL_LIVE_PROPOSAL_STATE_REVALIDATION_H

#include "worldmodel_live_embodiment_action_materialization.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_PROPOSAL_STATE_REVALIDATION_ABI_VERSION UINT32_C(200)
#define WM_LIVE_PROPOSAL_STATE_CURRENT UINT32_C(1)
#define WM_LIVE_PROPOSAL_STATE_ABSTAINED UINT32_C(2)
#define WM_LIVE_PROPOSAL_STATE_ABSTAIN_STALE UINT32_C(1)
#define WM_LIVE_PROPOSAL_STATE_ABSTAIN_DRIFT UINT32_C(2)
#define WM_LIVE_PROPOSAL_STATE_ABSTAIN_MISSING UINT32_C(3)
#define WM_LIVE_PROPOSAL_STATE_ABSTAIN_PERSISTED UINT32_C(4)
#define WM_LIVE_PROPOSAL_STATE_ABSTAIN_LINEAGE UINT32_C(5)

typedef struct wm_live_state_validity_channel {
  uint32_t struct_size, abi_version, entity_kind, quantity_kind;
  uint32_t component_index, unit, reserved0, reserved1;
  uint64_t entity_id;
  double maximum_endpoint_drift;
} wm_live_state_validity_channel;

typedef struct wm_live_proposal_state_validity_policy {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t critical_channel_count, require_direct_observation;
  uint32_t reserved0, reserved1;
  uint64_t evidence_hash, policy_id, provenance_hash, sealing_identity;
  uint64_t maximum_age_ticks;
  wm_live_state_validity_channel channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
} wm_live_proposal_state_validity_policy;

typedef struct wm_live_proposal_state_revalidation_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, revalidation_id, provenance_hash;
  uint64_t expected_materialization_identity, expected_inference_identity;
  uint64_t expected_tensor_identity, expected_source_ingress_identity;
  uint64_t expected_current_ingress_identity, expected_policy_identity;
  const wm_live_embodiment_action_certificate *materialization;
  const wm_authenticated_live_provider_inference_certificate *inference;
  const wm_canonical_provider_state_tensor_certificate *tensor;
  const wm_structured_observation_ingress_certificate *source_ingress;
  const wm_structured_observation_ingress_certificate *current_ingress;
  const wm_live_proposal_state_validity_policy *policy;
} wm_live_proposal_state_revalidation_request;

typedef struct wm_live_proposal_state_revalidation_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t revalidated, current, abstained, abstention_reason;
  uint32_t revision, target_class, critical_channel_count;
  uint32_t evaluated_channel_count, lineage_valid, clock_valid;
  uint32_t age_valid, state_drift_valid, direct_observation_valid;
  uint32_t proposal_only, runtime_active, controller_authorized;
  uint32_t policy_authorized, hardware_approved, safety_authorized;
  uint32_t deployment_authorized, execution_authorized, reserved0;
  uint64_t evidence_hash, revalidation_id, provenance_hash;
  uint64_t materialization_identity, materialization_id;
  uint64_t inference_identity, inference_id, tensor_identity;
  uint64_t tensor_materialization_id, source_ingress_identity;
  uint64_t source_ingress_id, source_snapshot_identity, source_snapshot_id;
  uint64_t current_ingress_identity, current_ingress_id;
  uint64_t current_snapshot_identity, current_snapshot_id;
  uint64_t policy_identity, policy_id, embodiment_id, action_space_id;
  uint64_t live_state_identity, clock_domain_id, source_tick, current_tick;
  uint64_t age_ticks, limiting_entity_id;
  uint32_t limiting_entity_kind, limiting_quantity_kind;
  uint32_t limiting_component_index, limiting_unit;
  double maximum_observed_endpoint_drift, limiting_allowed_endpoint_drift;
} wm_live_proposal_state_revalidation_certificate;

typedef struct wm_live_proposal_state_revalidation_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t revalidated, current, abstained, abstention_reason;
  uint32_t proposal_only, target_class, critical_channel_count;
  uint32_t lineage_valid, clock_valid, age_valid, state_drift_valid;
  uint32_t direct_observation_valid, runtime_active, controller_authorized;
  uint32_t hardware_approved, safety_authorized, execution_authorized;
  uint64_t revalidation_id, materialization_id, inference_id;
  uint64_t source_snapshot_id, current_snapshot_id, policy_id;
  uint64_t embodiment_id, action_space_id, current_tick, age_ticks;
} wm_live_proposal_state_revalidation_summary;

WM_KIN_API uint32_t wm_revalidate_live_proposal_state(
    const wm_live_proposal_state_revalidation_request *,
    wm_live_proposal_state_revalidation_certificate *,
    wm_live_proposal_state_revalidation_summary *);

#ifdef __cplusplus
}
#endif
#endif
