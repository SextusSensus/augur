#ifndef WORLDMODEL_EXACT_CLOCK_SCALE_RECEIPT_H
#define WORLDMODEL_EXACT_CLOCK_SCALE_RECEIPT_H

#include "worldmodel_timestamp_derived_temporal_replay.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EXACT_CLOCK_SCALE_RECEIPT_ABI_VERSION UINT32_C(111)
#define WM_EXACT_CLOCK_SCALE_FEASIBLE UINT32_C(1)
#define WM_EXACT_CLOCK_SCALE_ABSTAINED UINT32_C(2)

typedef struct wm_exact_clock_scale {
  uint32_t struct_size, abi_version, proposal_only, scale_revision;
  uint32_t reserved0, reserved1;
  uint64_t scale_evidence_hash, scale_id, scale_provenance_hash;
  uint64_t clock_domain_id, seconds_numerator, ticks_denominator;
} wm_exact_clock_scale;

typedef struct wm_exact_clock_scale_receipt_request {
  uint32_t struct_size, abi_version, proposal_only, receipt_revision;
  uint32_t reserved0, reserved1;
  uint64_t receipt_evidence_hash, receipt_id, receipt_provenance_hash;
  uint64_t expected_scale_identity, expected_replay_identity;
  const wm_exact_clock_scale* scale;
  const wm_timestamp_derived_temporal_replay_certificate* replay;
} wm_exact_clock_scale_receipt_request;

typedef struct wm_exact_clock_scale_receipt_certificate {
  uint32_t struct_size, abi_version, accepted, status, feasible, abstained;
  uint32_t receipt_revision, scale_canonical, clock_match, duration_match, reserved0;
  uint64_t receipt_evidence_hash, receipt_id, receipt_provenance_hash;
  uint64_t scale_identity, scale_id, replay_identity, replay_id;
  uint64_t clock_domain_id, seconds_numerator, ticks_denominator, elapsed_ticks;
  uint64_t elapsed_seconds_numerator, elapsed_seconds_denominator;
  uint64_t candidate_id, context_identity, source_embodiment_id, source_action_space_id;
  uint64_t target_embodiment_id, target_action_space_id, live_state_identity;
} wm_exact_clock_scale_receipt_certificate;

typedef struct wm_exact_clock_scale_receipt_summary {
  uint32_t struct_size, abi_version, status, accepted, feasible, abstained, proposal_only;
  uint32_t limiter_authorized, controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t receipt_id, candidate_id, clock_domain_id, live_state_identity;
} wm_exact_clock_scale_receipt_summary;

WM_KIN_API uint32_t wm_verify_exact_clock_scale(
    const wm_exact_clock_scale_receipt_request*,
    wm_exact_clock_scale_receipt_certificate*,
    wm_exact_clock_scale_receipt_summary*);

#ifdef __cplusplus
}
#endif
#endif
