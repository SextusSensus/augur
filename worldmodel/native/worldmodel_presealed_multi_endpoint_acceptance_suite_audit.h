#ifndef WORLDMODEL_PRESEALED_MULTI_ENDPOINT_ACCEPTANCE_SUITE_AUDIT_H
#define WORLDMODEL_PRESEALED_MULTI_ENDPOINT_ACCEPTANCE_SUITE_AUDIT_H
#include "worldmodel_presealed_acceptance_boundary_attainment_join.h"
#ifdef __cplusplus
extern "C" {
#endif

#define WM_PRESEALED_MULTI_ENDPOINT_ACCEPTANCE_SUITE_AUDIT_ABI_VERSION UINT32_C(164)
#define WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS UINT32_C(16)
#define WM_ACCEPTANCE_SUITE_REQUIRED_ONLY_ROLE UINT32_C(1)
#define WM_ACCEPTANCE_SUITE_REQUIRED_ENDPOINT_ROLE UINT32_C(1)
#define WM_ACCEPTANCE_SUITE_AUDIT_COMPLETE UINT32_C(1)
#define WM_ACCEPTANCE_SUITE_AUDIT_ABSTAINED UINT32_C(2)
#define WM_ACCEPTANCE_SUITE_ABSTAIN_UPSTREAM_UNAVAILABLE UINT32_C(1)
#define WM_ACCEPTANCE_SUITE_ABSTAIN_CERTIFICATE_CAPACITY UINT32_C(2)

typedef struct wm_presealed_acceptance_suite_endpoint {
  uint32_t canonical_index;
  uint32_t role;
  uint32_t reserved0;
  uint32_t reserved1;
  uint64_t endpoint_id;
  uint64_t task_id;
  uint64_t physical_regime_identity;
  uint64_t embodiment_identity;
  uint64_t expected_join_certificate_identity;
  uint64_t expected_join_summary_identity;
} wm_presealed_acceptance_suite_endpoint;

typedef struct wm_presealed_acceptance_suite_manifest {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t manifest_revision;
  uint32_t role;
  uint32_t endpoint_count;
  uint32_t reserved0;
  uint32_t reserved1;
  uint64_t manifest_evidence_hash;
  uint64_t suite_id;
  uint64_t manifest_provenance_hash;
  uint64_t sealing_identity;
  wm_presealed_acceptance_suite_endpoint endpoints[WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS];
} wm_presealed_acceptance_suite_manifest;

typedef struct wm_acceptance_suite_endpoint_binding {
  const wm_presealed_acceptance_boundary_attainment_join_certificate* certificate;
  const wm_presealed_acceptance_boundary_attainment_join_summary* summary;
} wm_acceptance_suite_endpoint_binding;

typedef struct wm_presealed_multi_endpoint_acceptance_suite_audit_request {
  uint32_t struct_size;
  uint32_t abi_version;
  uint32_t proposal_only;
  uint32_t audit_revision;
  uint32_t binding_count;
  uint32_t certificate_endpoint_capacity;
  uint32_t reserved0;
  uint32_t reserved1;
  uint64_t audit_evidence_hash;
  uint64_t audit_id;
  uint64_t audit_provenance_hash;
  uint64_t expected_manifest_identity;
  const wm_presealed_acceptance_suite_manifest* manifest;
  const wm_acceptance_suite_endpoint_binding* bindings;
} wm_presealed_multi_endpoint_acceptance_suite_audit_request;

typedef struct wm_acceptance_suite_endpoint_result {
  uint32_t canonical_index;
  uint32_t role;
  uint32_t valid_positive_result;
  uint32_t valid_negative_result;
  uint64_t endpoint_id;
  uint64_t task_id;
  uint64_t physical_regime_identity;
  uint64_t embodiment_identity;
  uint64_t join_certificate_identity;
  uint64_t join_summary_identity;
  uint64_t join_id;
} wm_acceptance_suite_endpoint_result;

typedef struct wm_presealed_multi_endpoint_acceptance_suite_audit_certificate {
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
  uint32_t positive_endpoint_count;
  uint32_t negative_endpoint_count;
  uint32_t failure_count;
  uint32_t every_endpoint_present;
  uint32_t canonical_endpoint_order;
  uint32_t suite_attained;
  uint32_t valid_positive_suite;
  uint32_t valid_negative_suite;
  uint32_t multiplicity_control_proven;
  uint32_t benchmark_representativeness_proven;
  uint32_t general_robotics_competence_proven;
  uint32_t training_success_proven;
  uint32_t future_performance_proven;
  uint32_t population_transport_proven;
  uint32_t universal_causal_identification_proven;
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
  uint64_t manifest_identity;
  uint64_t suite_id;
  uint64_t sealing_identity;
  uint32_t failure_indices[WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS];
  wm_acceptance_suite_endpoint_result results[WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS];
} wm_presealed_multi_endpoint_acceptance_suite_audit_certificate;

typedef struct wm_presealed_multi_endpoint_acceptance_suite_audit_summary {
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
  uint32_t positive_endpoint_count;
  uint32_t negative_endpoint_count;
  uint32_t failure_count;
  uint32_t every_endpoint_present;
  uint32_t canonical_endpoint_order;
  uint32_t suite_attained;
  uint32_t valid_positive_suite;
  uint32_t valid_negative_suite;
  uint32_t multiplicity_control_proven;
  uint32_t benchmark_representativeness_proven;
  uint32_t general_robotics_competence_proven;
  uint32_t training_success_proven;
  uint32_t future_performance_proven;
  uint32_t execution_authorized;
  uint64_t audit_id;
  uint64_t suite_id;
  uint64_t manifest_identity;
} wm_presealed_multi_endpoint_acceptance_suite_audit_summary;

WM_KIN_API uint32_t wm_audit_presealed_multi_endpoint_acceptance_suite(
    const wm_presealed_multi_endpoint_acceptance_suite_audit_request*,
    wm_presealed_multi_endpoint_acceptance_suite_audit_certificate*,
    wm_presealed_multi_endpoint_acceptance_suite_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
