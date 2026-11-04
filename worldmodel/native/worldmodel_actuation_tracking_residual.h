#ifndef WORLDMODEL_ACTUATION_TRACKING_RESIDUAL_H
#define WORLDMODEL_ACTUATION_TRACKING_RESIDUAL_H

#include "worldmodel_actuation_telemetry_evidence.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ACTUATION_TRACKING_RESIDUAL_ABI_VERSION UINT32_C(114)
#define WM_TRACKING_WITHIN_TOLERANCE UINT32_C(1)
#define WM_TRACKING_OUTSIDE_TOLERANCE UINT32_C(2)
#define WM_TRACKING_RESIDUAL_ABSTAINED UINT32_C(3)

typedef struct wm_actuation_tracking_residual_request {
  uint32_t struct_size, abi_version, proposal_only, residual_revision;
  uint32_t channel_count, reserved0, reserved1, reserved2;
  uint64_t residual_evidence_hash, residual_id, residual_provenance_hash;
  uint64_t expected_telemetry_identity, expected_evidence_identity;
  double tolerances[WM_MAX_ROBUST_ACTION_CHANNELS];
  const wm_actuation_telemetry_record* telemetry;
  const wm_actuation_telemetry_evidence_certificate* evidence;
} wm_actuation_tracking_residual_request;

typedef struct wm_actuation_tracking_residual_certificate {
  uint32_t struct_size, abi_version, accepted, status, evaluated, within_tolerance, abstained;
  uint32_t residual_revision, source_type, channel_count, reserved0, reserved1;
  uint64_t residual_evidence_hash, residual_id, residual_provenance_hash;
  uint64_t telemetry_identity, telemetry_id, evidence_identity, evidence_id;
  uint64_t device_id, session_id, command_sequence_id, candidate_id;
  uint64_t embodiment_id, action_space_id, clock_domain_id, measured_time;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double commanded_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double measured_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double tolerances[WM_MAX_ROBUST_ACTION_CHANNELS];
  double signed_residuals[WM_MAX_ROBUST_ACTION_CHANNELS];
  double normalized_residuals[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_actuation_tracking_residual_certificate;

typedef struct wm_actuation_tracking_residual_summary {
  uint32_t struct_size, abi_version, status, accepted, evaluated, within_tolerance;
  uint32_t abstained, proposal_only, source_type, channel_count;
  uint32_t producer_authenticated, measurement_calibrated, causal_performance_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t residual_id, device_id, session_id, command_sequence_id, candidate_id;
} wm_actuation_tracking_residual_summary;

WM_KIN_API uint32_t wm_evaluate_actuation_tracking_residual(
    const wm_actuation_tracking_residual_request*,
    wm_actuation_tracking_residual_certificate*,
    wm_actuation_tracking_residual_summary*);

#ifdef __cplusplus
}
#endif
#endif
