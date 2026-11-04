#ifndef WORLDMODEL_EXACT_BINOMIAL_ACCEPTANCE_BOUNDARY_PLANNING_H
#define WORLDMODEL_EXACT_BINOMIAL_ACCEPTANCE_BOUNDARY_PLANNING_H
#include "worldmodel_exact_binomial_replication_coverage_test.h"
#ifdef __cplusplus
extern "C" {
#endif

#define WM_EXACT_BINOMIAL_ACCEPTANCE_BOUNDARY_PLANNING_ABI_VERSION UINT32_C(162)
#define WM_MAX_ACCEPTANCE_BOUNDARY_TRIAL_COUNTS UINT32_C(16)
#define WM_MAX_ACCEPTANCE_BOUNDARY_TRIAL_COUNT UINT32_C(4096)
#define WM_ACCEPTANCE_BOUNDARY_PROSPECTIVE_ROLE UINT32_C(1)
#define WM_ACCEPTANCE_BOUNDARY_PLAN_COMPLETE UINT32_C(1)
#define WM_ACCEPTANCE_BOUNDARY_PLAN_ABSTAINED UINT32_C(2)
#define WM_ACCEPTANCE_BOUNDARY_ABSTAIN_ALL_UNATTAINABLE UINT32_C(1)
#define WM_ACCEPTANCE_BOUNDARY_ABSTAIN_CAPACITY UINT32_C(2)

typedef struct wm_presealed_acceptance_boundary_plan {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t plan_revision;
  uint32_t role;
  uint32_t trial_count_count;
  uint32_t test_direction;
  uint32_t equality_policy;
  uint32_t reserved0;
  uint32_t reserved1;
  uint32_t reserved2;
  uint32_t reserved3;
  uint64_t plan_evidence_hash;
  uint64_t plan_id;
  uint64_t plan_provenance_hash;
  uint64_t sealing_identity;
  uint64_t floor_numerator;
  uint64_t floor_denominator;
  uint64_t delta_numerator;
  uint64_t delta_denominator;
  uint32_t trial_counts[WM_MAX_ACCEPTANCE_BOUNDARY_TRIAL_COUNTS];
} wm_presealed_acceptance_boundary_plan;

typedef struct wm_exact_acceptance_boundary_row {
  uint32_t schedule_index;
  uint32_t trial_count;
  uint32_t attainable;
  uint32_t minimum_covered_count;
  uint32_t passing_tail_computed;
  uint32_t predecessor_defined;
  uint32_t predecessor_tail_computed;
  uint32_t minimality_verified;
  wm_exact_binomial_big_uint passing_tail_numerator;
  wm_exact_binomial_big_uint passing_tail_denominator;
  wm_exact_binomial_big_uint predecessor_tail_numerator;
  wm_exact_binomial_big_uint predecessor_tail_denominator;
} wm_exact_acceptance_boundary_row;

typedef struct wm_exact_acceptance_boundary_planning_request {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t evaluation_revision;
  uint32_t arithmetic_limb_limit;
  uint32_t reserved0;
  uint32_t reserved1;
  uint32_t reserved2;
  uint64_t evaluation_evidence_hash;
  uint64_t evaluation_id;
  uint64_t evaluation_provenance_hash;
  uint64_t expected_plan_identity;
  const wm_presealed_acceptance_boundary_plan* plan;
} wm_exact_acceptance_boundary_planning_request;

typedef struct wm_exact_acceptance_boundary_planning_certificate {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t accepted;
  uint32_t status;
  uint32_t complete;
  uint32_t abstained;
  uint32_t evaluation_revision;
  uint32_t abstention_reason;
  uint32_t row_count;
  uint32_t attainable_row_count;
  uint32_t unattainable_row_count;
  uint32_t arithmetic_limb_limit;
  uint32_t exact_integer_arithmetic;
  uint32_t every_row_evaluated;
  uint32_t every_attainable_minimality_verified;
  uint32_t finite_acceptance_boundaries_proven;
  uint32_t observed_outcomes_consumed;
  uint32_t achieved_coverage_proven;
  uint32_t statistical_power_proven;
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
  uint64_t evaluation_evidence_hash;
  uint64_t evaluation_id;
  uint64_t evaluation_provenance_hash;
  uint64_t plan_identity;
  uint64_t plan_id;
  uint64_t sealing_identity;
  uint64_t floor_numerator;
  uint64_t floor_denominator;
  uint64_t delta_numerator;
  uint64_t delta_denominator;
  wm_exact_acceptance_boundary_row rows[WM_MAX_ACCEPTANCE_BOUNDARY_TRIAL_COUNTS];
} wm_exact_acceptance_boundary_planning_certificate;

typedef struct wm_exact_acceptance_boundary_planning_summary {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t status;
  uint32_t accepted;
  uint32_t complete;
  uint32_t abstained;
  uint32_t proposal_only;
  uint32_t abstention_reason;
  uint32_t row_count;
  uint32_t attainable_row_count;
  uint32_t unattainable_row_count;
  uint32_t exact_integer_arithmetic;
  uint32_t every_row_evaluated;
  uint32_t every_attainable_minimality_verified;
  uint32_t finite_acceptance_boundaries_proven;
  uint32_t observed_outcomes_consumed;
  uint32_t achieved_coverage_proven;
  uint32_t statistical_power_proven;
  uint32_t execution_authorized;
  uint64_t evaluation_id;
  uint64_t plan_id;
  uint64_t floor_numerator;
  uint64_t floor_denominator;
  uint64_t delta_numerator;
  uint64_t delta_denominator;
} wm_exact_acceptance_boundary_planning_summary;

WM_KIN_API uint32_t wm_plan_exact_binomial_acceptance_boundaries(
    const wm_exact_acceptance_boundary_planning_request*,
    wm_exact_acceptance_boundary_planning_certificate*,
    wm_exact_acceptance_boundary_planning_summary*);

#ifdef __cplusplus
}
#endif
#endif
