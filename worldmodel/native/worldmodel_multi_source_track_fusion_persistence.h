#ifndef WORLDMODEL_MULTI_SOURCE_TRACK_FUSION_PERSISTENCE_H
#define WORLDMODEL_MULTI_SOURCE_TRACK_FUSION_PERSISTENCE_H

#include "worldmodel_tracked_object_observation_motion_hypothesis_adapter.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTI_SOURCE_TRACK_FUSION_ABI_VERSION UINT32_C(253)
#define WM_MULTI_SOURCE_TRACK_FUSION_COMPLETE UINT32_C(1)
#define WM_FUSED_TRACK_UPDATED UINT32_C(1)
#define WM_FUSED_TRACK_PREDICTED UINT32_C(2)
#define WM_FUSED_TRACK_STALE UINT32_C(3)
#define WM_FUSED_TRACK_RETIRED UINT32_C(4)

typedef struct wm_multi_source_track_fusion_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t observation_count, has_prior, reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t association_evidence_id;
  double reasoning_time_s, maximum_observation_age_s;
  double maximum_dropout_age_s, retirement_age_s, covariance_floor;
  double disagreement_scale;
  wm_tracked_object_observation prior;
  double prior_last_fresh_time_s;
  wm_tracked_object_observation observations[WM_TRACKED_OBJECT_MAX_OBSERVATIONS];
} wm_multi_source_track_fusion_request;

typedef struct wm_multi_source_track_fusion_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t source_count, track_state, emitted_observation, covariance_intersection_used;
  uint32_t disagreement_inflation_used, source_independence_assumed;
  uint32_t association_proven, covariance_calibrated;
  uint32_t raw_perception_performed, safety_authorized, hardware_approved;
  uint32_t runtime_active, execution_authorized, reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash, association_evidence_id;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t input_content_identity, certificate_id;
  double age_since_fresh_s, maximum_source_disagreement_m;
  wm_tracked_object_observation fused_observation;
  wm_tracked_object_adapter_certificate adapter_certificate;
} wm_multi_source_track_fusion_certificate;

typedef struct wm_multi_source_track_fusion_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t source_count, track_state, emitted_observation, execution_authorized;
  uint64_t request_id, certificate_id, fused_observation_id, hypothesis_id;
} wm_multi_source_track_fusion_summary;

WM_API uint32_t wm_fuse_and_persist_tracked_object_observations(
    const wm_multi_source_track_fusion_request *,
    wm_multi_source_track_fusion_certificate *,
    wm_multi_source_track_fusion_summary *);

#ifdef __cplusplus
}
#endif
#endif
