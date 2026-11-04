#ifndef WORLDMODEL_ROBUST_LIVE_STATE_REVALIDATION_H
#define WORLDMODEL_ROBUST_LIVE_STATE_REVALIDATION_H

#include "worldmodel_robust_proposal_freshness.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBUST_LIVE_STATE_REVALIDATION_ABI_VERSION UINT32_C(104)
#define WM_ROBUST_LIVE_STATE_REVALIDATED UINT32_C(1)
#define WM_ROBUST_LIVE_STATE_ABSTAINED UINT32_C(2)

typedef struct wm_robust_live_state_revalidation_request {
  uint32_t struct_size, abi_version, proposal_only, revalidation_revision;
  uint32_t reserved0, reserved1;
  uint64_t revalidation_evidence_hash, revalidation_id, revalidation_provenance_hash;
  uint64_t live_episode_id, live_state_identity, live_observation_id;
  uint64_t live_clock_domain_id, live_sample_time;
  uint64_t expected_freshness_identity;
  const wm_robust_proposal_freshness_certificate* freshness;
} wm_robust_live_state_revalidation_request;

typedef struct wm_robust_live_state_revalidation_certificate {
  uint32_t struct_size, abi_version, accepted, status, revalidated, abstained;
  uint32_t revalidation_revision, episode_match, state_match;
  uint32_t observation_nondecreasing, clock_match, time_match;
  uint32_t upstream_current, reserved0;
  uint64_t revalidation_evidence_hash, revalidation_id, revalidation_provenance_hash;
  uint64_t live_episode_id, live_state_identity, live_observation_id;
  uint64_t live_clock_domain_id, live_sample_time;
  uint64_t freshness_identity, freshness_id, candidate_id, context_identity;
  uint64_t objective_id, constraint_semantics_id, embodiment_id, action_space_id;
  wm_robust_proposal_freshness_certificate freshness;
} wm_robust_live_state_revalidation_certificate;

typedef struct wm_robust_live_state_revalidation_summary {
  uint32_t struct_size, abi_version, status, accepted, revalidated, abstained, proposal_only;
  uint32_t episode_match, state_match, observation_nondecreasing, clock_match, time_match;
  uint32_t upstream_current, runtime_active, hardware_approved, execution_authorized;
  uint32_t action_selection_authorized, ranking_authorized, policy_authorized, safety_authorized;
  uint64_t revalidation_id, live_episode_id, live_state_identity, live_observation_id;
  uint64_t live_clock_domain_id, live_sample_time, candidate_id;
} wm_robust_live_state_revalidation_summary;

WM_KIN_API uint32_t wm_revalidate_robust_live_state(
    const wm_robust_live_state_revalidation_request*,
    wm_robust_live_state_revalidation_certificate*,
    wm_robust_live_state_revalidation_summary*);

#ifdef __cplusplus
}
#endif
#endif
