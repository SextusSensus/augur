#ifndef WORLDMODEL_OCCLUSION_AWARE_IDENTITY_SURVIVAL_REACQUISITION_H
#define WORLDMODEL_OCCLUSION_AWARE_IDENTITY_SURVIVAL_REACQUISITION_H

#include "worldmodel_multiscan_identity_hypothesis_persistence.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_OCCLUSION_IDENTITY_ABI_VERSION UINT32_C(257)
#define WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES UINT32_C(4)
#define WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS UINT32_C(16)
#define WM_OCCLUSION_IDENTITY_UPDATE_MISSED UINT32_C(1)
#define WM_OCCLUSION_IDENTITY_UPDATE_REACQUIRE UINT32_C(2)
#define WM_OCCLUSION_IDENTITY_OBSERVED UINT32_C(1)
#define WM_OCCLUSION_IDENTITY_PREDICTED_ONLY UINT32_C(2)
#define WM_OCCLUSION_IDENTITY_STALE UINT32_C(3)
#define WM_OCCLUSION_IDENTITY_RETIRED UINT32_C(4)

typedef struct wm_occlusion_identity_hypothesis {
  uint32_t struct_size, abi_version, active, state;
  uint32_t depth, pair_count, missed_scan_count, mapping_index;
  uint64_t hypothesis_id, parent_hypothesis_id, root_hypothesis_id;
  uint64_t identity_history_id, evidence_identity;
  double last_fresh_time_s, age_since_fresh_s, cumulative_cost;
  wm_track_association_pair pairs[WM_TRACK_ASSOCIATION_MAX_ITEMS];
  wm_tracked_object_observation tracks[WM_TRACK_ASSOCIATION_MAX_ITEMS];
  uint32_t track_states[WM_TRACK_ASSOCIATION_MAX_ITEMS];
} wm_occlusion_identity_hypothesis;

typedef struct wm_occlusion_identity_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t update_mode, prior_scan_sequence, current_scan_sequence;
  uint32_t hypothesis_count, active_count, predicted_count, stale_count;
  uint32_t retired_count, generated_candidate_count, pruned_candidate_count;
  uint32_t ambiguity_retained, fresh_observation_used, observation_receipt_fabricated;
  uint32_t identity_truth_selected, safety_authorized, hardware_approved;
  uint32_t runtime_active, execution_authorized, reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t prior_certificate_identity, input_content_identity, certificate_id;
  double reasoning_time_s, retention_cost_margin;
  wm_occlusion_identity_hypothesis
      hypotheses[WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES];
  wm_multi_source_track_fusion_certificate
      track_certificates[WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS];
  wm_track_association_certificate
      association_certificates[WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES];
} wm_occlusion_identity_certificate;

typedef struct wm_occlusion_identity_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t update_mode, prior_scan_sequence, current_scan_sequence;
  uint32_t prior_hypothesis_count, track_evidence_count;
  uint32_t association_branch_count, maximum_retained_hypotheses;
  uint32_t reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t expected_prior_certificate_identity;
  double reasoning_time_s, retention_cost_margin;
  const wm_multiscan_identity_hypothesis_certificate *initial_identity_certificate;
  const wm_occlusion_identity_certificate *prior_occlusion_certificate;
  uint64_t parent_hypothesis_ids[WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES];
  uint64_t expected_track_request_identities
      [WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS];
  uint64_t expected_track_certificate_identities
      [WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS];
  const wm_multi_source_track_fusion_request *track_requests
      [WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS];
  const wm_multi_source_track_fusion_certificate *track_certificates
      [WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS];
  uint64_t expected_association_request_identities
      [WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES];
  uint64_t expected_association_certificate_identities
      [WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES];
  const wm_track_association_request *association_requests
      [WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES];
  const wm_track_association_certificate *association_certificates
      [WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES];
} wm_occlusion_identity_request;

typedef struct wm_occlusion_identity_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t update_mode, current_scan_sequence, hypothesis_count, active_count;
  uint32_t predicted_count, stale_count, retired_count, ambiguity_retained;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t request_id, certificate_id;
} wm_occlusion_identity_summary;

WM_API uint32_t wm_update_occlusion_aware_identity_histories(
    const wm_occlusion_identity_request *,
    wm_occlusion_identity_certificate *,
    wm_occlusion_identity_summary *);

#ifdef __cplusplus
}
#endif
#endif
