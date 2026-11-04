#ifndef WORLDMODEL_VERIFIED_CLOCK_LINEAGE_JOIN_H
#define WORLDMODEL_VERIFIED_CLOCK_LINEAGE_JOIN_H

#include "worldmodel_robust_temporal_slew_envelope.h"
#include "worldmodel_robust_live_state_revalidation.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_VERIFIED_CLOCK_LINEAGE_JOIN_ABI_VERSION UINT32_C(109)
#define WM_CLOCK_LINEAGE_JOIN_VERIFIED UINT32_C(1)
#define WM_CLOCK_LINEAGE_JOIN_ABSTAINED UINT32_C(2)

typedef struct wm_verified_clock_lineage_join_request {
  uint32_t struct_size, abi_version, proposal_only, join_revision;
  uint32_t reserved0, reserved1;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t expected_slew_identity, expected_revalidation_identity;
  uint64_t declared_slew_sample_time;
  const wm_robust_temporal_slew_envelope_certificate* slew;
  const wm_robust_live_state_revalidation_certificate* revalidation;
} wm_verified_clock_lineage_join_request;

typedef struct wm_verified_clock_lineage_join_certificate {
  uint32_t struct_size, abi_version, accepted, status, verified, abstained;
  uint32_t join_revision, slew_feasible, live_revalidated;
  uint32_t candidate_match, context_match, embodiment_match, action_space_match;
  uint32_t live_state_match, clock_match, sample_time_match, reserved0;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t slew_identity, slew_id, revalidation_identity, revalidation_id;
  uint64_t candidate_id, context_identity, embodiment_id, action_space_id;
  uint64_t live_state_identity, verified_clock_domain_id, verified_sample_time;
} wm_verified_clock_lineage_join_certificate;

typedef struct wm_verified_clock_lineage_join_summary {
  uint32_t struct_size, abi_version, status, accepted, verified, abstained, proposal_only;
  uint32_t limiter_authorized, controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t join_id, candidate_id, live_state_identity, verified_clock_domain_id;
} wm_verified_clock_lineage_join_summary;

WM_KIN_API uint32_t wm_join_verified_clock_lineage(
    const wm_verified_clock_lineage_join_request*,
    wm_verified_clock_lineage_join_certificate*,
    wm_verified_clock_lineage_join_summary*);

#ifdef __cplusplus
}
#endif
#endif
