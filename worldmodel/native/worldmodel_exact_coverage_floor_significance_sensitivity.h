#ifndef WORLDMODEL_EXACT_COVERAGE_FLOOR_SIGNIFICANCE_SENSITIVITY_H
#define WORLDMODEL_EXACT_COVERAGE_FLOOR_SIGNIFICANCE_SENSITIVITY_H
#include "worldmodel_exact_coverage_floor_inversion.h"
#ifdef __cplusplus
extern "C" {
#endif

#define WM_EXACT_COVERAGE_FLOOR_SIGNIFICANCE_SENSITIVITY_ABI_VERSION UINT32_C(161)
#define WM_MAX_SIGNIFICANCE_SENSITIVITY_LEVELS UINT32_C(8)
#define WM_SIGNIFICANCE_PRESEALED_SENSITIVITY_CANDIDATE UINT32_C(1)
#define WM_EXACT_SIGNIFICANCE_SENSITIVITY_COMPLETE UINT32_C(1)
#define WM_EXACT_SIGNIFICANCE_SENSITIVITY_ABSTAINED UINT32_C(2)
#define WM_EXACT_SIGNIFICANCE_SENSITIVITY_ABSTAIN_REPLICATION_UNAVAILABLE UINT32_C(1)
#define WM_EXACT_SIGNIFICANCE_SENSITIVITY_ABSTAIN_INSUFFICIENT_TRIALS UINT32_C(2)
#define WM_EXACT_SIGNIFICANCE_SENSITIVITY_ABSTAIN_UNIVERSAL_NO_PASS UINT32_C(3)
#define WM_EXACT_SIGNIFICANCE_SENSITIVITY_ABSTAIN_CAPACITY UINT32_C(4)

typedef struct wm_significance_level {
  uint64_t numerator;
  uint64_t denominator;
} wm_significance_level;

typedef struct wm_presealed_significance_family {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t family_revision;
  uint32_t role;
  uint32_t level_count;
  uint32_t reserved0;
  uint32_t reserved1;
  uint64_t family_evidence_hash;
  uint64_t family_id;
  uint64_t family_provenance_hash;
  uint64_t sealing_identity;
  wm_significance_level levels[WM_MAX_SIGNIFICANCE_SENSITIVITY_LEVELS];
} wm_presealed_significance_family;

typedef struct wm_exact_significance_sensitivity_row {
  uint32_t level_index;
  uint32_t row_complete;
  uint32_t no_passing_point;
  uint32_t passing_point_count;
  uint32_t selected_point_index;
  uint32_t every_point_evaluated;
  uint32_t monotone_grid_decisions;
  uint32_t reserved0;
  uint64_t delta_numerator;
  uint64_t delta_denominator;
  uint64_t selected_floor_numerator;
  uint64_t selected_floor_denominator;
  wm_exact_coverage_floor_grid_result results[WM_MAX_COVERAGE_FLOOR_GRID_POINTS];
} wm_exact_significance_sensitivity_row;

typedef struct wm_exact_significance_sensitivity_request {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t audit_revision;
  uint32_t stratum_index;
  uint32_t minimum_trial_count;
  uint32_t test_direction;
  uint32_t equality_policy;
  uint32_t arithmetic_limb_limit;
  uint32_t reserved0;
  uint32_t reserved1;
  uint32_t reserved2;
  uint64_t audit_evidence_hash;
  uint64_t audit_id;
  uint64_t audit_provenance_hash;
  uint64_t expected_replication_identity;
  uint64_t expected_grid_identity;
  uint64_t expected_family_identity;
  const wm_independent_interventional_coverage_replication_audit_certificate* replication;
  const wm_independent_interventional_coverage_replication_audit_summary* replication_summary;
  const wm_presealed_coverage_floor_grid* grid;
  const wm_presealed_significance_family* family;
} wm_exact_significance_sensitivity_request;

typedef struct wm_exact_significance_sensitivity_certificate {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t accepted;
  uint32_t status;
  uint32_t complete;
  uint32_t abstained;
  uint32_t audit_revision;
  uint32_t abstention_reason;
  uint32_t stratum_index;
  uint32_t level_count;
  uint32_t point_count;
  uint32_t evaluated_cell_count;
  uint32_t expected_cell_count;
  uint32_t exact_integer_arithmetic;
  uint32_t every_cell_evaluated;
  uint32_t within_row_monotonicity;
  uint32_t across_delta_pointwise_monotonicity;
  uint32_t selected_floor_monotonicity;
  uint32_t finite_sensitivity_curve_proven;
  uint32_t primary_endpoint_selected;
  uint32_t multiplicity_control_proven;
  uint32_t continuous_optimality_proven;
  uint32_t bernoulli_sampling_proven;
  uint32_t independence_proven;
  uint32_t identically_distributed_proven;
  uint32_t population_representativeness_proven;
  uint32_t future_coverage_proven;
  uint32_t population_transport_proven;
  uint32_t universal_causal_identification_proven;
  uint32_t dynamics_model_truth_proven;
  uint32_t objective_validity_proven;
  uint32_t safety_proven;
  uint32_t controller_authorized;
  uint32_t runtime_active;
  uint32_t hardware_approved;
  uint32_t execution_authorized;
  uint32_t policy_authorized;
  uint32_t safety_authorized;
  uint32_t reserved0;
  uint32_t reserved1;
  uint64_t audit_evidence_hash;
  uint64_t audit_id;
  uint64_t audit_provenance_hash;
  uint64_t replication_identity;
  uint64_t replication_id;
  uint64_t grid_identity;
  uint64_t grid_id;
  uint64_t family_identity;
  uint64_t family_id;
  uint64_t sealing_identity;
  wm_exact_significance_sensitivity_row rows[WM_MAX_SIGNIFICANCE_SENSITIVITY_LEVELS];
} wm_exact_significance_sensitivity_certificate;

typedef struct wm_exact_significance_sensitivity_summary {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t status;
  uint32_t accepted;
  uint32_t complete;
  uint32_t abstained;
  uint32_t proposal_only;
  uint32_t abstention_reason;
  uint32_t stratum_index;
  uint32_t level_count;
  uint32_t point_count;
  uint32_t evaluated_cell_count;
  uint32_t expected_cell_count;
  uint32_t exact_integer_arithmetic;
  uint32_t every_cell_evaluated;
  uint32_t within_row_monotonicity;
  uint32_t across_delta_pointwise_monotonicity;
  uint32_t selected_floor_monotonicity;
  uint32_t finite_sensitivity_curve_proven;
  uint32_t primary_endpoint_selected;
  uint32_t multiplicity_control_proven;
  uint32_t continuous_optimality_proven;
  uint32_t execution_authorized;
  uint64_t audit_id;
  uint64_t replication_id;
  uint64_t grid_id;
  uint64_t family_id;
} wm_exact_significance_sensitivity_summary;

WM_KIN_API uint32_t wm_audit_exact_coverage_floor_significance_sensitivity(
    const wm_exact_significance_sensitivity_request*,
    wm_exact_significance_sensitivity_certificate*,
    wm_exact_significance_sensitivity_summary*);

#ifdef __cplusplus
}
#endif
#endif
