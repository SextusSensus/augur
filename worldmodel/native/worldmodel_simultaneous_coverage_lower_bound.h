#ifndef WORLDMODEL_SIMULTANEOUS_COVERAGE_LOWER_BOUND_H
#define WORLDMODEL_SIMULTANEOUS_COVERAGE_LOWER_BOUND_H

#include "worldmodel_multiaxis_coverage_audit_join.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_SIMULTANEOUS_COVERAGE_LOWER_BOUND_ABI_VERSION UINT32_C(120)
#define WM_SIMULTANEOUS_COVERAGE_BOUNDED UINT32_C(1)
#define WM_SIMULTANEOUS_COVERAGE_ABSTAINED UINT32_C(2)
#define WM_COVERAGE_BOUND_HOEFFDING_BONFERRONI UINT32_C(1)

typedef struct wm_simultaneous_coverage_lower_bound_request {
  uint32_t struct_size, abi_version, proposal_only, bound_revision;
  uint32_t iid_bernoulli_assumed, reserved0, reserved1, reserved2;
  uint64_t bound_evidence_hash, bound_id, bound_provenance_hash;
  uint64_t assumption_declaration_id, assumption_evidence_hash;
  uint64_t family_delta_numerator, family_delta_denominator;
  uint64_t expected_audit_join_identity;
  const wm_multiaxis_coverage_audit_join_certificate* audit_join;
} wm_simultaneous_coverage_lower_bound_request;

typedef struct wm_simultaneous_coverage_lower_bound_certificate {
  uint32_t struct_size, abi_version, accepted, status, bounded, abstained;
  uint32_t bound_revision, axis_count, source_type, method;
  uint32_t simultaneous_conditional_bound, iid_bernoulli_assumed, iid_proven;
  uint32_t cross_axis_independence_required, reserved0, reserved1;
  uint64_t bound_evidence_hash, bound_id, bound_provenance_hash;
  uint64_t assumption_declaration_id, assumption_evidence_hash;
  uint64_t audit_join_identity, audit_join_id;
  uint64_t family_delta_numerator, family_delta_denominator;
  uint64_t weakest_axis_id;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t covered_counts[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint64_t trial_counts[WM_MAX_ROBUST_ACTION_CHANNELS];
  double empirical_coverages[WM_MAX_ROBUST_ACTION_CHANNELS];
  double hoeffding_radii[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double family_delta, confidence_level, weakest_lower_bound;
} wm_simultaneous_coverage_lower_bound_certificate;

typedef struct wm_simultaneous_coverage_lower_bound_summary {
  uint32_t struct_size, abi_version, status, accepted, bounded, abstained, proposal_only;
  uint32_t axis_count, method, simultaneous_conditional_bound;
  uint32_t iid_bernoulli_assumed, iid_proven, cross_axis_independence_required;
  uint32_t distribution_shift_robust, joint_trajectory_coverage_proven, sensor_calibrated;
  uint32_t controller_authorized, runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t bound_id, assumption_declaration_id, weakest_axis_id;
  double family_delta, confidence_level, weakest_lower_bound;
} wm_simultaneous_coverage_lower_bound_summary;

WM_KIN_API uint32_t wm_bound_simultaneous_axis_coverage(
    const wm_simultaneous_coverage_lower_bound_request*,
    wm_simultaneous_coverage_lower_bound_certificate*,
    wm_simultaneous_coverage_lower_bound_summary*);

#ifdef __cplusplus
}
#endif
#endif

