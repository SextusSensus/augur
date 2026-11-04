#ifndef WORLDMODEL_AMBIGUITY_AWARE_TRACK_ASSOCIATION_H
#define WORLDMODEL_AMBIGUITY_AWARE_TRACK_ASSOCIATION_H
#include "worldmodel_multi_source_track_fusion_persistence.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_TRACK_ASSOCIATION_ABI_VERSION UINT32_C(254)
#define WM_TRACK_ASSOCIATION_MAX_ITEMS UINT32_C(4)
#define WM_TRACK_ASSOCIATION_UNIQUE UINT32_C(1)
#define WM_TRACK_ASSOCIATION_AMBIGUOUS UINT32_C(2)
#define WM_TRACK_ASSOCIATION_UNMATCHED UINT32_C(3)
#define WM_TRACK_ASSOCIATION_IMPOSSIBLE UINT32_C(4)

typedef struct wm_association_track {uint32_t struct_size,abi_version,physical_class,reserved0;wm_tracked_object_observation predicted;} wm_association_track;
typedef struct wm_association_detection {
 uint32_t struct_size,abi_version,position_unit,time_unit;
 uint32_t velocity_unit,covariance_semantics,physical_class,reserved0;
 uint64_t detection_id,source_id,world_frame_id,uncertainty_lineage_id;
 double timestamp_s,center_world_m[3],velocity_world_m_s[3],physical_radius_m;
 double position_covariance_m2[9],velocity_covariance_m2_s2[9];
 double confidence_multiplier,required_clearance_m;
} wm_association_detection;
typedef struct wm_track_association_request {
 uint32_t struct_size,abi_version,analysis_only,revision;
 uint32_t track_count,detection_count,reserved0,reserved1;
 uint64_t evidence_hash,request_id,provenance_hash,sealing_identity;
 uint64_t world_frame_id,environment_snapshot_id,prediction_epoch_id;
 double reasoning_time_s,maximum_age_s,mahalanobis_gate,ambiguity_margin;
 double maximum_radius_difference_m,covariance_floor;
 wm_association_track tracks[WM_TRACK_ASSOCIATION_MAX_ITEMS];
 wm_association_detection detections[WM_TRACK_ASSOCIATION_MAX_ITEMS];
} wm_track_association_request;
typedef struct wm_track_association_pair {uint32_t track_index,detection_index,admissible,reserved0;uint64_t entity_id,track_id,detection_id;double cost;} wm_track_association_pair;
typedef struct wm_track_association_certificate {
 uint32_t struct_size,abi_version,accepted,status;
 uint32_t result,association_count,alternative_count,fusion_authorized;
 uint32_t global_one_to_one,raw_perception_performed,reidentification_learned,association_correctness_proven;
 uint32_t safety_authorized,hardware_approved,runtime_active,execution_authorized;
 uint64_t evidence_hash,request_id,provenance_hash,input_content_identity,certificate_id;
 double best_cost,runner_up_cost,cost_gap;
  wm_track_association_pair pairs[WM_TRACK_ASSOCIATION_MAX_ITEMS];
  wm_track_association_pair runner_up_pairs[WM_TRACK_ASSOCIATION_MAX_ITEMS];
 wm_tracked_object_observation associated_observations[WM_TRACK_ASSOCIATION_MAX_ITEMS];
} wm_track_association_certificate;
typedef struct wm_track_association_summary {uint32_t struct_size,abi_version,status,accepted,result,association_count,alternative_count,fusion_authorized;uint64_t request_id,certificate_id;} wm_track_association_summary;
WM_API uint32_t wm_associate_structured_tracks(const wm_track_association_request*,wm_track_association_certificate*,wm_track_association_summary*);
#ifdef __cplusplus
}
#endif
#endif
