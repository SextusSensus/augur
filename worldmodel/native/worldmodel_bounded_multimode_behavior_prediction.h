#ifndef WORLDMODEL_BOUNDED_MULTIMODE_BEHAVIOR_PREDICTION_H
#define WORLDMODEL_BOUNDED_MULTIMODE_BEHAVIOR_PREDICTION_H

#include "worldmodel_occlusion_aware_identity_survival_reacquisition.h"
#include "worldmodel_time_indexed_moving_obstacle_uncertainty.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTIMODE_BEHAVIOR_ABI_VERSION UINT32_C(258)
#define WM_MULTIMODE_BEHAVIOR_MAX_MODES UINT32_C(64)
#define WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT UINT32_C(5)
#define WM_BEHAVIOR_MODE_COAST UINT32_C(1)
#define WM_BEHAVIOR_MODE_BRAKE UINT32_C(2)
#define WM_BEHAVIOR_MODE_TURN_LEFT UINT32_C(3)
#define WM_BEHAVIOR_MODE_TURN_RIGHT UINT32_C(4)
#define WM_BEHAVIOR_MODE_MASK_COAST UINT32_C(1)
#define WM_BEHAVIOR_MODE_MASK_BRAKE UINT32_C(2)
#define WM_BEHAVIOR_MODE_MASK_TURN_LEFT UINT32_C(4)
#define WM_BEHAVIOR_MODE_MASK_TURN_RIGHT UINT32_C(8)

typedef struct wm_behavior_mode_prediction {
  uint32_t struct_size, abi_version, mode, parent_state;
  uint32_t sample_count, source_hypothesis_index, source_track_index, reserved0;
  uint64_t mode_prediction_id, parent_hypothesis_id, identity_history_id;
  uint64_t evidence_identity, entity_id, track_id, world_frame_id;
  double reference_time_s, horizon_s, sphere_radius_m, required_clearance_m;
  double sample_times_s[WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT];
  double centers_world_m[WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT][3];
  double velocities_world_m_s[WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT][3];
  double uncertainty_radii_m[WM_MULTIMODE_BEHAVIOR_SAMPLE_COUNT];
  wm_moving_sphere_hypothesis conservative_obstacle;
} wm_behavior_mode_prediction;

typedef struct wm_multimode_behavior_prediction_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t enabled_mode_mask, maximum_output_modes, reserved0, reserved1;
  uint64_t evidence_hash, request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t expected_occlusion_certificate_identity;
  double reasoning_time_s, prediction_horizon_s;
  double braking_deceleration_m_s2, turn_rate_rad_s;
  double up_axis_world[3], model_uncertainty_growth_m_s;
  const wm_occlusion_identity_certificate *occlusion_certificate;
} wm_multimode_behavior_prediction_request;

typedef struct wm_multimode_behavior_prediction_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t mode_count, source_hypothesis_count, source_track_count;
  uint32_t coast_count, brake_count, left_turn_count, right_turn_count;
  uint32_t stale_parent_count, retired_parent_count, alternatives_preserved;
  uint32_t intent_truth_selected, mode_probabilities_calibrated;
  uint32_t safety_authorized, hardware_approved, runtime_active;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, request_id, provenance_hash;
  uint64_t world_frame_id, environment_snapshot_id, prediction_epoch_id;
  uint64_t occlusion_certificate_identity, input_content_identity, certificate_id;
  double reasoning_time_s, prediction_horizon_s;
  wm_behavior_mode_prediction modes[WM_MULTIMODE_BEHAVIOR_MAX_MODES];
} wm_multimode_behavior_prediction_certificate;

typedef struct wm_multimode_behavior_prediction_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t mode_count, source_hypothesis_count, source_track_count;
  uint32_t alternatives_preserved, execution_authorized, reserved0, reserved1;
  uint64_t request_id, certificate_id, prediction_epoch_id;
} wm_multimode_behavior_prediction_summary;

WM_API uint32_t wm_predict_bounded_multimode_behaviors(
    const wm_multimode_behavior_prediction_request *,
    wm_multimode_behavior_prediction_certificate *,
    wm_multimode_behavior_prediction_summary *);

#ifdef __cplusplus
}
#endif
#endif
