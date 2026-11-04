#ifndef WORLDMODEL_PRESEALED_ACCEPTANCE_BOUNDARY_ATTAINMENT_JOIN_H
#define WORLDMODEL_PRESEALED_ACCEPTANCE_BOUNDARY_ATTAINMENT_JOIN_H
#include "worldmodel_exact_binomial_acceptance_boundary_planning.h"
#include "worldmodel_independent_interventional_coverage_replication_audit.h"
#ifdef __cplusplus
extern "C" {
#endif

#define WM_PRESEALED_ACCEPTANCE_BOUNDARY_ATTAINMENT_JOIN_ABI_VERSION UINT32_C(163)
#define WM_BOUNDARY_ATTAINMENT_JOIN_COMPLETE UINT32_C(1)
#define WM_BOUNDARY_ATTAINMENT_JOIN_ABSTAINED UINT32_C(2)
#define WM_BOUNDARY_ATTAINMENT_ABSTAIN_UNATTAINABLE_PLAN_ROW UINT32_C(1)
#define WM_BOUNDARY_ATTAINMENT_ABSTAIN_REPLICATION_UNAVAILABLE UINT32_C(2)
#define WM_BOUNDARY_ATTAINMENT_ABSTAIN_CAPACITY UINT32_C(3)

typedef struct wm_presealed_acceptance_boundary_attainment_join_request {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t join_revision;
  uint32_t plan_row_index;
  uint32_t replication_stratum_index;
  uint32_t arithmetic_limb_limit;
  uint32_t reserved0;
  uint32_t reserved1;
  uint32_t reserved2;
  uint64_t join_evidence_hash;
  uint64_t join_id;
  uint64_t join_provenance_hash;
  uint64_t sealing_identity;
  uint64_t expected_plan_identity;
  uint64_t expected_planning_certificate_identity;
  uint64_t expected_planning_summary_identity;
  uint64_t expected_replication_identity;
  uint64_t expected_replication_summary_identity;
  const wm_presealed_acceptance_boundary_plan* plan;
  const wm_exact_acceptance_boundary_planning_certificate* planning_certificate;
  const wm_exact_acceptance_boundary_planning_summary* planning_summary;
  const wm_independent_interventional_coverage_replication_audit_certificate* replication;
  const wm_independent_interventional_coverage_replication_audit_summary* replication_summary;
} wm_presealed_acceptance_boundary_attainment_join_request;

typedef struct wm_presealed_acceptance_boundary_attainment_join_certificate {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t accepted;
  uint32_t status;
  uint32_t complete;
  uint32_t abstained;
  uint32_t join_revision;
  uint32_t abstention_reason;
  uint32_t plan_row_index;
  uint32_t replication_stratum_index;
  uint32_t planned_trial_count;
  uint32_t minimum_covered_count;
  uint32_t observed_trial_count;
  uint32_t observed_covered_count;
  uint32_t trial_count_match;
  uint32_t boundary_attained;
  uint32_t exact_tail_computed;
  uint32_t exact_test_passed;
  uint32_t boundary_and_test_agree;
  uint32_t valid_positive_result;
  uint32_t valid_negative_result;
  uint32_t exact_integer_arithmetic;
  uint32_t training_success_proven;
  uint32_t checkpoint_quality_proven;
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
  uint64_t join_evidence_hash;
  uint64_t join_id;
  uint64_t join_provenance_hash;
  uint64_t sealing_identity;
  uint64_t plan_identity;
  uint64_t plan_id;
  uint64_t planning_certificate_identity;
  uint64_t planning_evaluation_id;
  uint64_t planning_summary_identity;
  uint64_t replication_identity;
  uint64_t replication_id;
  uint64_t replication_summary_identity;
  uint64_t floor_numerator;
  uint64_t floor_denominator;
  uint64_t delta_numerator;
  uint64_t delta_denominator;
  wm_exact_binomial_big_uint observed_tail_numerator;
  wm_exact_binomial_big_uint observed_tail_denominator;
} wm_presealed_acceptance_boundary_attainment_join_certificate;

typedef struct wm_presealed_acceptance_boundary_attainment_join_summary {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t status;
  uint32_t accepted;
  uint32_t complete;
  uint32_t abstained;
  uint32_t proposal_only;
  uint32_t abstention_reason;
  uint32_t plan_row_index;
  uint32_t replication_stratum_index;
  uint32_t planned_trial_count;
  uint32_t minimum_covered_count;
  uint32_t observed_trial_count;
  uint32_t observed_covered_count;
  uint32_t trial_count_match;
  uint32_t boundary_attained;
  uint32_t exact_test_passed;
  uint32_t boundary_and_test_agree;
  uint32_t valid_positive_result;
  uint32_t valid_negative_result;
  uint32_t exact_integer_arithmetic;
  uint32_t execution_authorized;
  uint64_t join_id;
  uint64_t plan_id;
  uint64_t planning_evaluation_id;
  uint64_t replication_id;
  uint64_t floor_numerator;
  uint64_t floor_denominator;
  uint64_t delta_numerator;
  uint64_t delta_denominator;
} wm_presealed_acceptance_boundary_attainment_join_summary;

WM_KIN_API uint32_t wm_join_presealed_acceptance_boundary_attainment(
    const wm_presealed_acceptance_boundary_attainment_join_request*,
    wm_presealed_acceptance_boundary_attainment_join_certificate*,
    wm_presealed_acceptance_boundary_attainment_join_summary*);

#ifdef __cplusplus
}
#endif
#endif
