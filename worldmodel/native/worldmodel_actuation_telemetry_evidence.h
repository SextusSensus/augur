#ifndef WORLDMODEL_ACTUATION_TELEMETRY_EVIDENCE_H
#define WORLDMODEL_ACTUATION_TELEMETRY_EVIDENCE_H

#include "worldmodel_previous_command_provenance.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_ACTUATION_TELEMETRY_EVIDENCE_ABI_VERSION UINT32_C(113)
#define WM_TELEMETRY_SOURCE_HARDWARE UINT32_C(1)
#define WM_TELEMETRY_SOURCE_SIMULATION UINT32_C(2)
#define WM_TELEMETRY_SOURCE_VIRTUAL_EXPERIENCE UINT32_C(3)
#define WM_TELEMETRY_EVIDENCE_COMPLETE UINT32_C(1)
#define WM_TELEMETRY_EVIDENCE_PARTIAL UINT32_C(2)

typedef struct wm_actuation_telemetry_record {
  uint32_t struct_size, abi_version, proposal_only, telemetry_revision;
  uint32_t source_type, transmitted, accepted_by_device, attempted, measured;
  uint32_t channel_count, reserved0, reserved1;
  uint64_t telemetry_evidence_hash, telemetry_id, telemetry_provenance_hash;
  uint64_t device_id, session_id, command_sequence_id, clock_domain_id;
  uint64_t transmitted_time, accepted_time, attempted_time, measured_time;
  uint64_t candidate_id, embodiment_id, action_space_id;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double commanded_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double measured_values[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_actuation_telemetry_record;

typedef struct wm_actuation_telemetry_evidence_request {
  uint32_t struct_size, abi_version, proposal_only, evidence_revision;
  uint32_t reserved0, reserved1;
  uint64_t evidence_hash, evidence_id, evidence_provenance_hash;
  uint64_t expected_telemetry_identity, expected_command_provenance_identity;
  uint64_t expected_previous_identity, expected_prior_proposal_identity;
  const wm_actuation_telemetry_record* telemetry;
  const wm_previous_command_provenance_certificate* command_provenance;
  const wm_timestamped_previous_command_state* previous;
  const wm_robust_calibrated_axis_transform_certificate* prior_proposal;
} wm_actuation_telemetry_evidence_request;

typedef struct wm_actuation_telemetry_evidence_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, abstained;
  uint32_t evidence_revision, source_type, transmitted, accepted_by_device;
  uint32_t attempted, measured, stage_order_valid, command_match;
  uint32_t source_preserved, reserved0;
  uint64_t evidence_hash, evidence_id, evidence_provenance_hash;
  uint64_t telemetry_identity, telemetry_id, command_provenance_identity, command_provenance_id;
  uint64_t previous_identity, previous_state_id, prior_proposal_identity, prior_proposal_id;
  uint64_t device_id, session_id, command_sequence_id, clock_domain_id;
  uint64_t candidate_id, embodiment_id, action_space_id, live_state_identity;
  uint64_t transmitted_time, accepted_time, attempted_time, measured_time;
} wm_actuation_telemetry_evidence_certificate;

typedef struct wm_actuation_telemetry_evidence_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, abstained, proposal_only;
  uint32_t source_type, transmitted_reported, device_acceptance_reported;
  uint32_t attempt_reported, measurement_reported, producer_authenticated;
  uint32_t measurement_calibrated, controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t evidence_id, device_id, session_id, command_sequence_id, candidate_id;
} wm_actuation_telemetry_evidence_summary;

WM_KIN_API uint32_t wm_ingest_actuation_telemetry_evidence(
    const wm_actuation_telemetry_evidence_request*,
    wm_actuation_telemetry_evidence_certificate*,
    wm_actuation_telemetry_evidence_summary*);

#ifdef __cplusplus
}
#endif
#endif
