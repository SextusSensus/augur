#ifndef WORLDMODEL_COVERAGE_QUALIFIED_CALIBRATED_PROPOSAL_H
#define WORLDMODEL_COVERAGE_QUALIFIED_CALIBRATED_PROPOSAL_H

#include "worldmodel_coverage_gate_context_reconstruction.h"
#include "worldmodel_robust_calibrated_axis_transform.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_COVERAGE_QUALIFIED_CALIBRATED_PROPOSAL_ABI_VERSION UINT32_C(123)
#define WM_COVERAGE_QUALIFIED_PROPOSAL_VALID UINT32_C(1)
#define WM_COVERAGE_QUALIFIED_PROPOSAL_ABSTAINED UINT32_C(2)
#define WM_COVERAGE_ABSTAIN_EVIDENCE_INSUFFICIENT UINT32_C(1)
#define WM_COVERAGE_ABSTAIN_EVIDENCE_UNAVAILABLE UINT32_C(2)
#define WM_COVERAGE_ABSTAIN_PROPOSAL_UNAVAILABLE UINT32_C(3)

typedef struct wm_coverage_qualified_calibrated_proposal_request {
  uint32_t struct_size, abi_version, proposal_only, qualification_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t qualification_evidence_hash, qualification_id, qualification_provenance_hash;
  uint64_t expected_context_identity, expected_proposal_identity;
  const wm_coverage_gate_context_reconstruction_certificate* context;
  const wm_robust_calibrated_axis_transform_certificate* proposal;
} wm_coverage_qualified_calibrated_proposal_request;

typedef struct wm_coverage_qualified_calibrated_proposal_certificate {
  uint32_t struct_size, abi_version, accepted, status, qualified, abstained;
  uint32_t qualification_revision, abstention_reason, control_mode, channel_count;
  uint32_t evidence_sufficient, physical_context_match, live_state_fresh, reserved0;
  uint64_t qualification_evidence_hash, qualification_id, qualification_provenance_hash;
  uint64_t context_identity, context_reconstruction_id;
  uint64_t proposal_identity, calibration_id, candidate_id, robust_context_identity;
  uint64_t embodiment_id, action_space_id, live_state_identity;
  uint64_t audit_dataset_id, audit_split_id, audit_partition_id, sensor_id;
  uint64_t assumption_declaration_id;
  uint64_t family_delta_numerator, family_delta_denominator;
  uint64_t threshold_numerator, threshold_denominator, limiting_axis_id;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double weakest_lower_bound, evidence_margin;
} wm_coverage_qualified_calibrated_proposal_certificate;

typedef struct wm_coverage_qualified_calibrated_proposal_summary {
  uint32_t struct_size, abi_version, status, accepted, qualified, abstained, proposal_only;
  uint32_t abstention_reason, control_mode, channel_count, evidence_sufficient;
  uint32_t physical_context_match, live_state_fresh, iid_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t qualification_id, candidate_id, embodiment_id, action_space_id;
  uint64_t live_state_identity, limiting_axis_id;
} wm_coverage_qualified_calibrated_proposal_summary;

WM_KIN_API uint32_t wm_qualify_calibrated_proposal_by_coverage(
    const wm_coverage_qualified_calibrated_proposal_request*,
    wm_coverage_qualified_calibrated_proposal_certificate*,
    wm_coverage_qualified_calibrated_proposal_summary*);

#ifdef __cplusplus
}
#endif
#endif

