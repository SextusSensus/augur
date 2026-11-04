#ifndef WORLDMODEL_PERSISTENT_EVIDENCE_PHYSICAL_CONTEXT_RECONSTRUCTION_H
#define WORLDMODEL_PERSISTENT_EVIDENCE_PHYSICAL_CONTEXT_RECONSTRUCTION_H

#include "worldmodel_persistence_threshold_sensitivity_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PERSISTENT_EVIDENCE_PHYSICAL_CONTEXT_RECONSTRUCTION_ABI_VERSION UINT32_C(146)
#define WM_PERSISTENT_EVIDENCE_PHYSICAL_CONTEXT_RECONSTRUCTION_COMPLETE UINT32_C(1)

typedef struct wm_persistent_evidence_physical_context_reconstruction_request {
  uint32_t struct_size, abi_version, proposal_only, reconstruction_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t reconstruction_evidence_hash, reconstruction_id, reconstruction_provenance_hash;
  uint64_t expected_sensitivity_identity, expected_trajectory_identity;
  uint64_t expected_latest_gate_identity, expected_source_audit_identity;
  const wm_persistence_threshold_sensitivity_audit_certificate* sensitivity;
  const wm_persistence_threshold_sensitivity_audit_summary* sensitivity_summary;
  const wm_multicycle_deficit_trajectory_audit_certificate* trajectory;
  const wm_multicycle_deficit_trajectory_audit_summary* trajectory_summary;
  const wm_declared_source_diversity_sufficiency_gate_certificate* latest_gate;
  const wm_stratum_source_dependence_audit_certificate* source_audit;
} wm_persistent_evidence_physical_context_reconstruction_request;

typedef struct wm_persistent_evidence_physical_context_reconstruction_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete;
  uint32_t reconstruction_revision, cycle_count, stratum_count;
  uint32_t evaluated_threshold_count, minimum_threshold, maximum_threshold;
  uint32_t sensitivity_replayed;
  uint32_t sensitivity_summary_match, trajectory_identity_match;
  uint32_t latest_gate_replayed, latest_gate_is_final;
  uint32_t source_audit_identity_match, inherited_strata_match;
  uint32_t physical_context_recovered, persistent_collection_at_any_threshold;
  uint32_t action_context_equivalence_proven, minimax_optimality_proven;
  uint32_t safety_proven, controller_authority_proven;
  uint32_t hardware_approval_proven, execution_authority_proven, reserved0;
  uint64_t reconstruction_evidence_hash, reconstruction_id, reconstruction_provenance_hash;
  uint64_t sensitivity_identity, sensitivity_audit_id;
  uint64_t trajectory_identity, trajectory_audit_id;
  uint64_t latest_gate_identity, latest_gate_id;
  uint64_t source_audit_identity, source_audit_id;
  uint64_t embodiment_id, action_space_id, clock_domain_id;
  uint64_t calibration_identity, final_evaluation_partition_id;
  uint64_t source_diversity_policy_identity, source_diversity_policy_id;
  uint32_t evaluated_thresholds[WM_MAX_PERSISTENCE_THRESHOLDS];
  uint32_t collection_qualified_by_threshold[WM_MAX_PERSISTENCE_THRESHOLDS];
  wm_persistence_threshold_regime_sensitivity results[WM_MAX_PHYSICAL_REGIME_STRATA];
} wm_persistent_evidence_physical_context_reconstruction_certificate;

typedef struct wm_persistent_evidence_physical_context_reconstruction_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t cycle_count, stratum_count, evaluated_threshold_count;
  uint32_t minimum_threshold, maximum_threshold;
  uint32_t physical_context_recovered, persistent_collection_at_any_threshold;
  uint32_t action_context_equivalence_proven, minimax_optimality_proven;
  uint32_t safety_proven, collection_authorized, scheduling_authorized;
  uint32_t data_write_authorized, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized;
  uint32_t safety_authorized;
  uint64_t reconstruction_id, sensitivity_audit_id, trajectory_audit_id;
  uint64_t latest_gate_id, source_audit_id;
  uint64_t embodiment_id, action_space_id, clock_domain_id;
  uint64_t calibration_identity, final_evaluation_partition_id;
} wm_persistent_evidence_physical_context_reconstruction_summary;

WM_KIN_API uint32_t wm_reconstruct_persistent_evidence_physical_context(
    const wm_persistent_evidence_physical_context_reconstruction_request*,
    wm_persistent_evidence_physical_context_reconstruction_certificate*,
    wm_persistent_evidence_physical_context_reconstruction_summary*);

#ifdef __cplusplus
}
#endif
#endif
