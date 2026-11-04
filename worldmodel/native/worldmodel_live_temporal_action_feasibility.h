#ifndef WORLDMODEL_LIVE_TEMPORAL_ACTION_FEASIBILITY_H
#define WORLDMODEL_LIVE_TEMPORAL_ACTION_FEASIBILITY_H

#include "worldmodel_live_proposal_state_revalidation.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_LIVE_TEMPORAL_ACTION_FEASIBILITY_ABI_VERSION UINT32_C(201)
#define WM_LIVE_TEMPORAL_ACTION_FEASIBLE UINT32_C(1)
#define WM_LIVE_TEMPORAL_ACTION_ABSTAINED UINT32_C(2)
#define WM_LIVE_TEMPORAL_ACTION_ABSTAIN_REFERENCE UINT32_C(1)
#define WM_LIVE_TEMPORAL_ACTION_ABSTAIN_STALE UINT32_C(2)
#define WM_LIVE_TEMPORAL_ACTION_ABSTAIN_LINEAGE UINT32_C(3)
#define WM_LIVE_TEMPORAL_ACTION_ABSTAIN_SLEW UINT32_C(4)

typedef struct wm_live_prior_action_reference {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t available, target_class, action_dimension, reserved0;
  uint64_t evidence_hash, reference_id, provenance_hash, sealing_identity;
  uint64_t embodiment_id, action_space_id, target_action_schema_identity;
  uint64_t clock_domain_id, reference_tick;
  uint64_t channel_ids[WM_ADAPTER_MAX_CHANNELS];
  uint32_t action_kinds[WM_ADAPTER_MAX_CHANNELS];
  uint32_t target_units[WM_ADAPTER_MAX_CHANNELS];
  double values[WM_ADAPTER_MAX_CHANNELS];
} wm_live_prior_action_reference;

typedef struct wm_live_action_slew_channel {
  uint32_t struct_size, abi_version, action_kind, target_unit;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t channel_id;
  double maximum_slew_per_second;
} wm_live_action_slew_channel;

typedef struct wm_live_action_slew_policy {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t channel_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, policy_id, provenance_hash, sealing_identity;
  uint64_t maximum_reference_age_ticks;
  double seconds_per_tick;
  wm_live_action_slew_channel channels[WM_ADAPTER_MAX_CHANNELS];
} wm_live_action_slew_policy;

typedef struct wm_live_temporal_action_feasibility_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, feasibility_id, provenance_hash;
  uint64_t expected_materialization_identity;
  uint64_t expected_revalidation_identity;
  uint64_t expected_reference_identity, expected_policy_identity;
  const wm_live_embodiment_action_certificate *materialization;
  const wm_live_proposal_state_revalidation_certificate *revalidation;
  const wm_live_prior_action_reference *reference;
  const wm_live_action_slew_policy *policy;
} wm_live_temporal_action_feasibility_request;

typedef struct wm_live_temporal_action_feasibility_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t evaluated, feasible, abstained, abstention_reason;
  uint32_t revision, target_class, channel_count, proposal_only;
  uint32_t lineage_valid, clock_valid, age_valid, channel_set_valid;
  uint32_t slew_valid, runtime_active, limiter_authorized;
  uint32_t controller_authorized, policy_authorized, hardware_approved;
  uint32_t safety_authorized, deployment_authorized, execution_authorized;
  uint32_t reserved0;
  uint64_t evidence_hash, feasibility_id, provenance_hash;
  uint64_t materialization_identity, materialization_id;
  uint64_t revalidation_identity, revalidation_id;
  uint64_t reference_identity, reference_id, policy_identity, policy_id;
  uint64_t embodiment_id, action_space_id, target_action_schema_identity;
  uint64_t clock_domain_id, reference_tick, current_tick, elapsed_ticks;
  uint64_t limiting_channel_id;
  uint32_t limiting_action_kind, limiting_target_unit, reserved1, reserved2;
  double elapsed_seconds, maximum_slew_ratio;
  double prior_values[WM_ADAPTER_MAX_CHANNELS];
  double proposed_values[WM_ADAPTER_MAX_CHANNELS];
  double allowed_changes[WM_ADAPTER_MAX_CHANNELS];
  double observed_changes[WM_ADAPTER_MAX_CHANNELS];
} wm_live_temporal_action_feasibility_certificate;

typedef struct wm_live_temporal_action_feasibility_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t evaluated, feasible, abstained, abstention_reason;
  uint32_t proposal_only, target_class, channel_count, lineage_valid;
  uint32_t clock_valid, age_valid, channel_set_valid, slew_valid;
  uint32_t runtime_active, limiter_authorized, controller_authorized;
  uint32_t hardware_approved, safety_authorized, execution_authorized;
  uint64_t feasibility_id, materialization_id, revalidation_id;
  uint64_t reference_id, policy_id, embodiment_id, action_space_id;
  uint64_t elapsed_ticks, limiting_channel_id;
  double elapsed_seconds, maximum_slew_ratio;
} wm_live_temporal_action_feasibility_summary;

WM_KIN_API uint32_t wm_evaluate_live_temporal_action_feasibility(
    const wm_live_temporal_action_feasibility_request *,
    wm_live_temporal_action_feasibility_certificate *,
    wm_live_temporal_action_feasibility_summary *);

#ifdef __cplusplus
}
#endif
#endif
