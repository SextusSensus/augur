#ifndef WORLDMODEL_TRACKED_OBJECT_OBSERVATION_MOTION_HYPOTHESIS_ADAPTER_H
#define WORLDMODEL_TRACKED_OBJECT_OBSERVATION_MOTION_HYPOTHESIS_ADAPTER_H

#include "worldmodel_time_indexed_moving_obstacle_uncertainty.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_TRACKED_OBJECT_ADAPTER_ABI_VERSION UINT32_C(252)
#define WM_TRACKED_OBJECT_ADAPTER_COMPLETE UINT32_C(1)
#define WM_TRACKED_OBJECT_MAX_OBSERVATIONS UINT32_C(8)
#define WM_TRACKED_POSITION_METER UINT32_C(1)
#define WM_TRACKED_TIME_SECOND UINT32_C(3)
#define WM_TRACKED_VELOCITY_METER_PER_SECOND UINT32_C(6)
#define WM_TRACKED_COVARIANCE_CARTESIAN_WORLD UINT32_C(1)

typedef struct wm_tracked_object_observation {
  uint32_t struct_size, abi_version, position_unit, time_unit;
  uint32_t velocity_unit, covariance_semantics, reserved0, reserved1;
  uint64_t observation_id, entity_id, track_id, source_id;
  uint64_t world_frame_id, association_lineage_id, uncertainty_lineage_id;
  double timestamp_s, center_world_m[3], velocity_world_m_s[3];
  double physical_radius_m;
  double position_covariance_m2[9], velocity_covariance_m2_s2[9];
  double confidence_multiplier, initial_model_residual_m;
  double model_residual_growth_m_s, required_clearance_m;
} wm_tracked_object_observation;

typedef struct wm_tracked_object_adapter_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t observation_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, adapter_request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  double reasoning_time_s, maximum_observation_age_s;
  wm_tracked_object_observation observations[WM_TRACKED_OBJECT_MAX_OBSERVATIONS];
} wm_tracked_object_adapter_request;

typedef struct wm_tracked_object_hypothesis_result {
  uint32_t observation_index, accepted, reserved0, reserved1;
  uint64_t observation_id, entity_id, track_id, hypothesis_id;
  double observation_age_s, maximum_position_eigenvalue_m2;
  double maximum_velocity_eigenvalue_m2_s2;
  double propagated_initial_uncertainty_m, uncertainty_growth_m_s;
  wm_moving_sphere_hypothesis hypothesis;
} wm_tracked_object_hypothesis_result;

typedef struct wm_tracked_object_adapter_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t observation_count, hypothesis_count, common_time_propagated;
  uint32_t covariance_psd_validated, raw_perception_performed;
  uint32_t association_correctness_proven, covariance_calibrated;
  uint32_t sensor_authenticity_proven, learned_prediction_performed;
  uint32_t safety_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0, reserved1;
  uint64_t evidence_hash, adapter_request_id, provenance_hash;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t input_content_identity, adapter_certificate_id;
  wm_tracked_object_hypothesis_result
      results[WM_TRACKED_OBJECT_MAX_OBSERVATIONS];
} wm_tracked_object_adapter_certificate;

typedef struct wm_tracked_object_adapter_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t observation_count, hypothesis_count, execution_authorized, reserved0;
  uint64_t adapter_request_id, adapter_certificate_id;
  uint64_t environment_snapshot_id, prediction_epoch_id;
} wm_tracked_object_adapter_summary;

WM_API uint32_t wm_adapt_tracked_object_observations(
    const wm_tracked_object_adapter_request *,
    wm_tracked_object_adapter_certificate *,
    wm_tracked_object_adapter_summary *);

#ifdef __cplusplus
}
#endif
#endif
