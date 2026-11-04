#ifndef WORLDMODEL_MEASUREMENT_UNCERTAINTY_ENVELOPE_H
#define WORLDMODEL_MEASUREMENT_UNCERTAINTY_ENVELOPE_H

#include "worldmodel_actuation_tracking_residual.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MEASUREMENT_UNCERTAINTY_ENVELOPE_ABI_VERSION UINT32_C(115)
#define WM_UNCERTAINTY_ROBUST_WITHIN UINT32_C(1)
#define WM_UNCERTAINTY_AMBIGUOUS UINT32_C(2)
#define WM_UNCERTAINTY_ROBUST_OUTSIDE UINT32_C(3)
#define WM_UNCERTAINTY_ABSTAINED UINT32_C(4)

typedef struct wm_measurement_uncertainty_envelope_request {
  uint32_t struct_size, abi_version, proposal_only, envelope_revision;
  uint32_t channel_count, reserved0, reserved1, reserved2;
  uint64_t envelope_evidence_hash, envelope_id, envelope_provenance_hash;
  uint64_t expected_residual_identity;
  double measurement_error_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double measurement_error_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
  const wm_actuation_tracking_residual_certificate* residual;
} wm_measurement_uncertainty_envelope_request;

typedef struct wm_measurement_uncertainty_envelope_certificate {
  uint32_t struct_size, abi_version, accepted, status, evaluated, abstained;
  uint32_t envelope_revision, source_type, channel_count;
  uint32_t all_robust_within, any_ambiguous, any_robust_outside, reserved0;
  uint64_t envelope_evidence_hash, envelope_id, envelope_provenance_hash;
  uint64_t residual_identity, residual_id, telemetry_identity, evidence_identity;
  uint64_t device_id, session_id, command_sequence_id, candidate_id;
  uint64_t embodiment_id, action_space_id, clock_domain_id, measured_time;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t channel_classification[WM_MAX_ROBUST_ACTION_CHANNELS];
  double tolerances[WM_MAX_ROBUST_ACTION_CHANNELS];
  double observed_residuals[WM_MAX_ROBUST_ACTION_CHANNELS];
  double measurement_error_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double measurement_error_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
  double true_residual_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double true_residual_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_measurement_uncertainty_envelope_certificate;

typedef struct wm_measurement_uncertainty_envelope_summary {
  uint32_t struct_size, abi_version, status, accepted, evaluated, abstained, proposal_only;
  uint32_t source_type, channel_count, all_robust_within, any_ambiguous, any_robust_outside;
  uint32_t empirical_coverage_proven, measurement_calibrated, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t envelope_id, device_id, session_id, command_sequence_id, candidate_id;
} wm_measurement_uncertainty_envelope_summary;

WM_KIN_API uint32_t wm_propagate_measurement_uncertainty_envelope(
    const wm_measurement_uncertainty_envelope_request*,
    wm_measurement_uncertainty_envelope_certificate*,
    wm_measurement_uncertainty_envelope_summary*);

#ifdef __cplusplus
}
#endif
#endif
