#ifndef WORLDMODEL_EVIDENCE_BOUND_MINIMAX_SCENARIO_REGIME_COVERAGE_H
#define WORLDMODEL_EVIDENCE_BOUND_MINIMAX_SCENARIO_REGIME_COVERAGE_H

#include "worldmodel_exact_finite_scenario_minimax_action_witness.h"
#include "worldmodel_persistent_evidence_physical_context_reconstruction.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_EVIDENCE_BOUND_MINIMAX_SCENARIO_REGIME_COVERAGE_ABI_VERSION UINT32_C(150)
#define WM_EVIDENCE_BOUND_SCENARIO_REGIME_COVERAGE_COMPLETE UINT32_C(1)
#define WM_SCENARIO_REGIME_COVERED UINT32_C(1)
#define WM_SCENARIO_REGIME_ABSTAINED UINT32_C(2)
#define WM_SCENARIO_REGIME_ABSTAIN_INCOMPLETE_MAPPING UINT32_C(1)
#define WM_SCENARIO_REGIME_ABSTAIN_UNCOVERED_REGIME UINT32_C(2)
#define WM_SCENARIO_REGIME_ABSTAIN_UPSTREAM_MINIMAX UINT32_C(3)
#define WM_SCENARIO_REGIME_ABSTAIN_PERSISTENT_CONTEXT_UNAVAILABLE UINT32_C(4)

typedef struct wm_minimax_scenario_regime_correspondence {
  uint32_t struct_size, abi_version, proposal_only, correspondence_revision;
  uint32_t mapping_count, reserved0, reserved1, reserved2;
  uint64_t correspondence_evidence_hash, correspondence_id;
  uint64_t correspondence_provenance_hash, matrix_id;
  uint64_t scenario_ids[WM_MAX_MINIMAX_SCENARIOS];
  uint64_t regime_key_identities[WM_MAX_MINIMAX_SCENARIOS];
} wm_minimax_scenario_regime_correspondence;

typedef struct wm_evidence_bound_minimax_scenario_regime_coverage_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t expected_minimax_identity, expected_action_identity;
  uint64_t expected_matrix_identity, expected_context_identity;
  uint64_t expected_correspondence_identity;
  const wm_exact_finite_scenario_minimax_action_witness_certificate* minimax;
  const wm_exact_finite_scenario_minimax_action_witness_summary* minimax_summary;
  const wm_current_time_persistence_qualified_action_join_certificate* action;
  const wm_current_time_persistence_qualified_action_join_summary* action_summary;
  const wm_exact_finite_scenario_loss_matrix* matrix;
  const wm_persistent_evidence_physical_context_reconstruction_certificate* context;
  const wm_persistent_evidence_physical_context_reconstruction_summary* context_summary;
  const wm_minimax_scenario_regime_correspondence* correspondence;
} wm_evidence_bound_minimax_scenario_regime_coverage_request;

typedef struct wm_evidence_bound_minimax_scenario_regime_coverage_certificate {
  uint32_t struct_size, abi_version, accepted, status, covered, abstained;
  uint32_t audit_revision, abstention_reason, scenario_count, mapping_count;
  uint32_t recovered_regime_count, mapped_scenario_count, covered_regime_count;
  uint32_t action_lineage_match, every_scenario_mapped, every_regime_covered;
  uint32_t finite_evidence_regime_coverage_proven;
  uint32_t physical_regime_completeness_proven, scenario_dynamics_fidelity_proven;
  uint32_t loss_model_truth_proven, causal_identification_proven;
  uint32_t safety_proven, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t minimax_identity, minimax_witness_id, action_identity, action_join_id;
  uint64_t matrix_identity, matrix_id, context_identity, reconstruction_id;
  uint64_t correspondence_identity, correspondence_id;
  uint64_t embodiment_id, action_space_id, clock_domain_id;
  uint64_t calibration_identity, final_evaluation_partition_id;
  uint64_t minimax_candidate_id, minimax_worst_scenario_id;
  int64_t minimax_worst_loss_numerator;
  uint64_t minimax_worst_loss_denominator;
  uint64_t scenario_ids[WM_MAX_MINIMAX_SCENARIOS];
  uint64_t scenario_regime_key_identities[WM_MAX_MINIMAX_SCENARIOS];
  uint64_t recovered_regime_key_identities[WM_MAX_PHYSICAL_REGIME_STRATA];
  uint32_t recovered_regime_scenario_multiplicities[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_evidence_bound_minimax_scenario_regime_coverage_certificate;

typedef struct wm_evidence_bound_minimax_scenario_regime_coverage_summary {
  uint32_t struct_size, abi_version, status, accepted, covered, abstained;
  uint32_t proposal_only, abstention_reason, scenario_count, mapping_count;
  uint32_t recovered_regime_count, covered_regime_count;
  uint32_t finite_evidence_regime_coverage_proven;
  uint32_t physical_regime_completeness_proven, scenario_dynamics_fidelity_proven;
  uint32_t loss_model_truth_proven, causal_identification_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t audit_id, minimax_witness_id, action_join_id, matrix_id;
  uint64_t reconstruction_id, correspondence_id, minimax_candidate_id;
} wm_evidence_bound_minimax_scenario_regime_coverage_summary;

WM_KIN_API uint32_t wm_audit_evidence_bound_minimax_scenario_regime_coverage(
    const wm_evidence_bound_minimax_scenario_regime_coverage_request*,
    wm_evidence_bound_minimax_scenario_regime_coverage_certificate*,
    wm_evidence_bound_minimax_scenario_regime_coverage_summary*);

#ifdef __cplusplus
}
#endif
#endif
