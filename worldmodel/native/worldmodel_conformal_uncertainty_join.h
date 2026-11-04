#ifndef WORLDMODEL_CONFORMAL_UNCERTAINTY_JOIN_H
#define WORLDMODEL_CONFORMAL_UNCERTAINTY_JOIN_H

#include "worldmodel_split_conformal_measurement_bound.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_CONFORMAL_UNCERTAINTY_JOIN_ABI_VERSION UINT32_C(117)
#define WM_CONFORMAL_JOIN_ROBUST_WITHIN UINT32_C(1)
#define WM_CONFORMAL_JOIN_AMBIGUOUS UINT32_C(2)
#define WM_CONFORMAL_JOIN_ROBUST_OUTSIDE UINT32_C(3)
#define WM_CONFORMAL_JOIN_ABSTAINED UINT32_C(4)

typedef struct wm_conformal_uncertainty_join_request {
  uint32_t struct_size, abi_version, proposal_only, join_revision;
  uint32_t bound_count, reserved0, reserved1, reserved2;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t expected_envelope_identity;
  uint64_t expected_bound_identities[WM_MAX_ROBUST_ACTION_CHANNELS];
  const wm_measurement_uncertainty_envelope_certificate* envelope;
  const wm_split_conformal_measurement_bound_certificate* bounds;
} wm_conformal_uncertainty_join_request;

typedef struct wm_conformal_uncertainty_join_certificate {
  uint32_t struct_size, abi_version, accepted, status, evaluated, abstained;
  uint32_t join_revision, source_type, channel_count, bound_count;
  uint32_t all_robust_within, any_ambiguous, any_robust_outside, complete_axis_join;
  uint32_t common_calibration_context, reserved0;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t envelope_identity, envelope_id, residual_identity, residual_id;
  uint64_t dataset_id, split_id, sensor_id, device_id, session_id, command_sequence_id;
  uint64_t candidate_id, embodiment_id, action_space_id, clock_domain_id, measured_time;
  uint64_t bound_identities[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t bound_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t channel_classification[WM_MAX_ROBUST_ACTION_CHANNELS];
  double observed_residuals[WM_MAX_ROBUST_ACTION_CHANNELS];
  double tolerances[WM_MAX_ROBUST_ACTION_CHANNELS];
  double conformal_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double true_residual_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double true_residual_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_conformal_uncertainty_join_certificate;

typedef struct wm_conformal_uncertainty_join_summary {
  uint32_t struct_size, abi_version, status, accepted, evaluated, abstained, proposal_only;
  uint32_t source_type, channel_count, bound_count, all_robust_within;
  uint32_t any_ambiguous, any_robust_outside, exchangeability_proven;
  uint32_t universal_coverage_proven, sensor_calibrated, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t join_id, dataset_id, split_id, sensor_id, candidate_id;
} wm_conformal_uncertainty_join_summary;

WM_KIN_API uint32_t wm_join_conformal_uncertainty(
    const wm_conformal_uncertainty_join_request*,
    wm_conformal_uncertainty_join_certificate*,
    wm_conformal_uncertainty_join_summary*);

#ifdef __cplusplus
}
#endif
#endif
