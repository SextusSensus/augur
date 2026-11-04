#ifndef WORLDMODEL_MULTIAXIS_COVERAGE_AUDIT_JOIN_H
#define WORLDMODEL_MULTIAXIS_COVERAGE_AUDIT_JOIN_H

#include "worldmodel_conformal_uncertainty_join.h"
#include "worldmodel_held_out_conformal_coverage_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTIAXIS_COVERAGE_AUDIT_JOIN_ABI_VERSION UINT32_C(119)
#define WM_MULTIAXIS_COVERAGE_JOINED UINT32_C(1)
#define WM_MULTIAXIS_COVERAGE_ABSTAINED UINT32_C(2)

typedef struct wm_multiaxis_coverage_audit_join_request {
  uint32_t struct_size, abi_version, proposal_only, join_revision;
  uint32_t audit_count, reserved0, reserved1, reserved2;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t expected_conformal_join_identity;
  uint64_t expected_audit_identities[WM_MAX_ROBUST_ACTION_CHANNELS];
  const wm_conformal_uncertainty_join_certificate* conformal_join;
  const wm_held_out_conformal_coverage_audit_certificate* audits;
} wm_multiaxis_coverage_audit_join_request;

typedef struct wm_multiaxis_coverage_audit_join_certificate {
  uint32_t struct_size, abi_version, accepted, status, joined, abstained;
  uint32_t join_revision, axis_count, source_type, complete_axis_join;
  uint32_t common_audit_context, weakest_axis_defined, reserved0, reserved1;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t conformal_join_identity, conformal_join_id;
  uint64_t audit_dataset_id, audit_split_id, audit_partition_id;
  uint64_t sensor_id, embodiment_id, action_space_id;
  uint64_t weakest_axis_id, weakest_audit_id;
  uint64_t weakest_coverage_numerator, weakest_coverage_denominator;
  uint64_t audit_identities[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t audit_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t bound_identities[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t covered_counts[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t trial_counts[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t coverage_numerators[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t coverage_denominators[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_multiaxis_coverage_audit_join_certificate;

typedef struct wm_multiaxis_coverage_audit_join_summary {
  uint32_t struct_size, abi_version, status, accepted, joined, abstained, proposal_only;
  uint32_t axis_count, source_type, weakest_axis_defined, pooled_coverage_reported;
  uint32_t confidence_interval_proven, exchangeability_proven, joint_coverage_proven;
  uint32_t sensor_calibrated, controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t join_id, conformal_join_id, weakest_axis_id;
  uint64_t weakest_coverage_numerator, weakest_coverage_denominator;
} wm_multiaxis_coverage_audit_join_summary;

WM_KIN_API uint32_t wm_join_multiaxis_coverage_audits(
    const wm_multiaxis_coverage_audit_join_request*,
    wm_multiaxis_coverage_audit_join_certificate*,
    wm_multiaxis_coverage_audit_join_summary*);

#ifdef __cplusplus
}
#endif
#endif

