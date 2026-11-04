#ifndef WORLDMODEL_COVERAGE_EVIDENCE_SUFFICIENCY_GATE_H
#define WORLDMODEL_COVERAGE_EVIDENCE_SUFFICIENCY_GATE_H

#include "worldmodel_simultaneous_coverage_lower_bound.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_COVERAGE_EVIDENCE_SUFFICIENCY_GATE_ABI_VERSION UINT32_C(121)
#define WM_COVERAGE_EVIDENCE_SUFFICIENT UINT32_C(1)
#define WM_COVERAGE_EVIDENCE_INSUFFICIENT UINT32_C(2)
#define WM_COVERAGE_EVIDENCE_ABSTAINED UINT32_C(3)
#define WM_COVERAGE_THRESHOLD_COMPARISON_TOLERANCE (1.0e-12)

typedef struct wm_coverage_evidence_sufficiency_gate_request {
  uint32_t struct_size, abi_version, proposal_only, gate_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t gate_evidence_hash, gate_id, gate_provenance_hash;
  uint64_t threshold_policy_id, threshold_evidence_hash;
  uint64_t threshold_numerator, threshold_denominator;
  uint64_t expected_coverage_bound_identity;
  const wm_simultaneous_coverage_lower_bound_certificate* coverage_bound;
} wm_coverage_evidence_sufficiency_gate_request;

typedef struct wm_coverage_evidence_sufficiency_gate_certificate {
  uint32_t struct_size, abi_version, accepted, status, evaluated, abstained;
  uint32_t gate_revision, axis_count, source_type, all_axes_meet_threshold;
  uint32_t conditional_on_iid, iid_proven, threshold_policy_valid, reserved0;
  uint64_t gate_evidence_hash, gate_id, gate_provenance_hash;
  uint64_t threshold_policy_id, threshold_evidence_hash;
  uint64_t coverage_bound_identity, coverage_bound_id;
  uint64_t assumption_declaration_id;
  uint64_t family_delta_numerator, family_delta_denominator;
  uint64_t threshold_numerator, threshold_denominator;
  uint64_t limiting_axis_id;
  double threshold, comparison_tolerance, weakest_lower_bound, signed_margin;
} wm_coverage_evidence_sufficiency_gate_certificate;

typedef struct wm_coverage_evidence_sufficiency_gate_summary {
  uint32_t struct_size, abi_version, status, accepted, evaluated, abstained, proposal_only;
  uint32_t axis_count, all_axes_meet_threshold, conditional_on_iid, iid_proven;
  uint32_t threshold_choice_validated, distribution_shift_robust;
  uint32_t joint_trajectory_coverage_proven, sensor_calibrated, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t gate_id, coverage_bound_id, limiting_axis_id;
  double threshold, weakest_lower_bound, signed_margin;
} wm_coverage_evidence_sufficiency_gate_summary;

WM_KIN_API uint32_t wm_gate_coverage_evidence_sufficiency(
    const wm_coverage_evidence_sufficiency_gate_request*,
    wm_coverage_evidence_sufficiency_gate_certificate*,
    wm_coverage_evidence_sufficiency_gate_summary*);

#ifdef __cplusplus
}
#endif
#endif

