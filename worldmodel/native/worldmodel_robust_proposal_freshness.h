#ifndef WORLDMODEL_ROBUST_PROPOSAL_FRESHNESS_H
#define WORLDMODEL_ROBUST_PROPOSAL_FRESHNESS_H

#include "worldmodel_unique_robust_proposal.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ROBUST_PROPOSAL_FRESHNESS_ABI_VERSION UINT32_C(103)
#define WM_ROBUST_PROPOSAL_CURRENT UINT32_C(1)
#define WM_ROBUST_PROPOSAL_STALE_OR_ABSTAINED UINT32_C(2)
#define WM_ROBUST_FRESHNESS_TIME_UNIT_TICK UINT32_C(1)

typedef struct wm_robust_proposal_freshness_request {
  uint32_t struct_size, abi_version, proposal_only, freshness_revision;
  uint32_t time_unit, reserved0;
  uint64_t freshness_evidence_hash, freshness_id, freshness_provenance_hash;
  uint64_t episode_id, state_identity, observation_id, observation_clock_domain_id;
  uint64_t observation_time, evaluation_time, maximum_age;
  uint64_t expected_proposal_identity;
  const wm_unique_robust_proposal_certificate* proposal;
} wm_robust_proposal_freshness_request;

typedef struct wm_robust_proposal_freshness_certificate {
  uint32_t struct_size, abi_version, accepted, status, current, abstained;
  uint32_t freshness_revision, time_unit, clock_match, upstream_proposed;
  uint32_t reserved0, reserved1;
  uint64_t freshness_evidence_hash, freshness_id, freshness_provenance_hash;
  uint64_t episode_id, state_identity, observation_id, observation_clock_domain_id;
  uint64_t observation_time, evaluation_time, maximum_age, age;
  uint64_t proposal_identity, proposal_id, candidate_id, context_identity;
  uint64_t objective_id, constraint_semantics_id, embodiment_id, action_space_id;
  uint64_t proposal_clock_domain_id;
  wm_unique_robust_proposal_certificate proposal;
} wm_robust_proposal_freshness_certificate;

typedef struct wm_robust_proposal_freshness_summary {
  uint32_t struct_size, abi_version, status, accepted, current, abstained, proposal_only;
  uint32_t time_unit, clock_match, upstream_proposed;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t action_selection_authorized, ranking_authorized, policy_authorized;
  uint32_t safety_authorized;
  uint64_t freshness_id, episode_id, state_identity, observation_id;
  uint64_t observation_clock_domain_id, age, candidate_id;
} wm_robust_proposal_freshness_summary;

WM_KIN_API uint32_t wm_bind_robust_proposal_freshness(
    const wm_robust_proposal_freshness_request*,
    wm_robust_proposal_freshness_certificate*,
    wm_robust_proposal_freshness_summary*);

#ifdef __cplusplus
}
#endif
#endif
