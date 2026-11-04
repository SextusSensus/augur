#ifndef WORLDMODEL_CURRENT_TIME_PERSISTENCE_QUALIFIED_ACTION_JOIN_H
#define WORLDMODEL_CURRENT_TIME_PERSISTENCE_QUALIFIED_ACTION_JOIN_H

#include "worldmodel_persistence_qualified_robust_action_context_join.h"
#include "worldmodel_exact_current_time_freshness.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_CURRENT_TIME_PERSISTENCE_QUALIFIED_ACTION_JOIN_ABI_VERSION UINT32_C(148)
#define WM_CURRENT_PERSISTENT_ACTION_COMPLETE UINT32_C(1)
#define WM_CURRENT_PERSISTENT_ACTION_CURRENT UINT32_C(1)
#define WM_CURRENT_PERSISTENT_ACTION_ABSTAINED UINT32_C(2)
#define WM_CURRENT_PERSISTENT_ABSTAIN_UPSTREAM_ACTION UINT32_C(1)
#define WM_CURRENT_PERSISTENT_ABSTAIN_CLOCK_MISMATCH UINT32_C(2)
#define WM_CURRENT_PERSISTENT_ABSTAIN_EXPIRED UINT32_C(3)
#define WM_CURRENT_PERSISTENT_ABSTAIN_FRESHNESS_UNAVAILABLE UINT32_C(4)

typedef struct wm_current_time_persistence_qualified_action_join_request {
  uint32_t struct_size, abi_version, proposal_only, join_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t expected_action_join_identity, expected_freshness_identity;
  const wm_persistence_qualified_robust_action_context_join_certificate* action_join;
  const wm_persistence_qualified_robust_action_context_join_summary* action_join_summary;
  const wm_exact_current_time_freshness_certificate* freshness;
  const wm_exact_current_time_freshness_summary* freshness_summary;
} wm_current_time_persistence_qualified_action_join_request;

typedef struct wm_current_time_persistence_qualified_action_join_certificate {
  uint32_t struct_size, abi_version, accepted, status, current, abstained;
  uint32_t join_revision, abstention_reason, required_persistence_threshold;
  uint32_t action_match, physical_context_match, clock_match;
  uint32_t exact_age_verified, control_mode, channel_count, reserved0;
  uint32_t observation_authenticity_proven, oscillator_truth_proven;
  uint32_t minimax_optimality_proven, safety_proven, reserved1;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t action_join_identity, action_join_id, reconstruction_id;
  uint64_t freshness_identity, freshness_id, freshness_proposal_identity;
  uint64_t observation_identity, observation_id, maximum_age_policy_identity;
  uint64_t maximum_age_policy_id, candidate_id, action_context_identity;
  uint64_t live_state_identity, embodiment_id, action_space_id, clock_domain_id;
  uint64_t live_sample_time, current_tick, age_ticks;
  uint64_t seconds_numerator, ticks_denominator;
  uint64_t age_seconds_numerator, age_seconds_denominator;
  uint64_t maximum_age_numerator, maximum_age_denominator;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_current_time_persistence_qualified_action_join_certificate;

typedef struct wm_current_time_persistence_qualified_action_join_summary {
  uint32_t struct_size, abi_version, status, accepted, current, abstained;
  uint32_t proposal_only, abstention_reason, required_persistence_threshold;
  uint32_t action_match, physical_context_match, clock_match;
  uint32_t exact_age_verified, control_mode, channel_count;
  uint32_t observation_authenticity_proven, oscillator_truth_proven;
  uint32_t minimax_optimality_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t join_id, action_join_id, freshness_id, candidate_id;
  uint64_t embodiment_id, action_space_id, live_state_identity, clock_domain_id;
  uint64_t live_sample_time, current_tick;
  uint64_t age_seconds_numerator, age_seconds_denominator;
} wm_current_time_persistence_qualified_action_join_summary;

WM_KIN_API uint32_t wm_join_current_time_persistence_qualified_action(
    const wm_current_time_persistence_qualified_action_join_request*,
    wm_current_time_persistence_qualified_action_join_certificate*,
    wm_current_time_persistence_qualified_action_join_summary*);

#ifdef __cplusplus
}
#endif
#endif

