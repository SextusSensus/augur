#ifndef WORLDMODEL_MULTISCAN_IDENTITY_HYPOTHESIS_PERSISTENCE_H
#define WORLDMODEL_MULTISCAN_IDENTITY_HYPOTHESIS_PERSISTENCE_H

#include "worldmodel_ambiguity_aware_track_association.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTISCAN_IDENTITY_ABI_VERSION UINT32_C(256)
#define WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES UINT32_C(4)
#define WM_MULTISCAN_IDENTITY_COMPLETE UINT32_C(1)

typedef struct wm_multiscan_identity_hypothesis {
  uint32_t struct_size, abi_version, active, depth;
  uint32_t pair_count, mapping_index, reserved0, reserved1;
  uint64_t hypothesis_id, parent_hypothesis_id, root_hypothesis_id;
  uint64_t association_certificate_id, mapping_identity, history_identity;
  double cumulative_cost;
  wm_track_association_pair pairs[WM_TRACK_ASSOCIATION_MAX_ITEMS];
} wm_multiscan_identity_hypothesis;

typedef struct wm_multiscan_identity_hypothesis_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t prior_scan_sequence, current_scan_sequence;
  uint32_t hypothesis_count, generated_candidate_count;
  uint32_t pruned_candidate_count, ambiguity_retained, history_extended;
  uint32_t identity_truth_selected, association_correctness_proven;
  uint32_t safety_authorized, hardware_approved, runtime_active;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, request_id, provenance_hash;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t prior_certificate_identity, input_content_identity, certificate_id;
  double best_cumulative_cost, retention_cost_margin;
  wm_multiscan_identity_hypothesis
      hypotheses[WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES];
  wm_track_association_certificate
      association_certificates[WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES];
} wm_multiscan_identity_hypothesis_certificate;

typedef struct wm_multiscan_identity_hypothesis_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t prior_scan_sequence, current_scan_sequence;
  uint32_t parent_hypothesis_count, association_branch_count;
  uint32_t maximum_retained_hypotheses, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t expected_prior_certificate_identity;
  double reasoning_time_s, retention_cost_margin;
  const wm_multiscan_identity_hypothesis_certificate *prior_certificate;
  uint64_t parent_hypothesis_ids[WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES];
  uint64_t expected_association_request_identities
      [WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES];
  uint64_t expected_association_certificate_identities
      [WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES];
  const wm_track_association_request *association_requests
      [WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES];
  const wm_track_association_certificate *association_certificates
      [WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES];
} wm_multiscan_identity_hypothesis_request;

typedef struct wm_multiscan_identity_hypothesis_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t current_scan_sequence, hypothesis_count;
  uint32_t pruned_candidate_count, ambiguity_retained;
  uint32_t identity_truth_selected, execution_authorized, reserved0, reserved1;
  uint64_t request_id, certificate_id;
  double best_cumulative_cost;
} wm_multiscan_identity_hypothesis_summary;

WM_API uint32_t wm_persist_multiscan_identity_hypotheses(
    const wm_multiscan_identity_hypothesis_request *,
    wm_multiscan_identity_hypothesis_certificate *,
    wm_multiscan_identity_hypothesis_summary *);

#ifdef __cplusplus
}
#endif
#endif
