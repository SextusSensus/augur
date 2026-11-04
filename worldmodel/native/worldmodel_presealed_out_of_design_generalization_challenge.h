#ifndef WORLDMODEL_PRESEALED_OUT_OF_DESIGN_GENERALIZATION_CHALLENGE_H
#define WORLDMODEL_PRESEALED_OUT_OF_DESIGN_GENERALIZATION_CHALLENGE_H
#include "worldmodel_presealed_factorial_benchmark_coverage_audit.h"
#ifdef __cplusplus
extern "C" {
#endif

#define WM_PRESEALED_OUT_OF_DESIGN_GENERALIZATION_CHALLENGE_ABI_VERSION UINT32_C(166)
#define WM_HELD_OUT_NOVEL_TASK UINT32_C(1)
#define WM_HELD_OUT_NOVEL_REGIME UINT32_C(2)
#define WM_HELD_OUT_NOVEL_EMBODIMENT UINT32_C(4)
#define WM_HELD_OUT_NOVELTY_MASK UINT32_C(7)
#define WM_HELD_OUT_CHALLENGE_ROLE UINT32_C(1)
#define WM_HELD_OUT_CHALLENGE_COMPLETE UINT32_C(1)
#define WM_HELD_OUT_CHALLENGE_ABSTAINED UINT32_C(2)
#define WM_HELD_OUT_CHALLENGE_ABSTAIN_SUITE_UNAVAILABLE UINT32_C(1)
#define WM_HELD_OUT_CHALLENGE_ABSTAIN_CAPACITY UINT32_C(2)

typedef struct wm_presealed_held_out_challenge_endpoint {
  uint32_t canonical_index;
  uint32_t novelty_mask;
  uint32_t reserved0;
  uint32_t reserved1;
  uint64_t endpoint_id;
  uint64_t task_id;
  uint64_t physical_regime_identity;
  uint64_t embodiment_identity;
  uint64_t expected_join_certificate_identity;
  uint64_t expected_join_summary_identity;
} wm_presealed_held_out_challenge_endpoint;

typedef struct wm_presealed_held_out_challenge_manifest {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t manifest_revision;
  uint32_t role;
  uint32_t endpoint_count;
  uint32_t reserved0;
  uint32_t reserved1;
  uint64_t manifest_evidence_hash;
  uint64_t challenge_id;
  uint64_t manifest_provenance_hash;
  uint64_t sealing_identity;
  wm_presealed_held_out_challenge_endpoint endpoints[WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS];
} wm_presealed_held_out_challenge_manifest;

typedef struct wm_presealed_out_of_design_generalization_challenge_request {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t audit_revision;
  uint32_t certificate_endpoint_capacity;
  uint32_t reserved0;
  uint32_t reserved1;
  uint32_t reserved2;
  uint64_t audit_evidence_hash;
  uint64_t audit_id;
  uint64_t audit_provenance_hash;
  uint64_t expected_design_identity;
  uint64_t expected_coverage_certificate_identity;
  uint64_t expected_coverage_summary_identity;
  uint64_t expected_challenge_manifest_identity;
  uint64_t expected_challenge_suite_manifest_identity;
  uint64_t expected_challenge_suite_certificate_identity;
  uint64_t expected_challenge_suite_summary_identity;
  const wm_presealed_factorial_benchmark_design* design;
  const wm_presealed_factorial_benchmark_coverage_audit_certificate* coverage_certificate;
  const wm_presealed_factorial_benchmark_coverage_audit_summary* coverage_summary;
  const wm_presealed_held_out_challenge_manifest* challenge_manifest;
  const wm_presealed_acceptance_suite_manifest* challenge_suite_manifest;
  const wm_presealed_multi_endpoint_acceptance_suite_audit_certificate* challenge_suite_certificate;
  const wm_presealed_multi_endpoint_acceptance_suite_audit_summary* challenge_suite_summary;
} wm_presealed_out_of_design_generalization_challenge_request;

typedef struct wm_held_out_challenge_result {
  uint32_t canonical_index;
  uint32_t novelty_mask;
  uint32_t valid_positive_result;
  uint32_t valid_negative_result;
  uint64_t endpoint_id;
  uint64_t task_id;
  uint64_t physical_regime_identity;
  uint64_t embodiment_identity;
} wm_held_out_challenge_result;

typedef struct wm_presealed_out_of_design_generalization_challenge_certificate {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t accepted;
  uint32_t status;
  uint32_t complete;
  uint32_t abstained;
  uint32_t audit_revision;
  uint32_t abstention_reason;
  uint32_t endpoint_count;
  uint32_t evaluated_endpoint_count;
  uint32_t positive_count;
  uint32_t negative_count;
  uint32_t failure_count;
  uint32_t disjoint_from_factorial_design;
  uint32_t novelty_labels_exact;
  uint32_t held_out_attained;
  uint32_t valid_positive_challenge;
  uint32_t valid_negative_challenge;
  uint32_t distribution_generalization_proven;
  uint32_t representative_challenges_proven;
  uint32_t environmental_sufficiency_proven;
  uint32_t general_robotics_competence_proven;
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
  uint64_t design_identity;
  uint64_t design_id;
  uint64_t coverage_certificate_identity;
  uint64_t challenge_manifest_identity;
  uint64_t challenge_id;
  uint64_t challenge_suite_manifest_identity;
  uint64_t challenge_suite_certificate_identity;
  uint64_t challenge_suite_summary_identity;
  uint64_t sealing_identity;
  uint32_t failure_indices[WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS];
  wm_held_out_challenge_result results[WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS];
} wm_presealed_out_of_design_generalization_challenge_certificate;

typedef struct wm_presealed_out_of_design_generalization_challenge_summary {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t status;
  uint32_t accepted;
  uint32_t complete;
  uint32_t abstained;
  uint32_t proposal_only;
  uint32_t abstention_reason;
  uint32_t endpoint_count;
  uint32_t evaluated_endpoint_count;
  uint32_t positive_count;
  uint32_t negative_count;
  uint32_t failure_count;
  uint32_t disjoint_from_factorial_design;
  uint32_t novelty_labels_exact;
  uint32_t held_out_attained;
  uint32_t valid_positive_challenge;
  uint32_t valid_negative_challenge;
  uint32_t distribution_generalization_proven;
  uint32_t representative_challenges_proven;
  uint32_t environmental_sufficiency_proven;
  uint32_t general_robotics_competence_proven;
  uint32_t safety_proven;
  uint32_t execution_authorized;
  uint64_t audit_id;
  uint64_t design_id;
  uint64_t challenge_id;
} wm_presealed_out_of_design_generalization_challenge_summary;

WM_KIN_API uint32_t wm_audit_presealed_out_of_design_generalization_challenge(
    const wm_presealed_out_of_design_generalization_challenge_request*,
    wm_presealed_out_of_design_generalization_challenge_certificate*,
    wm_presealed_out_of_design_generalization_challenge_summary*);
#ifdef __cplusplus
}
#endif
#endif
