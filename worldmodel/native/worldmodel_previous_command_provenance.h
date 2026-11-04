#ifndef WORLDMODEL_PREVIOUS_COMMAND_PROVENANCE_H
#define WORLDMODEL_PREVIOUS_COMMAND_PROVENANCE_H

#include "worldmodel_exact_clock_scale_receipt.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PREVIOUS_COMMAND_PROVENANCE_ABI_VERSION UINT32_C(112)
#define WM_PREVIOUS_COMMAND_PROVENANCE_VERIFIED UINT32_C(1)
#define WM_PREVIOUS_COMMAND_PROVENANCE_ABSTAINED UINT32_C(2)

typedef struct wm_previous_command_provenance_request {
  uint32_t struct_size, abi_version, proposal_only, provenance_revision;
  uint32_t reserved0, reserved1;
  uint64_t provenance_evidence_hash, provenance_id, provenance_source_hash;
  uint64_t expected_previous_identity, expected_prior_proposal_identity;
  uint64_t expected_replay_identity, expected_exact_time_identity;
  const wm_timestamped_previous_command_state* previous;
  const wm_robust_calibrated_axis_transform_certificate* prior_proposal;
  const wm_timestamp_derived_temporal_replay_certificate* replay;
  const wm_exact_clock_scale_receipt_certificate* exact_time;
} wm_previous_command_provenance_request;

typedef struct wm_previous_command_provenance_certificate {
  uint32_t struct_size, abi_version, accepted, status, verified, abstained;
  uint32_t provenance_revision, replay_link, exact_time_link, clock_match;
  uint32_t time_match, embodiment_match, action_space_match, channel_match;
  uint32_t axis_match, unit_match, value_match, reserved0;
  uint64_t provenance_evidence_hash, provenance_id, provenance_source_hash;
  uint64_t previous_identity, previous_state_id;
  uint64_t prior_proposal_identity, prior_proposal_id, prior_candidate_id;
  uint64_t replay_identity, replay_id, exact_time_identity, exact_time_id;
  uint64_t current_candidate_id, context_identity, embodiment_id, action_space_id;
  uint64_t live_state_identity, clock_domain_id, previous_sample_time, live_sample_time;
} wm_previous_command_provenance_certificate;

typedef struct wm_previous_command_provenance_summary {
  uint32_t struct_size, abi_version, status, accepted, verified, abstained, proposal_only;
  uint32_t transmission_proven, achievement_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t provenance_id, prior_candidate_id, current_candidate_id, live_state_identity;
} wm_previous_command_provenance_summary;

WM_KIN_API uint32_t wm_verify_previous_command_provenance(
    const wm_previous_command_provenance_request*,
    wm_previous_command_provenance_certificate*,
    wm_previous_command_provenance_summary*);

#ifdef __cplusplus
}
#endif
#endif
