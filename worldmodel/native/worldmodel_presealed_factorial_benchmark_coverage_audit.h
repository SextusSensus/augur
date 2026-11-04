#ifndef WORLDMODEL_PRESEALED_FACTORIAL_BENCHMARK_COVERAGE_AUDIT_H
#define WORLDMODEL_PRESEALED_FACTORIAL_BENCHMARK_COVERAGE_AUDIT_H
#include "worldmodel_presealed_multi_endpoint_acceptance_suite_audit.h"
#ifdef __cplusplus
extern "C" {
#endif

#define WM_PRESEALED_FACTORIAL_BENCHMARK_COVERAGE_AUDIT_ABI_VERSION UINT32_C(165)
#define WM_MAX_FACTORIAL_AXIS_IDENTITIES UINT32_C(16)
#define WM_FACTORIAL_BENCHMARK_COMPLETE_PRODUCT_ROLE UINT32_C(1)
#define WM_FACTORIAL_BENCHMARK_AUDIT_COMPLETE UINT32_C(1)
#define WM_FACTORIAL_BENCHMARK_AUDIT_ABSTAINED UINT32_C(2)
#define WM_FACTORIAL_BENCHMARK_ABSTAIN_SUITE_UNAVAILABLE UINT32_C(1)
#define WM_FACTORIAL_BENCHMARK_ABSTAIN_PRODUCT_CAPACITY UINT32_C(2)

typedef struct wm_presealed_factorial_benchmark_design {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t design_revision;
  uint32_t role;
  uint32_t task_count;
  uint32_t regime_count;
  uint32_t embodiment_count;
  uint32_t reserved0;
  uint32_t reserved1;
  uint32_t reserved2;
  uint32_t reserved3;
  uint64_t design_evidence_hash;
  uint64_t design_id;
  uint64_t design_provenance_hash;
  uint64_t sealing_identity;
  uint64_t task_ids[WM_MAX_FACTORIAL_AXIS_IDENTITIES];
  uint64_t regime_identities[WM_MAX_FACTORIAL_AXIS_IDENTITIES];
  uint64_t embodiment_identities[WM_MAX_FACTORIAL_AXIS_IDENTITIES];
} wm_presealed_factorial_benchmark_design;

typedef struct wm_presealed_factorial_benchmark_coverage_audit_request {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t audit_revision;
  uint32_t certificate_cell_capacity;
  uint32_t reserved0;
  uint32_t reserved1;
  uint32_t reserved2;
  uint64_t audit_evidence_hash;
  uint64_t audit_id;
  uint64_t audit_provenance_hash;
  uint64_t expected_design_identity;
  uint64_t expected_manifest_identity;
  uint64_t expected_suite_certificate_identity;
  uint64_t expected_suite_summary_identity;
  const wm_presealed_factorial_benchmark_design* design;
  const wm_presealed_acceptance_suite_manifest* manifest;
  const wm_presealed_multi_endpoint_acceptance_suite_audit_certificate* suite_certificate;
  const wm_presealed_multi_endpoint_acceptance_suite_audit_summary* suite_summary;
} wm_presealed_factorial_benchmark_coverage_audit_request;

typedef struct wm_factorial_benchmark_cell_result {
  uint32_t canonical_index;
  uint32_t task_index;
  uint32_t regime_index;
  uint32_t embodiment_index;
  uint32_t valid_positive_result;
  uint32_t valid_negative_result;
  uint32_t reserved0;
  uint32_t reserved1;
  uint64_t endpoint_id;
  uint64_t task_id;
  uint64_t physical_regime_identity;
  uint64_t embodiment_identity;
} wm_factorial_benchmark_cell_result;

typedef struct wm_presealed_factorial_benchmark_coverage_audit_certificate {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t accepted;
  uint32_t status;
  uint32_t complete;
  uint32_t abstained;
  uint32_t audit_revision;
  uint32_t abstention_reason;
  uint32_t task_count;
  uint32_t regime_count;
  uint32_t embodiment_count;
  uint32_t expected_cell_count;
  uint32_t observed_endpoint_count;
  uint32_t verified_cell_count;
  uint32_t factorial_complete;
  uint32_t suite_attained;
  uint32_t suite_valid_positive;
  uint32_t suite_valid_negative;
  uint32_t real_world_representativeness_proven;
  uint32_t axis_adequacy_proven;
  uint32_t unbounded_environment_coverage_proven;
  uint32_t general_robotics_competence_proven;
  uint32_t future_performance_proven;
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
  uint64_t manifest_identity;
  uint64_t suite_id;
  uint64_t suite_certificate_identity;
  uint64_t suite_summary_identity;
  uint64_t sealing_identity;
  wm_factorial_benchmark_cell_result cells[WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS];
} wm_presealed_factorial_benchmark_coverage_audit_certificate;

typedef struct wm_presealed_factorial_benchmark_coverage_audit_summary {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t status;
  uint32_t accepted;
  uint32_t complete;
  uint32_t abstained;
  uint32_t proposal_only;
  uint32_t abstention_reason;
  uint32_t task_count;
  uint32_t regime_count;
  uint32_t embodiment_count;
  uint32_t expected_cell_count;
  uint32_t observed_endpoint_count;
  uint32_t verified_cell_count;
  uint32_t factorial_complete;
  uint32_t suite_attained;
  uint32_t suite_valid_positive;
  uint32_t suite_valid_negative;
  uint32_t real_world_representativeness_proven;
  uint32_t axis_adequacy_proven;
  uint32_t unbounded_environment_coverage_proven;
  uint32_t general_robotics_competence_proven;
  uint32_t future_performance_proven;
  uint32_t execution_authorized;
  uint64_t audit_id;
  uint64_t design_id;
  uint64_t suite_id;
} wm_presealed_factorial_benchmark_coverage_audit_summary;

WM_KIN_API uint32_t wm_audit_presealed_factorial_benchmark_coverage(
    const wm_presealed_factorial_benchmark_coverage_audit_request*,
    wm_presealed_factorial_benchmark_coverage_audit_certificate*,
    wm_presealed_factorial_benchmark_coverage_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
