#ifndef WORLDMODEL_INDEPENDENT_INTERVENTIONAL_COVERAGE_REPLICATION_AUDIT_H
#define WORLDMODEL_INDEPENDENT_INTERVENTIONAL_COVERAGE_REPLICATION_AUDIT_H

#include "worldmodel_held_out_interventional_residual_coverage_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_INDEPENDENT_INTERVENTIONAL_COVERAGE_REPLICATION_AUDIT_ABI_VERSION UINT32_C(158)
#define WM_MAX_INTERVENTIONAL_REPLICATION_BATCHES UINT32_C(16)
#define WM_MAX_INTERVENTIONAL_REPLICATION_STRATA UINT32_C(16)
#define WM_MAX_INTERVENTIONAL_REPLICATION_CONTRIBUTIONS \
  (WM_MAX_INTERVENTIONAL_REPLICATION_BATCHES * WM_MAX_INTERVENTIONAL_REPLICATION_STRATA)
#define WM_INTERVENTIONAL_REPLICATION_AUDITED UINT32_C(1)
#define WM_INTERVENTIONAL_REPLICATION_ABSTAINED UINT32_C(2)
#define WM_INTERVENTIONAL_REPLICATION_ABSTAIN_AUDIT_UNAVAILABLE UINT32_C(1)
#define WM_INTERVENTIONAL_REPLICATION_ABSTAIN_BATCH_COUNT UINT32_C(2)
#define WM_INTERVENTIONAL_REPLICATION_ABSTAIN_SOURCE_DIVERSITY UINT32_C(3)
#define WM_INTERVENTIONAL_REPLICATION_ABSTAIN_INCOMPLETE_STRATUM UINT32_C(4)
#define WM_INTERVENTIONAL_REPLICATION_ABSTAIN_CONTAMINATED_LINEAGE UINT32_C(5)

typedef struct wm_interventional_coverage_replication_batch {
  uint32_t batch_revision, reserved0, reserved1, reserved2;
  uint64_t batch_id, site_id, acquisition_session_id, source_family_id;
  uint64_t time_block_id, sealing_identity, acquisition_partition_id;
  uint64_t fitting_partition_id, calibration_partition_id, held_out_partition_id;
  uint64_t expected_coverage_audit_identity;
  const wm_held_out_interventional_residual_coverage_audit_certificate* coverage_audit;
  const wm_held_out_interventional_residual_coverage_audit_summary* coverage_summary;
} wm_interventional_coverage_replication_batch;

typedef struct wm_interventional_replication_contribution {
  uint32_t canonical_index, stratum_index, meets_floor, reserved0;
  uint64_t batch_id, source_family_id, coverage_audit_identity;
  uint64_t bound_numerator, bound_denominator;
  uint64_t covered_count, held_out_count;
  uint64_t coverage_numerator, coverage_denominator;
} wm_interventional_replication_contribution;

typedef struct wm_interventional_replication_stratum_result {
  uint32_t evidence_domain, assignment_mechanism, entity_kind, quantity_kind;
  uint32_t component_index, unit, batch_count, source_family_count;
  uint32_t every_batch_meets_floor, replicated, reserved0, reserved1;
  uint64_t dynamics_model_id, regime_key_identity, embodiment_id, action_space_id;
  uint64_t horizon_numerator, horizon_denominator, entity_id;
  uint64_t pooled_covered_count, pooled_held_out_count;
  uint64_t pooled_coverage_numerator, pooled_coverage_denominator;
  uint64_t minimum_coverage_numerator, minimum_coverage_denominator;
  uint64_t maximum_coverage_numerator, maximum_coverage_denominator;
} wm_interventional_replication_stratum_result;

typedef struct wm_independent_interventional_coverage_replication_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t batch_count, minimum_batch_count, minimum_source_family_count, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t coverage_floor_numerator, coverage_floor_denominator;
  const wm_interventional_coverage_replication_batch* batches;
} wm_independent_interventional_coverage_replication_audit_request;

typedef struct wm_independent_interventional_coverage_replication_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, audited, abstained;
  uint32_t audit_revision, abstention_reason, batch_count, stratum_count;
  uint32_t contribution_count, minimum_batch_count, minimum_source_family_count;
  uint32_t canonical_input_order, unique_embedded_lineage_verified;
  uint32_t declared_batch_lineage_disjoint, exact_checked_count_arithmetic;
  uint32_t every_stratum_replicated, every_batch_meets_coverage_floor;
  uint32_t finite_replication_audit_proven, source_independence_proven;
  uint32_t population_representativeness_proven, future_coverage_proven;
  uint32_t guaranteed_coverage_proven, population_transport_proven;
  uint32_t universal_causal_identification_proven, dynamics_model_truth_proven;
  uint32_t objective_validity_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint32_t reserved0, reserved1;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t coverage_floor_numerator, coverage_floor_denominator;
  uint64_t canonical_batch_collection_identity;
  wm_interventional_replication_contribution
      contributions[WM_MAX_INTERVENTIONAL_REPLICATION_CONTRIBUTIONS];
  wm_interventional_replication_stratum_result
      strata[WM_MAX_INTERVENTIONAL_REPLICATION_STRATA];
} wm_independent_interventional_coverage_replication_audit_certificate;

typedef struct wm_independent_interventional_coverage_replication_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, audited, abstained;
  uint32_t proposal_only, abstention_reason, batch_count, stratum_count;
  uint32_t contribution_count, every_stratum_replicated;
  uint32_t every_batch_meets_coverage_floor, finite_replication_audit_proven;
  uint32_t source_independence_proven, population_representativeness_proven;
  uint32_t future_coverage_proven, guaranteed_coverage_proven;
  uint32_t population_transport_proven, universal_causal_identification_proven;
  uint32_t dynamics_model_truth_proven, objective_validity_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t audit_id, coverage_floor_numerator, coverage_floor_denominator;
  uint64_t canonical_batch_collection_identity;
} wm_independent_interventional_coverage_replication_audit_summary;

WM_KIN_API uint32_t wm_audit_independent_interventional_coverage_replication(
    const wm_independent_interventional_coverage_replication_audit_request*,
    wm_independent_interventional_coverage_replication_audit_certificate*,
    wm_independent_interventional_coverage_replication_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
